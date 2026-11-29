"""Hybrid retrieval: BM25 with an identifier-preserving tokenizer + dense embeddings, fused with RRF,
optional cross-encoder rerank. Works on any list of chunks, so twin / ghost corpora are cheap to index."""
from __future__ import annotations

import hashlib
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..ingest.chunk import Chunk

STOP = set("""a an the of to in on for and or is are was were be been by with at from as that this these those it its
into than then there their them they you your we our i me my can could should would will shall may might do does did
what which who whom whose when where why how about any all each per not no""".split())

_TOKEN = re.compile(r"[a-z0-9]+(?:[-./x][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    t = text.lower()
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)  # 2,500 -> 2500
    out: list[str] = []
    for tok in _TOKEN.findall(t):
        if tok in STOP:
            continue
        out.append(tok)
        if re.search(r"[-./]", tok) or (re.search(r"\d", tok) and re.search(r"[a-z]", tok)):
            out.extend(p for p in re.split(r"[-./]|(?<=\d)x(?=\d)", tok) if p and p not in STOP)
    return out


_EMB = None
_EMB_LOCK = threading.Lock()
_RERANK = None
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache" / "fastembed"


def embedder():
    global _EMB
    with _EMB_LOCK:
        if _EMB is None:
            from fastembed import TextEmbedding

            # small servers (512 MB): one thread and no memory arena keep the footprint near 300 MB
            low = {"threads": 1, "enable_cpu_mem_arena": False} if os.environ.get("FORGE_LOW_MEMORY") == "1" else {}
            _EMB = TextEmbedding(EMBED_MODEL, cache_dir=str(CACHE_DIR), **low)
    return _EMB


def reranker():
    global _RERANK
    if _RERANK is None:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        _RERANK = TextCrossEncoder(RERANK_MODEL, cache_dir=str(CACHE_DIR))
    return _RERANK


_VEC_CACHE: dict[str, np.ndarray] = {}


def embed(texts: list[str]) -> np.ndarray:
    keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
    missing = [t for t, k in zip(texts, keys) if k not in _VEC_CACHE]
    if missing:
        vecs = list(embedder().embed(missing, batch_size=4 if os.environ.get("FORGE_LOW_MEMORY") == "1" else 32))
        for t, v in zip(missing, vecs):
            _VEC_CACHE[hashlib.sha1(t.encode()).hexdigest()] = np.asarray(v, dtype=np.float32)
    m = np.stack([_VEC_CACHE[k] for k in keys]) if keys else np.zeros((0, 384), np.float32)
    n = np.linalg.norm(m, axis=1, keepdims=True)
    return m / np.maximum(n, 1e-9)


@dataclass
class Hit:
    chunk: Chunk
    score: float
    bm25_rank: int | None
    dense_rank: int | None
    dense_sim: float


class HybridIndex:
    def __init__(self, chunks: list[Chunk], use_dense: bool = True):
        import bm25s

        self.chunks = [c for c in chunks if c.kind != "schema"] or chunks
        self.by_id = {c.chunk_id: c for c in chunks}
        self.use_dense = use_dense
        if not self.chunks:  # e.g. Ghost Documents removed the only document: nothing to retrieve, not an error
            self.bm25, self.token_sets, self._vocab_ok, self.mat = None, [], True, None
            return
        corpus_tokens = [tokenize(self._doc_text(c)) for c in self.chunks]
        self.bm25 = bm25s.BM25(k1=1.2, b=0.75)
        self.bm25.index(corpus_tokens, show_progress=False)
        self.token_sets = [set(t) for t in corpus_tokens]
        self._vocab_ok = True
        self.mat = embed([self._doc_text(c) for c in self.chunks]) if use_dense else None

    @staticmethod
    def _doc_text(c: Chunk) -> str:
        return f"{c.title} {c.section}\n{c.text}"

    def bm25_scores(self, query: str) -> np.ndarray:
        toks = tokenize(query)
        if not toks:
            return np.zeros(len(self.chunks))
        try:
            return np.asarray(self.bm25.get_scores(toks), dtype=np.float32)
        except Exception:
            return np.zeros(len(self.chunks))

    def search(self, query: str, k: int = 5, pool: int = 30, rerank: bool = False,
               filter_fn=None) -> list[Hit]:
        n = len(self.chunks)
        if n == 0:
            return []
        idx = np.arange(n)
        if filter_fn is not None:
            idx = np.array([i for i in range(n) if filter_fn(self.chunks[i])], dtype=int)
            if len(idx) == 0:
                return []
        bm = self.bm25_scores(query)[idx]
        bm_order = idx[np.argsort(-bm)][:pool]
        bm_rank = {int(i): r for r, i in enumerate(bm_order) if bm[np.where(idx == i)[0][0]] > 0}
        dense_rank: dict[int, int] = {}
        sims = np.zeros(n, dtype=np.float32)
        if self.use_dense and self.mat is not None:
            q = embed([query])[0]
            sims = self.mat @ q
            d_order = idx[np.argsort(-sims[idx])][:pool]
            dense_rank = {int(i): r for r, i in enumerate(d_order)}
        fused: dict[int, float] = {}
        for i, r in bm_rank.items():
            fused[i] = fused.get(i, 0) + 1.0 / (60 + r)
        for i, r in dense_rank.items():
            fused[i] = fused.get(i, 0) + 1.0 / (60 + r)
        # exact identifier boost: codes / part numbers in the query must win over fuzzy matches
        ids = [t for t in set(tokenize(query)) if len(t) >= 4 and re.search(r"\d", t) and not re.fullmatch(r"(19|20)\d\d", t)]
        if ids:
            for i in idx:
                i = int(i)
                if any(t in self.token_sets[i] for t in ids):
                    fused[i] = fused.get(i, 0) + 1.0
        order = sorted(fused, key=lambda i: -fused[i])[:pool]
        hits = [Hit(self.chunks[i], fused[i], bm_rank.get(i), dense_rank.get(i), float(sims[i])) for i in order]
        if rerank and hits:
            try:
                rr = list(reranker().rerank(query, [h.chunk.render() for h in hits]))
                hits = [h for _, h in sorted(zip(rr, hits), key=lambda x: -x[0])]
            except Exception:
                pass
        return hits[:k]

    def rank_of(self, query: str, chunk_id: str, pool: int = 50) -> int | None:
        """1-based BM25 rank of a chunk for a query (used by the lexical-distance rewrite filter)."""
        bm = self.bm25_scores(query)
        order = list(np.argsort(-bm))
        for r, i in enumerate(order[:pool], start=1):
            if self.chunks[i].chunk_id == chunk_id:
                return r if bm[i] > 0 else None
        return None


def confidence(hits: list[Hit]) -> dict:
    """Retrieval-confidence features from the score distribution, not raw magnitude."""
    if not hits:
        return {"top_sim": 0.0, "gap": 0.0, "bm25_hit": False}
    sims = [h.dense_sim for h in hits]
    return {
        "top_sim": round(max(sims), 4),
        "gap": round(sims[0] - (sims[-1] if len(sims) > 1 else 0.0), 4),
        "bm25_hit": any(h.bm25_rank is not None and h.bm25_rank < 3 for h in hits),
    }
