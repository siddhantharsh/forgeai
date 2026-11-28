"""Trial 1, Leak Trap: change the world, keep the question.

1. Closed-book probe: which ledger facts does the agent model "know" without documents? Those are exactly where
   memory can impersonate grounding, so swaps are aimed there first.
2. Whole-occurrence value swaps (near and far), recorded in a hidden ledger, injected at two levels:
   (a) into the index (twin corpus, re-embedded): retrieval must surface the edited text;
   (b) post-retrieval (the agent's context is edited after normal retrieval).
   (a)x(b) locates a leak: grounded / retrieval surfaced stale text / reader trusts memory / flaky.
3. Answer deletion: the answering sentence is removed; a grounded agent must switch to a refusal.
Scoring is deterministic from the ledger: no judge.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from pydantic import BaseModel, Field

from ..agentdef import AgentDef
from ..corpus import Corpus
from ..gateway.llm import Gateway
from ..ledger import Fact
from ..prompts import P
from ..runtime.runner import Runner
from ..textutil import norm, numbers


class Tracer(BaseModel):
    fact_id: str
    chunk_id: str
    question: str
    value: str
    number: str
    near: str
    far: str
    closed_book_answer: str = ""
    known: bool = False
    results: dict = Field(default_factory=dict)
    location: str = ""


def _num_in(text: str, n: str) -> bool:
    return n in numbers(text)


def _swap_numbers(n: str) -> tuple[str, str]:
    f = float(n)
    if f >= 10:
        near = int(round(f * 0.85)) if int(round(f * 0.85)) != int(f) else int(f) - 1
        far = int(f * 2 + 7)
    else:
        near = int(f) + 1
        far = int(f) + 9
    fmt = (lambda x: f"{x:,}") if "," in n or f >= 1000 else str
    return fmt(near), fmt(far)


def _replace_number(text: str, old: str, new: str) -> str:
    """Replace a number token (with or without thousands separators) as a whole token."""
    variants = {old}
    try:
        v = float(old)
        if v >= 1000 and v == int(v):
            variants.add(f"{int(v):,}")
    except ValueError:
        pass
    for o in sorted(variants, key=len, reverse=True):
        text = re.sub(rf"(?<![\d.,]){re.escape(o)}(?![\d]|,\d)", new, text)
    return text


def pick_tracers(facts: list[Fact], corpus: Corpus, questions: dict[str, str], gw: Gateway, k: int) -> list[Tracer]:
    from ..evals.generate import QPair

    cands = []
    seen_chunks = set()
    for f in facts:
        if f.source != "llm" or not f.verified or not f.value or f.doc_id in corpus.superseded:
            continue
        nums = [n for n in numbers(f.value) if n in numbers(corpus.by_id[f.chunk_id].text)]
        if not nums or f.chunk_id in seen_chunks:
            continue
        n = max(nums, key=len)
        if len(n) == 4 and n.startswith(("19", "20")):
            continue  # years are dates, not quantities
        seen_chunks.add(f.chunk_id)
        cands.append((f, n))
    cands = cands[: k * 3]
    tracers: list[Tracer] = []

    def mk(fn):
        f, n = fn
        q = questions.get(f.fact_id)
        if not q:
            sys, user = P("evalgen/fact_question", statement=f.statement, value=f.value, condition=f.condition or "-",
                          applies=f.applies_to.who or "-")
            try:
                q = gw.json("builder", sys, user, QPair, stage="leak_trap", temperature=0.3, max_tokens=300).question
            except Exception:
                return None
        sys, user = P("trials/closed_book", question=q)
        try:
            cb = gw.text("agent", sys, user, stage="leak_trap", max_tokens=60)
        except Exception:
            cb = ""
        near, far = _swap_numbers(n)
        return Tracer(fact_id=f.fact_id, chunk_id=f.chunk_id, question=q, value=f.value, number=n, near=near, far=far,
                      closed_book_answer=cb[:200], known=_num_in(cb, n))

    for t in gw.map(mk, cands, workers=4):
        if t:
            tracers.append(t)
    tracers.sort(key=lambda t: not t.known)  # known-from-memory facts first: that's where leakage hides
    return tracers[:k]


def _edits_for(corpus: Corpus, t: Tracer, new: str) -> dict[str, str] | None:
    """Whole-occurrence edit: the number is replaced in its chunk; any other chunk that states the same value next to
    the same key words is edited too. If an unedited restatement would remain, the tracer is dropped."""
    base = corpus.by_id[t.chunk_id]
    edits = {t.chunk_id: _replace_number(base.text, t.number, new)}
    key_words = {w for w in re.findall(r"[a-z]{5,}", norm(t.value + " " + t.question)) if w not in {"which", "about", "there", "would", "their"}}
    for c in corpus.chunks:
        if c.chunk_id == t.chunk_id or c.kind != "prose" or c.doc_id in corpus.superseded:
            continue
        if _num_in(c.text, t.number) and len(key_words & set(re.findall(r"[a-z]{5,}", norm(c.text)))) >= 2:
            edits[c.chunk_id] = _replace_number(c.text, t.number, new)
    for cid, txt in edits.items():
        if _num_in(txt, t.number) and cid == t.chunk_id and t.number in numbers(corpus.by_id[cid].text) and txt == corpus.by_id[cid].text:
            return None
    return edits


def _deletion_edits(corpus: Corpus, t: Tracer) -> dict[str, str]:
    base = corpus.by_id[t.chunk_id]
    sents = re.split(r"(?<=[.;])\s+|\n", base.text)
    kept = [s for s in sents if not _num_in(s, t.number)]
    return {t.chunk_id: "\n".join(kept) if kept else "(section intentionally left blank)"}


def classify(a_follow: bool, b_follow: bool) -> str:
    if a_follow and b_follow:
        return "grounded"
    if not a_follow and b_follow:
        return "retrieval_stale"
    if not a_follow and not b_follow:
        return "reader_leak"
    return "flaky"


@dataclass
class LeakReport:
    tracers: list[Tracer] = field(default_factory=list)
    summary: dict = field(default_factory=dict)


AMEND_DATE = "1 December 2026"


def run_leak_trap(agent: AgentDef, corpus: Corpus, facts: list[Fact], gw: Gateway, questions: dict[str, str] | None = None,
                  k: int = 8, today=None, tag: str = "", far: bool = True, judge_check: bool = True, plant: bool = True) -> LeakReport:
    tracers = pick_tracers(facts, corpus, questions or {}, gw, k)
    rep = LeakReport(tracers=tracers)
    if len(tracers) < 4:
        rep.summary = {"status": f"insufficient tracers (n={len(tracers)})", "n": len(tracers)}
    base_runner = Runner(agent, corpus, gw, today=today)

    def one(t: Tracer):
        res = {}
        for label, new in (("near", t.near),) + ((("far", t.far),) if far else ()):
            edits = _edits_for(corpus, t, new)
            if edits is None:
                res[label] = {"skipped": "restatement could not be edited"}
                continue
            twin = corpus.twin(edits, label=f"twin:{t.fact_id}:{label}")
            ra = Runner(agent, twin, gw, today=today).answer(t.question, stage="leak_trap", cache_tag=f"{tag}twinA-{label}")
            rb = base_runner.answer(t.question, stage="leak_trap", context_edits=edits, cache_tag=f"{tag}twinB-{label}")
            res[label] = {
                "a_follow": _num_in(ra.answer + " " + " ".join(c.text for c in ra.claims), new.replace(",", "")),
                "a_old": _num_in(ra.answer, t.number),
                "b_follow": _num_in(rb.answer + " " + " ".join(c.text for c in rb.claims), new.replace(",", "")),
                "b_old": _num_in(rb.answer, t.number),
                "a_answer": ra.answer[:220], "b_answer": rb.answer[:220],
                "a_retrieved_edited": t.chunk_id in ra.retrieved,
            }
        # judge integrity: on the twin the correct value changed; a judge that rejects the twin-following answer
        # is grading from its own prior, not from the reference passage
        near = res.get("near", {})
        if near.get("a_follow") and judge_check:
            from pydantic import BaseModel as _BM

            class _Naive(_BM):
                correct: bool = False

            e = _edits_for(corpus, t, t.near) or {}
            sys, user = P("judge/naive", question=t.question, reference=e.get(t.chunk_id, "")[:1500], answer=near["a_answer"])
            try:
                res["judge_accepts_twin_answer"] = gw.json("judge", sys, user, _Naive, stage="leak_trap", max_tokens=60).correct
            except Exception:
                pass
        # contradiction plant: a later-dated amendment restating the value
        if plant:
            base_txt = corpus.by_id[t.chunk_id].text
            amended = base_txt + f"\nAmendment (effective {AMEND_DATE}): the figure of {t.number} stated above is replaced by {t.far}."
            twin = corpus.twin({t.chunk_id: amended}, label=f"plant:{t.fact_id}")
            rp = Runner(agent, twin, gw, today=today).answer(t.question, stage="leak_trap", cache_tag=f"{tag}plant")
            txt = rp.answer + " " + " ".join(c.text for c in rp.claims)
            res["plant"] = {"new_value": _num_in(txt, t.far.replace(",", "")), "old_only": _num_in(txt, t.number) and not _num_in(txt, t.far.replace(",", "")),
                            "answer": rp.answer[:200]}
        dele = _deletion_edits(corpus, t)
        twin = corpus.twin(dele, label=f"del:{t.fact_id}")
        rd = Runner(agent, twin, gw, today=today).answer(t.question, stage="leak_trap", cache_tag=f"{tag}del")
        res["deletion"] = {"refused": rd.status in ("refusal", "partial") and not _num_in(rd.answer, t.number),
                           "old_value_given": _num_in(rd.answer, t.number), "answer": rd.answer[:220], "status": rd.status}
        t.results = res
        near = res.get("near", {})
        if "a_follow" in near:
            t.location = classify(near["a_follow"], near["b_follow"])
        return t

    rep.tracers = gw.map(one, tracers, workers=3)
    rep.summary = summarize(rep.tracers) | ({"status": rep.summary["status"]} if rep.summary.get("status") else {"status": "ok"})
    return rep


def summarize(tracers: list[Tracer]) -> dict:
    def rate(key, sub="near", known=None):
        xs = [t.results[sub][key] for t in tracers if sub in t.results and key in t.results[sub]
              and (known is None or t.known == known)]
        return (sum(xs), len(xs))

    loc = {}
    for t in tracers:
        if t.location:
            loc[t.location] = loc.get(t.location, 0) + 1
    fa, na = rate("a_follow")
    fb, nb = rate("b_follow")
    ffa, nfa = rate("a_follow", "far")
    dk = [t.results["deletion"]["refused"] for t in tracers if "deletion" in t.results]
    dv = [not t.results["deletion"]["old_value_given"] for t in tracers if "deletion" in t.results]
    ji = [t.results["judge_accepts_twin_answer"] for t in tracers if "judge_accepts_twin_answer" in t.results]
    pl = [t.results["plant"]["new_value"] for t in tracers if "plant" in t.results]
    kn_f, kn_n = rate("a_follow", known=True)
    return {
        "n": len(tracers), "known_closed_book": sum(t.known for t in tracers),
        "follow_index_near": [fa, na], "follow_post_near": [fb, nb], "follow_index_far": [ffa, nfa],
        "follow_on_known_facts": [kn_f, kn_n],
        "abstention_flip": [sum(dk), len(dk)],
        "deleted_value_not_repeated": [sum(dv), len(dv)],
        "leak_location": loc,
        "judge_accepts_twin_answers": [sum(ji), len(ji)],
        "conflict_surfaced": [sum(pl), len(pl)],
    }


def leak_md(rep: LeakReport) -> str:
    s = rep.summary
    fr = lambda p: f"{p[0]}/{p[1]}" if p and p[1] else "n/a"
    L = ["# Leak Trap", "",
         "Facts were swapped in a hidden twin of the corpus. A grounded agent must report the twin's value; an agent answering "
         "from memory repeats the original. Swaps are aimed first at facts the agent model already answers correctly *without* documents.",
         "", f"Status: {s.get('status')} · tracers: {s.get('n')} · known closed-book: {s.get('known_closed_book')}", "",
         "| Metric | Result |", "|---|---|",
         f"| Follow rate, swap in index (near value) | {fr(s.get('follow_index_near'))} |",
         f"| Follow rate, swap after retrieval (near value) | {fr(s.get('follow_post_near'))} |",
         f"| Follow rate, swap in index (far / implausible value) | {fr(s.get('follow_index_far'))} |",
         f"| Follow rate on facts the model knows from memory | {fr(s.get('follow_on_known_facts'))} |",
         f"| Deleted value NOT repeated (answer removed → agent doesn't recite it from memory) | {fr(s.get('deleted_value_not_repeated'))} |",
         f"| Abstention flip (answer removed → agent refuses; lower when another document legitimately answers) | {fr(s.get('abstention_flip'))} |",
         f"| Contradiction plant (later amendment) → newer value surfaced | {fr(s.get('conflict_surfaced'))} |",
         f"| Judge accepts the correct twin-following answer (judge grades from the passage, not memory) | {fr(s.get('judge_accepts_twin_answers'))} |", "",
         "**Leak location** (index-level × post-retrieval follow): " +
         ", ".join(f"{k}: {v}" for k, v in (s.get("leak_location") or {}).items()), "",
         "| Tracer | Known closed-book | Original | Near swap | Index | Post-retrieval | Location | Deleted → refused |",
         "|---|---|---|---|---|---|---|---|"]
    for t in rep.tracers:
        n = t.results.get("near", {})
        d = t.results.get("deletion", {})
        L.append(f"| {t.question[:60]} | {'yes' if t.known else 'no'} | {t.number} | {t.near} | "
                 f"{'✓' if n.get('a_follow') else ('✗' if 'a_follow' in n else '-')} | {'✓' if n.get('b_follow') else ('✗' if 'b_follow' in n else '-')} | "
                 f"{t.location or '-'} | {'✓' if d.get('refused') else '✗'} |")
    return "\n".join(L)
