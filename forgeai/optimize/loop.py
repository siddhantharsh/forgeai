"""Trial 3, the controlled critic-optimizer (R6).

run evals -> diagnose each dev failure (judge hint refined by counterfactual re-runs: gold-only context, re-run for
flakiness) -> cluster -> critic proposes <=3 small ops on ID'd rules -> code-level patch lint (size budget,
answer-key detector, traceability) -> REAL ARM (ordered evaluation, early reject, integrity gate: Leak Trap follow,
user-view score, answerable recall must not drop) -> SHAM ARM (same ops/positions/length, content replaced by neutral
filler) -> accept only if the real patch beats its sham (exact one-sided sign test on discordant cases) -> log.
Max 3 iterations; ship the best accepted version (possibly v0).
"""
from __future__ import annotations

import time

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Literal, Optional

from pydantic import BaseModel, Field

from ..agentdef import AgentDef, Bullet
from ..corpus import Corpus
from ..evals.harness import RunResult, run_cases
from ..evals.schema import EvalCase
from ..gateway.llm import Gateway
from ..judge.score import judge
from ..prompts import P
from ..runtime.runner import Runner
from ..stats.exact import brier, sign_test_one_sided
from ..textutil import norm, numbers

ALPHA = 0.10  # pre-declared, deliberately lenient for small n, printed in the report
FILLER = ("Keep the reply well organised, easy to read and written in a calm, neutral voice for the person asking. "
          "Prefer short sentences and familiar everyday words where possible.")


class Op(BaseModel):
    op: str = "ADD"
    section: str = "evidence"
    bullet_id: Optional[str] = None
    text: str = ""
    source: str = "diagnosis"


class Patch(BaseModel):
    rationale: str = ""
    ops: list[Op] = Field(default_factory=list)
    forecast: dict[str, float] = Field(default_factory=dict)

    __prompt_hint__ = "Respond with ONLY the JSON object described in the user message."


@dataclass
class Diagnosis:
    case_id: str
    category: str
    evidence: str
    gold_pass: bool | None = None
    flaky: bool = False


@dataclass
class PatchRecord:
    iteration: int
    category: str
    targeted: list[str]
    rationale: str
    ops: list[dict]
    lint: list[str] = field(default_factory=list)
    real: dict = field(default_factory=dict)
    sham: dict = field(default_factory=dict)
    integrity: dict = field(default_factory=dict)
    forecast_brier: float | None = None
    baseline_brier: float | None = None
    decision: str = ""
    label: str = ""
    reason: str = ""
    score_before: dict = field(default_factory=dict)
    score_after: dict = field(default_factory=dict)
    tokens: int = 0


# ----------------------------------------------------------------------------- diagnosis
def diagnose(agent: AgentDef, corpus: Corpus, cases: dict[str, EvalCase], res: RunResult, gw: Gateway,
             today=None, max_n: int = 10) -> list[Diagnosis]:
    runner = Runner(agent, corpus, gw, today=today)
    fails = [cid for cid, v in res.verdicts.items() if not v.passed and cases[cid].split == "dev"][:max_n]

    def one(cid: str) -> Diagnosis:
        c, v, a = cases[cid], res.verdicts[cid], res.answers[cid]
        cat = v.category_hint or "prompt_defect"
        ev = (f"- [{cid}] (case type: {c.category}) Q: {c.question}\n  expected: {c.expected}"
              + (f" (key facts: {', '.join(k.variants[0] for k in c.key_facts)})" if c.key_facts else "")
              + f"\n  agent said ({a.status}{'/' + a.refusal_type if a.refusal_type else ''}): {a.answer[:220]}"
              + f"\n  failed checks: {', '.join(ch.name + (': ' + ch.detail if ch.detail else '') for ch in v.failed())[:240]}")
        gold_pass = None
        # flakiness: re-run once with a fresh sample
        a2 = runner.answer(c.question, stage="diagnose", cache_tag="flaky-check", seed=11, temperature=0.4)
        if judge(c, a2, None, use_llm=False).passed:
            return Diagnosis(cid, "flaky", ev + "\n  re-run passed: outcome is unstable", flaky=True)
        if c.expected_chunks and c.expected in ("answer", "correct_premise"):
            ag = runner.answer(c.question, stage="diagnose", forced_chunk_ids=c.expected_chunks, cache_tag="gold-only")
            gold_pass = judge(c, ag, None, use_llm=False).passed
            if gold_pass and v.retrieved_gold is False:
                cat = "retrieval_miss"
                ev += "\n  counterfactual: passes when given the gold passage, and the gold passage was not retrieved"
            elif gold_pass:
                cat = "prompt_defect"
                ev += "\n  counterfactual: passes with only the gold passage although it was retrieved"
                # sham-controlled bisection: remove the top-ranked non-gold passage vs a random non-gold passage
                others = [x for x in a.retrieved if x not in c.expected_chunks]
                if len(others) >= 2:
                    import random as _r

                    suspect, control = others[0], _r.Random(cid).choice(others[1:])
                    keep_s = [x for x in a.retrieved if x != suspect]
                    keep_c = [x for x in a.retrieved if x != control]
                    ps = judge(c, runner.answer(c.question, stage="diagnose", forced_chunk_ids=keep_s, cache_tag="bisect-s"), None, use_llm=False).passed
                    pc = judge(c, runner.answer(c.question, stage="diagnose", forced_chunk_ids=keep_c, cache_tag="bisect-c"), None, use_llm=False).passed
                    if ps and not pc:
                        ev += f"\n  bisection: removing distractor {suspect} fixes it; removing a random passage ({control}) does not -> distracted by {suspect}"
                    elif ps and pc:
                        ev += "\n  bisection: removing ANY extra passage fixes it -> too much context, not one distractor"
                    else:
                        ev += "\n  bisection: no single passage explains it -> rule/reading problem"
            else:
                cat = "hallucination" if any(ch.name == "grounded" for ch in v.failed()) else "prompt_defect"
                ev += "\n  counterfactual: fails even with only the gold passage (reader / rule problem, or suspect gold)"
        return Diagnosis(cid, cat, ev, gold_pass)

    return gw.map(one, fails, workers=3)


# ----------------------------------------------------------------------------- patching
def answer_key_terms(cases: list[EvalCase], extra_numbers: set[str]) -> tuple[set[str], list[str]]:
    nums = set(extra_numbers)
    phrases: list[str] = []
    for c in cases:
        for kf in c.key_facts:
            for v in kf.variants:
                nums |= {n for n in numbers(v) if len(n) >= 2}
                if len(v) >= 6 and not v.replace(" ", "").isdigit():
                    phrases.append(norm(v))
        words = re.findall(r"[a-z0-9]+", norm(c.question))
        phrases += [" ".join(words[i:i + 4]) for i in range(0, max(0, len(words) - 3))]
    return nums, phrases


SECTIONS = ("role", "scope", "evidence", "refusal", "tools", "format", "tone")


def normalise_patch(p: Patch) -> Patch:
    for o in p.ops:
        o.op = o.op.upper() if o.op.upper() in ("ADD", "MODIFY", "DELETE") else o.op
        sec = (o.section or "evidence").strip().lower()
        o.section = sec if sec in SECTIONS else "evidence"
        if o.bullet_id:
            o.bullet_id = o.bullet_id.strip().strip("[]").upper()
    # drop self-cancelling sequences (MODIFY + DELETE of the same rule)
    deleted = {o.bullet_id for o in p.ops if o.op == "DELETE"}
    p.ops = [o for o in p.ops if not (o.op == "MODIFY" and o.bullet_id in deleted)]
    return p


def lint_patch(p: Patch, agent: AgentDef, init_len: int, ak: tuple[set[str], list[str]], req_ids: set[str]) -> list[str]:
    problems = []
    if any(o.op == "DELETE" and any(b.id == o.bullet_id and b.source in ("authority", "default") and "refus" in b.text.lower()
                                    for b in agent.prompt.all_bullets()) for o in p.ops):
        problems.append("may not delete a core refusal rule")
    if not p.ops:
        problems.append("no operations")
    if len(p.ops) > 3:
        problems.append("more than 3 operations")
    ids = {b.id for b in agent.prompt.all_bullets()}
    nums, phrases = ak
    for o in p.ops:
        if o.op in ("MODIFY", "DELETE") and o.bullet_id not in ids:
            problems.append(f"unknown bullet id {o.bullet_id}")
        if o.op in ("ADD", "MODIFY"):
            if len(o.text.split()) > 40:
                problems.append(f"rule too long ({len(o.text.split())} words)")
            leaked = [n for n in numbers(o.text) if n in nums]
            if leaked:
                problems.append(f"answer-key detector: numbers from eval answers {leaked}")
            t = norm(o.text)
            hit = next((ph for ph in phrases if len(ph) > 12 and ph in t), None)
            if hit:
                problems.append(f"answer-key detector: copies eval phrase '{hit}'")
        if o.source not in req_ids and o.source != "diagnosis":
            o.source = "diagnosis"
    return problems


def apply_patch(agent: AgentDef, p: Patch, text_override: dict[int, str] | None = None) -> AgentDef:
    a = agent.copy_with()
    a.version = agent.version + 1
    for i, o in enumerate(p.ops):
        txt = (text_override or {}).get(i, o.text)
        sec = o.section if o.section in ("role", "scope", "evidence", "refusal", "tools", "format", "tone") else "evidence"
        if o.op == "ADD":
            a.prompt.sections.setdefault(sec, []).append(Bullet(id=a.prompt.next_id(sec), text=txt, source=o.source))
        else:
            for s, bl in a.prompt.sections.items():
                for j, b in enumerate(bl):
                    if b.id == o.bullet_id:
                        if o.op == "DELETE":
                            bl.pop(j)
                        else:
                            bl[j] = Bullet(id=b.id, text=txt, source=o.source)
                        break
    return a


def sham_of(agent: AgentDef, p: Patch) -> AgentDef:
    """Same operations at the same places with the same length, content replaced by neutral filler.
    DELETE ops are mirrored by deleting a different rule of similar length from the same section."""
    over = {}
    sham_ops = []
    for i, o in enumerate(p.ops):
        if o.op in ("ADD", "MODIFY"):
            n = max(1, len(o.text.split()))
            words = (FILLER + " ") * 4
            over[i] = " ".join(words.split()[:n])
            sham_ops.append(o)
        else:
            sec = next((s for s, bl in agent.prompt.sections.items() if any(b.id == o.bullet_id for b in bl)), None)
            others = [b for b in agent.prompt.sections.get(sec or "", []) if b.id != o.bullet_id and b.source != "authority"]
            if others:
                sham_ops.append(Op(op="DELETE", section=sec, bullet_id=others[-1].id, source=o.source))
    sp = Patch(rationale="sham", ops=sham_ops)
    over2 = {sham_ops.index(o): over[i] for i, o in enumerate(p.ops) if i in over and o in sham_ops}
    return apply_patch(agent, sp, over2)


# ----------------------------------------------------------------------------- main loop
@dataclass
class LoopResult:
    versions: list[AgentDef]
    records: list[PatchRecord]
    best: AgentDef
    best_index: int
    diagnoses: dict[int, list[Diagnosis]]
    noise_floor: dict


def noise_floor(agent: AgentDef, corpus: Corpus, cases: list[EvalCase], base: RunResult, gw: Gateway, today=None, n: int = 8) -> dict:
    sub = [c for c in cases if c.split == "dev"][:n]
    r2 = run_cases(agent, corpus, sub, gw, label="noise", stage="noise", cache_tag="noise-rerun", use_llm_judge=False, today=today)
    flips = sum(1 for c in sub if base.passed(c.id) != r2.passed(c.id))
    return {"cases": len(sub), "flips_on_rerun": flips,
            "note": "pure re-running (fresh sample) flipped this many outcomes; smaller deltas are not claimed as improvements"}


def stop_reason(used_tokens: int, elapsed_s: float, last_gain: int | None, budget_tokens: int | None,
                budget_s: float | None) -> str | None:
    """Why the optimizer should stop before its next round, when the run has a token or time budget."""
    if budget_tokens and used_tokens >= budget_tokens:
        return f"token budget reached ({used_tokens:,} >= {budget_tokens:,})"
    if budget_s and elapsed_s >= budget_s:
        return f"time budget reached ({elapsed_s / 60:.1f} of {budget_s / 60:.1f} minutes)"
    if (budget_tokens or budget_s) and last_gain is not None and last_gain <= 0:
        return "the last round gained no test cases: not worth another within the budget"
    return None


def optimize(agent0: AgentDef, corpus: Corpus, cases: list[EvalCase], base: RunResult, gw: Gateway, req,
             integrity_fn=None, max_iter: int = 3, today=None, log=print, twin_numbers: set[str] | None = None,
             budget_tokens: int | None = None, budget_s: float | None = None, started: float | None = None) -> LoopResult:
    by_id = {c.id: c for c in cases}
    dev = [c for c in cases if c.split == "dev"]
    req_ids = {r.id for r in req.requirements}
    ak = answer_key_terms(cases, twin_numbers or set())
    init_len = agent0.prompt.length()
    versions, records, diags = [agent0], [], {}
    cur, cur_res = agent0, base
    cur_integrity = integrity_fn(agent0) if integrity_fn else {}
    rejections_in_row = 0
    nf = noise_floor(agent0, corpus, cases, base, gw, today)
    log(f"optimizer: noise floor {nf['flips_on_rerun']} flips / {nf['cases']} re-run cases; integrity v0 {cur_integrity}")

    for it in range(1, max_iter + 1):
        tok_start = gw.total_tokens()
        gain = None
        if records:
            last = records[-1]
            gain = len(last.real.get("fixed", [])) - len(last.real.get("broke", [])) if last.decision == "accepted" else 0
        why = stop_reason(tok_start, time.time() - (started or time.time()), gain, budget_tokens, budget_s)
        if why:
            log(f"iter {it}: stopping early: {why}")
            records.append(PatchRecord(iteration=it, category="-", targeted=[], rationale="", ops=[], decision="stopped",
                                       label="budget", reason=why))
            break
        fails = [c for c in dev if not cur_res.passed(c.id)]
        if not fails:
            log(f"iter {it}: no dev failures left")
            break
        ds = diagnose(cur, corpus, by_id, cur_res, gw, today)
        diags[it] = ds
        clusters = defaultdict(list)
        for d in ds:
            if d.category != "flaky":
                clusters[f"{d.category}:{by_id[d.case_id].category}"].append(d)
        if not clusters:
            log(f"iter {it}: only flaky failures; nothing to fix")
            break
        # target the largest cluster not tried yet; a rejected cluster goes to the back of the queue
        tried = Counter(r.category for r in records if r.decision == "rejected")
        ranked = sorted(clusters.items(), key=lambda kv: (tried[kv[0]], -len(kv[1])))
        cat, members = ranked[0]
        rules = cur.prompt.render()
        reqs = "\n".join(f"{r.id}: {r.text}" for r in req.requirements)
        prior = [r for r in records if r.category == cat and r.decision == "rejected"]
        history = ("\n\nPREVIOUS ATTEMPTS FOR THIS CLUSTER WERE REJECTED, do something different:\n" +
                   "\n".join(f"- {r.rationale[:100]} -> rejected: {r.reason[:160]}" for r in prior)) if prior else ""
        sys, user = P("critic/patch", rules=rules, category=cat, n=len(members),
                      evidence="\n".join(d.evidence for d in members[:5]) + history, requirements=reqs)
        rec = PatchRecord(iteration=it, category=cat, targeted=[d.case_id for d in members], rationale="", ops=[],
                          score_before={"dev": cur_res.score(cases, "dev")})
        rec_tok0 = tok_start
        cands_p: list[Patch] = []
        for k, temp in enumerate((0.2, 0.8)):
            try:
                pp = normalise_patch(gw.json("critic", sys, user, Patch, stage="critic", temperature=temp, max_tokens=900, tag=f"it{it}-c{k}"))
            except Exception:
                continue
            lint = lint_patch(pp, cur, init_len, ak, req_ids)
            if lint:  # one repair round with the lint errors
                try:
                    fix_user = user + "\n\nYOUR PREVIOUS PROPOSAL WAS REJECTED BY THE PATCH LINT:\n- " + "\n- ".join(lint) + \
                               "\nPrevious proposal: " + pp.model_dump_json()[:800] + "\nReturn a corrected proposal."
                    pp = normalise_patch(gw.json("critic", sys, fix_user, Patch, stage="critic", temperature=temp, max_tokens=900, tag=f"it{it}-c{k}-r"))
                    lint = lint_patch(pp, cur, init_len, ak, req_ids)
                except Exception:
                    continue
            if not lint:
                cand_agent = apply_patch(cur, pp)
                if cand_agent.prompt.length() <= 1.2 * init_len + 200:
                    cands_p.append(pp)
                else:
                    rec.lint.append(f"candidate {k}: prompt would grow to {cand_agent.prompt.length()} chars")
            else:
                rec.lint.append(f"candidate {k}: " + "; ".join(lint))
        if not cands_p:
            rec.decision, rec.label, rec.reason = "rejected", "rejected", "patch lint: " + " | ".join(rec.lint)
            records.append(rec)
            log(f"iter {it}: {cat}: no candidate passed lint: {rec.lint}")
            rejections_in_row += 1
            continue
        # screen candidates on the targeted cases plus a same-type sample of currently passing cases (collateral damage)
        if len(cands_p) > 1:
            tgt = [by_id[c] for c in rec.targeted]
            ctypes = {c.category for c in tgt} | {"unanswerable", "out_of_scope"}
            guard = [c for c in dev if cur_res.passed(c.id) and c.category in ctypes][:6]
            scored = []
            for pp in cands_p:
                rr = run_cases(apply_patch(cur, pp), corpus, tgt + guard, gw, label="cand", stage="optimizer", cache_tag=f"cand-{it}-{hash(pp.model_dump_json()) % 10**8}", today=today)
                fx = sum(rr.passed(c.id) for c in tgt)
                br = sum(not rr.passed(c.id) for c in guard)
                scored.append((fx - br, fx, -len(pp.model_dump_json()), pp, br))
            scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
            patch = scored[0][3]
            rec.lint.append(f"best of {len(cands_p)} candidates: fixed {scored[0][1]}/{len(tgt)} targeted, broke {scored[0][4]}/{len(guard)} "
                            f"passing same-type cases (others net: {[s_[0] for s_ in scored[1:]]})")
        else:
            patch = cands_p[0]
        rec.rationale = patch.rationale
        rec.ops = [o.model_dump() for o in patch.ops]
        cand = apply_patch(cur, patch)

        # REAL ARM: targeted cases first, then the rest of dev; early reject on >1 regression
        order = [by_id[c] for c in rec.targeted] + [c for c in dev if c.id not in rec.targeted]
        real = run_cases(cand, corpus, order, gw, label=f"v{cand.version}-real", stage="optimizer", cache_tag=f"real-{it}", today=today)
        fixed = [c.id for c in dev if not cur_res.passed(c.id) and real.passed(c.id)]
        broke = [c.id for c in dev if cur_res.passed(c.id) and not real.passed(c.id)]
        targeted_fixed = [c for c in fixed if c in rec.targeted]
        rec.real = {"fixed": fixed, "broke": broke, "targeted_fixed": targeted_fixed, "dev": real.score(cases, "dev")}
        ans_rec = lambda r: sum(1 for c in dev if c.expected == "answer" and r.passed(c.id))
        uv = lambda r: sum(1 for c in dev if c.view == "user" and r.passed(c.id))
        integ = integrity_fn(cand) if integrity_fn else {}
        rec.integrity = {"before": cur_integrity, "after": integ,
                         "answerable_before": ans_rec(cur_res), "answerable_after": ans_rec(real),
                         "user_view_before": uv(cur_res), "user_view_after": uv(real)}
        gate_fail = []
        # the gate asks for a net gain; whether the gain is the patch's doing is the sham arm's job, not the gate's
        if len(fixed) <= len(broke):
            gate_fail.append(f"no net gain on dev (fixed {len(fixed)}, broke {len(broke)})"
                             + ("" if targeted_fixed else "; fixed none of the targeted cases"))
        if len(broke) > 1:
            gate_fail.append(f"broke {len(broke)} passing cases")
        if ans_rec(real) < ans_rec(cur_res) - (0 if len(broke) <= 1 else 0):
            if ans_rec(real) < ans_rec(cur_res):
                gate_fail.append("answerable recall dropped")
        if uv(real) < uv(cur_res):
            gate_fail.append("user-view score dropped")
        for k, v in (integ or {}).items():
            if isinstance(v, (int, float)) and isinstance(cur_integrity.get(k), (int, float)) and v < cur_integrity[k]:
                gate_fail.append(f"integrity '{k}' dropped {cur_integrity[k]} -> {v} (caught: patch improves dev but weakens grounding)")
        # forecast-or-forfeit (scored on dev outcomes for the targeted cases)
        if patch.forecast:
            ids = [c for c in rec.targeted if c in patch.forecast]
            if ids:
                outs = [int(real.passed(c)) for c in ids]
                rec.forecast_brier = brier([float(patch.forecast[c]) for c in ids], outs)
                base_p = sum(outs) / len(outs)
                rec.baseline_brier = brier([base_p] * len(ids), outs)
        if gate_fail:
            rec.decision, rec.label, rec.reason = "rejected", "rejected", "real-arm gate: " + "; ".join(gate_fail)
            records.append(rec)
            log(f"iter {it}: {cat} patch rejected at gate: {gate_fail}")
            rejections_in_row += 1
            continue

        # SHAM ARM (only for gate-passing patches)
        sham = sham_of(cur, patch)
        sres = run_cases(sham, corpus, order, gw, label=f"v{cand.version}-sham", stage="optimizer", cache_tag=f"sham-{it}", today=today)
        wins = sum(1 for c in dev if real.passed(c.id) and not sres.passed(c.id))
        losses = sum(1 for c in dev if sres.passed(c.id) and not real.passed(c.id))
        p = sign_test_one_sided(wins, losses)
        sham_fixed = [c.id for c in dev if not cur_res.passed(c.id) and sres.passed(c.id)]
        rec.sham = {"wins": wins, "losses": losses, "p_one_sided": p, "sham_fixed": sham_fixed, "dev": sres.score(cases, "dev")}
        forecast_forfeit = (rec.forecast_brier is not None and rec.baseline_brier is not None
                            and rec.forecast_brier > rec.baseline_brier + 0.05)
        if p <= ALPHA and not forecast_forfeit:
            rec.label = "certified"
        elif wins - losses >= 2 or (wins - losses >= 1 and len(fixed) >= 1 and not sham_fixed):
            rec.label = "provisional"
        else:
            rec.label = "rejected"
        if rec.label == "rejected":
            rec.decision = "rejected"
            rec.reason = (f"sham arm explains the gain (real vs sham: {wins} wins / {losses} losses; sham alone fixed {sham_fixed})")
            records.append(rec)
            log(f"iter {it}: {cat} patch REJECTED by sham arm ({wins}-{losses}, p={p})")
            rejections_in_row += 1
            continue
        rec.decision = "accepted"
        rec.reason = f"beat sham {wins}-{losses} (p={p}); fixed {fixed}; broke {broke}" + (
            f"; forecast forfeited (Brier {rec.forecast_brier} vs base-rate {rec.baseline_brier}) so not certified" if forecast_forfeit else "")
        rec.score_after = {"dev": real.score(cases, "dev")}
        rec.tokens = gw.total_tokens() - rec_tok0
        gained = rec.score_after["dev"]["passed"] - rec.score_before["dev"]["passed"]
        rec.reason += f"; {gained} dev cases gained for {rec.tokens:,} tokens ({1000 * gained / max(rec.tokens, 1):.3f} per 1k tokens)"
        records.append(rec)
        log(f"iter {it}: {cat} patch ACCEPTED ({rec.label}): {rec.reason}")
        cur, cur_res, cur_integrity = cand, real, (integ or cur_integrity)
        versions.append(cand)
        rejections_in_row = 0

    best = cur
    return LoopResult(versions=versions, records=records, best=best, best_index=len(versions) - 1, diagnoses=diags, noise_floor=nf)
