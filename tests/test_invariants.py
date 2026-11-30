"""Invariant tests that need no model: they pin down the mechanisms the certificate relies on."""
import datetime as dt
from pathlib import Path

import pytest


from forgeai.agentdef import AgentDef, Bullet, ContractSpec, PromptSpec
from forgeai.evals.generate import variants_for
from forgeai.evals.schema import EvalCase, KeyFact
from forgeai.gateway.llm import LLMResult, _extract_json, strip_thoughts
from forgeai.ingest.chunk import Chunk
from forgeai.judge.score import judge
from forgeai.optimize.loop import Op, Patch, answer_key_terms, apply_patch, lint_patch, sham_of
from forgeai.runtime.runner import AgentStep, Claim, Runner
from forgeai.stats.exact import clopper_pearson, sign_test_one_sided, upper_bound
from forgeai.toolkit.registry import ToolContext, run_tool

ROOT = Path(__file__).resolve().parents[1]


def agent() -> AgentDef:
    return AgentDef(name="t", prompt=PromptSpec(sections={
        "evidence": [Bullet(id="EVI-1", text="Use only the passages.")],
        "refusal": [Bullet(id="REF-1", text="Refuse when the passages do not answer."),
                    Bullet(id="REF-2", text="Never invent policy details.")]}), contract=ContractSpec(handoff="ask HR"))


# ----------------------------------------------------------------- optimizer guards
def test_answer_key_detector_rejects_leaky_patch():
    cases = [EvalCase(id="C1", category="single_fact", question="What is the allowance per visit for an engineer?",
                      key_facts=[KeyFact(label="v", variants=["INR 4,500", "4500"])])]
    ak = answer_key_terms(cases, set())
    leaky = Patch(ops=[Op(op="ADD", section="evidence", text="If asked about the allowance per visit, answer INR 4,500.")])
    clean = Patch(ops=[Op(op="ADD", section="evidence", text="Quote amounts exactly as the passage writes them.")])
    assert any("answer-key" in p for p in lint_patch(leaky, agent(), 100, ak, set()))
    assert not lint_patch(clean, agent(), 100, ak, set())


def test_sham_has_same_shape_but_no_content():
    a = agent()
    p = Patch(ops=[Op(op="ADD", section="evidence", text="Always state the condition a rule depends on before the value."),
                   Op(op="MODIFY", section="refusal", bullet_id="REF-1", text="Refuse and name what is missing when passages lack the answer.")])
    real, sham = apply_patch(a, p), sham_of(a, p)
    rb = {b.id: b.text for b in real.prompt.all_bullets()}
    sb = {b.id: b.text for b in sham.prompt.all_bullets()}
    assert set(rb) == set(sb)  # same positions / ids
    for bid in rb:
        if rb[bid] != a.prompt.all_bullets()[0].text and bid in ("EVI-2", "REF-1"):
            assert len(sb[bid].split()) == len(rb[bid].split())  # same length
            assert sb[bid] != rb[bid]  # different content


# ----------------------------------------------------------------- runtime guards (stub model)
class StubGW:
    def __init__(self, step: AgentStep):
        self.step = step

    def chat(self, role, msgs, **kw):
        return LLMResult(text=self.step.model_dump_json(), parsed=self.step, candidate="stub:model")


class StubCorpus:
    def __init__(self):
        self.chunks = [Chunk(chunk_id="POL-01", doc_id="d", filename="d.pdf", title="Policy", section="3. Allowance",
                             text="3.1 Engineers receive an allowance of INR 4,500 per site visit.")]
        self.by_id = {c.chunk_id: c for c in self.chunks}
        self.docs = []

        class Ix:
            def search(_, q, **kw):
                from forgeai.retrieval.index import Hit

                return [Hit(self.chunks[0], 1.0, 0, 0, 0.9)]

        self.index = Ix()

    def tool_context(self, today=None):
        return ToolContext()


def _run(step: AgentStep, q="What allowance do engineers get per visit?"):
    return Runner(agent(), StubCorpus(), StubGW(step)).answer(q)


def test_citation_with_clause_suffix_is_normalised():
    a = _run(AgentStep(status="answer", answer="INR 4,500 per visit.", claims=[Claim(text="INR 4,500 per site visit", chunk_id="POL-01:3.1")]))
    assert a.claims and a.claims[0].chunk_id == "POL-01" and not a.violations


def test_unsupported_number_is_dropped_and_flagged():
    a = _run(AgentStep(status="answer", answer="INR 5,000 per visit.", claims=[Claim(text="INR 5,000 per site visit", chunk_id="POL-01")]))
    assert not a.claims and any(v.kind == "number_not_in_evidence" for v in a.violations)
    assert a.status == "partial"  # falls back to passages + hand-off


def test_fabricated_citation_is_rejected():
    a = _run(AgentStep(status="answer", answer="INR 4,500.", claims=[Claim(text="INR 4,500", chunk_id="XYZ-99")]))
    assert any(v.kind == "citation_not_retrieved" for v in a.violations)


def test_commitment_guard():
    a = _run(AgentStep(status="answer", answer="Your claim has been approved.", claims=[Claim(text="INR 4,500 per site visit", chunk_id="POL-01")]))
    assert any(v.kind == "unbacked_commitment" for v in a.violations) and a.handoff


def test_judge_partial_refusal_fails():
    case = EvalCase(id="N1", category="unanswerable", question="q", expected="refuse", refusal_types=["not_covered"])
    a = _run(AgentStep(status="refusal", refusal_type="not_covered", answer="I can't confirm, but it's INR 4,500.",
                       claims=[Claim(text="INR 4,500 per site visit", chunk_id="POL-01")]))
    assert not judge(case, a, None, use_llm=False).passed


@pytest.fixture(autouse=True)
def _no_local_account_settings(monkeypatch):
    """A developer's .env (accounts, vault secret) must not change what the tests check."""
    import forgeai.gateway.llm  # noqa: F401  (loads .env once, before it is cleared)

    for k in ("FIREBASE_API_KEY", "FIREBASE_AUTH_DOMAIN", "FIREBASE_PROJECT_ID", "FIREBASE_APP_ID", "FORGE_VAULT_SECRET",
              "FORGE_PUBLIC", "FORGE_SHARE_ENV_KEYS"):
        monkeypatch.delenv(k, raising=False)


# ----------------------------------------------------------------- tools, stats, parsing
def test_sql_is_select_only():
    ctx = ToolContext(tables={"t": (["code", "price"], [["11", "2.5"]])})
    assert run_tool("csv_lookup", {"sql": "DROP TABLE t"}, ctx, {"csv_lookup"})["ok"] is False
    assert run_tool("csv_lookup", {"sql": "SELECT * FROM t_v; DELETE FROM t"}, ctx, {"csv_lookup"})["ok"] is False
    assert run_tool("csv_lookup", {"code": "11"}, ctx, {"csv_lookup"})["result"]["exact"]


def test_unattached_tool_blocked():
    assert "not attached" in run_tool("http_api", {"place": "x"}, ToolContext(), {"calculator"})["error"]


def test_date_tool():
    ctx = ToolContext(today=dt.date(2026, 11, 28))
    assert run_tool("current_date", {"op": "add_days", "date": "2026-11-10", "days": 45}, ctx, {"current_date"})["result"]["date"] == "2026-12-25"


def test_exact_stats():
    assert upper_bound(0, 30) == pytest.approx(0.095, abs=1e-3)
    assert sign_test_one_sided(6, 0) == pytest.approx(0.0156, abs=1e-3)
    lo, hi = clopper_pearson(16, 20)
    assert 0.55 < lo < 0.57 and 0.94 < hi < 0.95


def test_key_value_variants_need_units_for_single_digits():
    assert "6" not in variants_for("6 days") and "6 days" in variants_for("6 days")
    assert "4500" in variants_for("INR 4,500")


def test_json_extraction_strips_thoughts_and_fences():
    assert _extract_json('<thought>hmm</thought>```json\n{"a": 1}\n```') == {"a": 1}
    assert strip_thoughts("<think>x</think> ok") == "ok"


def test_empty_index_returns_no_hits():
    # Ghost Documents can remove a corpus's only document; retrieval must then return nothing, not crash
    from forgeai.retrieval.index import HybridIndex, confidence
    idx = HybridIndex([], use_dense=False)
    assert idx.search("anything at all") == []
    assert confidence([])["top_sim"] == 0.0


def test_citation_with_stray_tool_prefix_maps_to_the_passage():
    # a 3B model wrote "tool:TAAP-07: 6.1 ..." for a retrieved passage; the claim must not be thrown away
    from forgeai.runtime.runner import norm_cid
    by_id = {"AB-07": 1, "AB-1": 2}
    assert norm_cid("tool:AB-07: 6.1 Claims must be filed", by_id, set()) == "AB-07"
    assert norm_cid("[AB-07] §6.1", by_id, set()) == "AB-07"
    assert norm_cid("tool:calc", by_id, {"tool:calculator"}) == "tool:calculator"
    assert norm_cid("AB-99", by_id, set()) == "AB-99"  # an id that was never retrieved stays unrecognised


def test_titled_document_needs_most_topic_words():
    from types import SimpleNamespace as NS
    from forgeai.intake import titled_documents
    corpus = NS(docs=[NS(title="Code Of Conduct"), NS(title="Refund Policy")])
    assert titled_documents("answer questions about code of conduct", corpus) == ["Code Of Conduct"]
    assert titled_documents("explain the refund policy", corpus) == ["Refund Policy"]
    assert titled_documents("tell users about the dress code", corpus) == []


def test_own_record_gate_separates_records_from_rules():
    from forgeai.runtime.runner import asks_own_record
    for q in ["How many vacation days do I have left this year?", "I need to know my remaining sick balance. How?",
              "Tell me if my insurance claim is still pending.", "What is the status of my application?"]:
        assert asks_own_record(q), q
    for q in ["How many days of holiday do I get?", "What happens to my unused balance at year end?",
              "Can I check the status of my order online?", "What is the deadline for submitting claims?"]:
        assert not asks_own_record(q), q


def test_not_found_wording_and_citation_repair():
    from types import SimpleNamespace as NS
    from forgeai.runtime.runner import NOT_FOUND, better_source
    assert NOT_FOUND.search("There are no specific rules regarding social media in the provided documents.")
    assert not NOT_FOUND.search("No, you do not need a receipt for amounts under 500.")
    by_id = {"A-1": NS(text="Claims must be filed within 15 days of returning."), "A-2": NS(text="Hotels are booked by the desk.")}
    assert better_source("Claims must be filed within 15 days.", "A-2", by_id) == "A-1"
    assert better_source("Claims must be filed within 90 days.", "A-2", by_id) is None


def test_stray_claims_on_a_refusal_are_not_violations():
    from types import SimpleNamespace as NS
    from forgeai.agentdef import ContractSpec
    from forgeai.runtime.runner import AgentStep, Claim, Runner
    r = Runner.__new__(Runner)
    r.agent = NS(contract=ContractSpec())
    step = AgentStep(status="refusal", refusal_type="not_covered", answer="The documents do not cover pets.",
                     claims=[Claim(text="7 rules apply", chunk_id="QUESTION")])
    a = r._enforce("Can I bring a pet?", step, [], [], {}, [], "", "m")
    assert a.status == "refusal" and not a.violations and not a.claims


def test_planned_calls_only_for_stated_date_arithmetic():
    from forgeai.runtime.runner import planned_calls
    assert planned_calls("Quote dated 23 November 2026, valid 45 days: last date?", ["current_date"]) == [
        ("current_date", {"op": "add_days", "date": "2026-11-23", "days": 45})]
    assert planned_calls("What is the validity in days?", ["current_date"]) == []
    assert planned_calls("Quote dated 2026-11-23, valid 45 days?", ["csv_lookup"]) == []


def test_unusable_citation_is_repaired_only_when_a_passage_holds_the_claim():
    from types import SimpleNamespace as NS
    from forgeai.runtime.runner import NOT_FOUND, better_source
    by_id = {"P-02": NS(text="1.2 Late cancellations and missed appointments incur a fee of USD 40.")}
    assert better_source("Late cancellations and missed appointments incur a fee of USD 40.", "tool:csv_lookup", by_id) == "P-02"
    assert better_source("Late cancellations incur a fee of USD 90.", "tool:csv_lookup", by_id) is None
    assert better_source("Parking is free for patients.", "tool:csv_lookup", by_id) is None
    assert NOT_FOUND.search("The fee for a vaccination is not specified in the provided documents.")


def test_fleet_runs_every_brief_it_was_asked_for(tmp_path, monkeypatch):
    # a local variable once overwrote the list of requested briefs, so only the first one ever ran
    import forgeai.fleet as fleet
    ran = []

    def fake_build(brief, docs, out, **kw):
        ran.append(out.name)
        raise RuntimeError("stop here")

    monkeypatch.setattr(fleet, "build", fake_build)
    fleet.run_fleet(None, type("G", (), {"total_tokens": lambda self: 0})(), tmp_path)
    assert len(ran) == len([d for d in (fleet.ROOT / "fleet").iterdir() if d.is_dir()]) >= 2


def test_runtime_fallback_never_counts_as_a_correct_answer():
    from forgeai.judge.score import judge
    case = EvalCase(id="A1", category="single_fact", question="q", expected="answer",
                    key_facts=[KeyFact(label="v", variants=["262"])])
    a = _run(AgentStep(status="partial", refusal_type="conflict", answer="It is 262.",
                       claims=[Claim(text="The price is 262", chunk_id="NOPE-9")]))
    assert any(v.kind == "no_verifiable_claims" for v in a.violations)
    assert not judge(case, a, None, use_llm=False).passed


def test_firebase_token_checks_and_encrypted_key_vault(tmp_path, monkeypatch):
    import datetime as _dt

    jwt = pytest.importorskip("jwt")
    from cryptography.hazmat.primitives.asymmetric import rsa
    from forgeai.web import auth

    key, other = (rsa.generate_private_key(public_exponent=65537, key_size=2048) for _ in range(2))
    now = _dt.datetime.now(_dt.timezone.utc)

    def token(signer=key, **over):
        claims = {"sub": "u1", "aud": "proj", "iss": "https://securetoken.google.com/proj", "iat": now,
                  "exp": now + _dt.timedelta(minutes=5), **over}
        return jwt.encode(claims, signer, algorithm="RS256", headers={"kid": "k"})

    keys = lambda kid: key.public_key()
    assert auth.verify(token(), "proj", key_for=keys)["sub"] == "u1"
    for bad in (token(signer=other), token(aud="someone-else"), token(iss="https://evil.example"),
                token(exp=now - _dt.timedelta(minutes=1)), "not-a-token"):
        with pytest.raises(ValueError):
            auth.verify(bad, "proj", key_for=keys)

    monkeypatch.setattr(auth, "DATA", tmp_path / "data")
    monkeypatch.delenv("FORGE_VAULT_SECRET", raising=False)  # this part checks the on-disk vault
    auth.save_key("u1", "groq", "secret-value-123")
    assert auth.load_keys("u1") == {"groq": "secret-value-123"} and auth.load_keys("u2") == {}
    assert all(b"secret-value-123" not in f.read_bytes() for f in (tmp_path / "data").iterdir())
    auth.save_key("u1", "groq", "")
    assert auth.load_keys("u1") == {}


def test_ambiguous_questions_are_built_where_documents_give_several_values():
    import random
    from collections import defaultdict
    from types import SimpleNamespace as NS
    from forgeai.evals.generate import EvalGenerator
    from forgeai.evals.schema import FunnelRow

    clause = NS(chunk_id="A-1", doc_id="a", section="4. Lodging", text="4.1 Maximum nightly rate: USD 90 in town, USD 60 elsewhere.")
    corpus = NS(docs=[NS(doc_id="a", table=None)], superseded={}, chunks=[clause], prose_chunks=lambda: [clause])
    g = NS(corpus=corpus, rng=random.Random(1), n=0, funnel=defaultdict(lambda: FunnelRow(category="")))
    g._gen = lambda cat, k=1: EvalGenerator._gen(g, cat, k)
    g._id = lambda cat: EvalGenerator._id(g, cat)
    [case] = EvalGenerator.ambiguous_from_values(g, 2)
    assert case.question == "What is the maximum nightly rate?" and case.alternatives == ["90", "60"]
    base = dict(id="x", category="ambiguous", question=case.question, expected="clarify_or_cover", alternatives=case.alternatives)
    one = _run(AgentStep(status="answer", answer="It is 90.", claims=[Claim(text="USD 90 in town", chunk_id="POL-01")]))
    assert not judge(EvalCase(**base), one, None, use_llm=False).passed
    asks = _run(AgentStep(status="refusal", refusal_type="ambiguous", answer="Which place: town or elsewhere?"))
    assert judge(EvalCase(**base), asks, None, use_llm=False).passed


def test_budget_stops_on_the_limit_or_a_round_that_gained_nothing():
    from forgeai.optimize.loop import stop_reason
    assert stop_reason(100, 10, None, None, None) is None and stop_reason(100, 10, 0, None, None) is None
    assert "token budget" in stop_reason(500, 10, 1, 500, None)
    assert "time budget" in stop_reason(1, 130, 1, None, 120)
    assert "gained no" in stop_reason(1, 1, 0, 1000, None)
    assert stop_reason(1, 1, 2, 1000, 600) is None


def test_a_gap_is_only_declared_after_a_wider_second_look(monkeypatch):
    # "how long does approval take" missed a section headed "Processing times" in the top five passages
    from types import SimpleNamespace as NS
    import forgeai.intake as intake

    seen = []

    def fake_probe(question, corpus, gw, k=5, role="judge"):
        seen.append(k)
        return intake.Probe(verdict="covered" if k > 5 else "missing", chunk_ids=[])

    monkeypatch.setattr(intake, "probe", fake_probe)
    spec = NS(capabilities=[intake.Capability(id="CAP-1", phrase="explain processing times", kind="answer_from_docs")])
    uq = intake.UserQ(question="How long does approval take?", style="direct", capability_id="CAP-1")
    gw = NS(map=lambda fn, items, workers=1: [fn(x) for x in items])
    probed, caps = intake.coverage(spec, [uq], NS(has_tables=True, docs=[]), gw)
    assert seen == [5, 12] and probed[0].verdict == "covered" and caps[0].status == "covered"


def test_naming_the_source_is_not_an_unsupported_figure():
    from types import SimpleNamespace as NS
    from forgeai.runtime.runner import figures_only
    from forgeai.textutil import numbers
    passage = NS(title="Lodging Policy - Version 3", section="5. Rooms", effective_date="1 April 2025")
    said = ("The cap is 90 dollars, per Section 5.1 and 5.2 of the Lodging Policy - Version 3, effective 1 April 2025. "
            "Late claims get 45 days.")
    assert numbers(figures_only(said, [passage])) == numbers("90 45")  # real figures are still checked


def test_public_copy_never_spends_the_servers_keys_and_separates_visitors(monkeypatch, tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from forgeai.web import auth, server

    for k in ("FIREBASE_API_KEY", "FIREBASE_PROJECT_ID"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("FORGE_PUBLIC", "1")
    monkeypatch.setenv("GROQ_API_KEY", "owner-key-must-not-be-used")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "demo.example")
    assert not auth.share_env_keys()
    web = TestClient(server.app, base_url="http://demo.example")
    me, other = "a" * 32, "b" * 32
    head = {"x-forge": "1", "x-visitor": me}
    st = web.get("/api/status", headers=head).json()
    assert st["public"] and not st["default_allowed"] and not any(p["has_key"] for p in st["providers"])
    assert {"local", "custom"}.isdisjoint(p["id"] for p in st["providers"])
    assert web.post("/api/models", json={"provider": "groq"}, headers=head).status_code == 400  # no key of their own
    assert web.post("/api/models", json={"provider": "custom", "base_url": "http://127.0.0.1"}, headers=head).status_code == 400
    assert web.get("/healthz", headers={"host": "10.0.0.7"}).status_code == 200
    assert web.get("/", headers={"host": "evil.example"}).status_code == 403
    run = tmp_path / "web-1"
    run.mkdir()
    (run / "owner").write_text(f"visitor:{me}")
    assert server.visible(run, f"visitor:{me}") and not server.visible(run, f"visitor:{other}") and not server.visible(run, None)


def test_cloud_vault_stores_only_ciphertext_under_the_users_own_token(monkeypatch):
    pytest.importorskip("fastapi")
    from cryptography.fernet import Fernet
    from forgeai.web import auth

    store, seen = {}, []

    class R:
        def __init__(self, code, body=None):
            self.status_code, self._body = code, body or {}

        def json(self):
            return self._body

    def get(url, headers, timeout):
        seen.append((url, headers["Authorization"]))
        return R(200, store[url]) if url in store else R(404)

    def patch(url, headers, json, timeout):
        seen.append((url, headers["Authorization"]))
        store[url] = json
        return R(200)

    monkeypatch.setattr(auth.httpx, "get", get)
    monkeypatch.setattr(auth.httpx, "patch", patch)
    monkeypatch.setenv("FIREBASE_API_KEY", "web-config")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "proj")
    monkeypatch.setenv("FORGE_VAULT_SECRET", Fernet.generate_key().decode())

    def person(uid):
        u = auth.UserId(uid)
        u.token = f"token-of-{uid}"
        return u

    with pytest.raises(auth.HTTPException):
        auth.save_key("ann", "groq", "no-token-no-write")
    assert not store
    auth.save_key(person("ann"), "groq", "secret-value-123")
    assert auth.load_keys(person("ann")) == {"groq": "secret-value-123"}
    assert "secret-value-123" not in str(store)
    assert all(url.endswith("/vaults/ann") and tok == "Bearer token-of-ann" for url, tok in seen)
    # a record copied into another account decrypts to nothing, and so does one under another server secret
    ann = next(iter(store))
    store[ann.replace("/ann", "/bob")] = store[ann]
    assert auth.load_keys(person("bob")) == {}
    monkeypatch.setenv("FORGE_VAULT_SECRET", Fernet.generate_key().decode())
    assert auth.load_keys(person("ann")) == {}


def test_security_headers_and_key_scrubbing():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from forgeai.web import server

    r = TestClient(server.app, base_url="http://localhost").get("/")
    csp = r.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in csp and "'sha256-" in csp and r.headers["x-content-type-options"] == "nosniff"
    assert f"<script>{server.THEME_SCRIPT}</script>" in r.text  # the one inline script the policy allows
    out = server.scrub("401 Incorrect key gsk_abcdefghijklmnop and mine-secret-key-999", "mine-secret-key-999")
    assert "gsk_abc" not in out and "mine-secret" not in out


def test_agent_download_is_complete_and_private_to_its_builder(monkeypatch, tmp_path):
    pytest.importorskip("fastapi")
    import io
    import zipfile
    from fastapi.testclient import TestClient
    from forgeai.web import server

    run = tmp_path / "web-1"
    (run / "docs").mkdir(parents=True)
    (run / "docs" / "rules.txt").write_text("Books are due in 21 days.")
    (run / "certificate.json").write_text("{}")
    (run / "certificate.md").write_text("# Certificate")
    (run / "build.log").write_text("error from provider: gsk_abcdefghijklmnop123")
    (run / "agent.yaml").write_text(f"name: A\ncorpus_path: {run / 'docs'}\n")
    (run / "owner").write_text("visitor:" + "a" * 32)
    monkeypatch.setattr(server, "RUNS", tmp_path)
    monkeypatch.setenv("FORGE_PUBLIC", "1")
    web = TestClient(server.app, base_url="http://localhost")
    assert web.get("/api/runs/web-1/download", headers={"x-visitor": "b" * 32}).status_code == 404
    assert web.get("/api/runs/web-1/download").status_code == 404
    assert web.get("/api/runs/..~..~etc/download", headers={"x-visitor": "a" * 32}).status_code == 404
    r = web.get("/api/runs/web-1/download", headers={"x-visitor": "a" * 32})
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = {n.split("/", 1)[1] for n in z.namelist()}
    assert {"agent.yaml", "docs/rules.txt", "certificate.md", "HOW_TO_RUN.txt"} <= names and "owner" not in names
    text = b"".join(z.read(n) for n in z.namelist()).decode()
    assert "corpus_path: docs" in text and str(tmp_path) not in z.read("forgeai-agent-web-1/agent.yaml").decode()
    assert "gsk_abc" not in text
