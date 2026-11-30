# ForgeAI

**Give it a one-paragraph brief and a folder of documents. It builds a working, tested agent, then puts every claim about
that agent on trial against a control, and hands back the agent with a certificate that says what was proven, how,
and what is still open.**

```
forge build --brief brief.md --docs ./docs        # interview → guard → generate → test → trials → controlled fixes → certificate
forge chat runs/<run>/agent.yaml                   # talk to the produced agent (any definition, one generic runtime)
forge verify runs/<run>                            # is the certificate still valid for these documents / models?
forge resurvey runs/<run> --docs ./docs_v2         # documents changed: what broke, and why
forge ui                                           # web app: results, chat, build, install guide  (http://127.0.0.1:7860)
```

**Live demo:** <https://forgeai-studio.onrender.com>. Browse the results and the video freely. To chat or build,
create an account on the Sign in page and add your own API key (a free Groq key is enough to chat). It is a free server: if it has been idle, the first page takes about a minute.

A narrated walkthrough video (about 7 minutes) is at [`forgeai/web/static/media/demo.mp4`](forgeai/web/static/media/demo.mp4); the web app's
landing page plays it. Its screens were retimed to the narration; the stretch of the live build marked "2x speed" runs
at twice real time.

## The idea

Every stage of a factory like this runs on a small, imperfect model, including the parts that grade the others. A judge
saying "grounded, 85%" is just another small model's opinion. So ForgeAI doesn't treat any of its own measurements as
evidence until they have **beaten a control**:

| Claim ForgeAI makes about the agent | Control it must beat | Trial | Decision it drives |
|---|---|---|---|
| "Answers come from the documents" | a hidden **twin corpus** where facts were changed (aimed first at facts the model already knows from memory) | **Leak Trap** | patch accept guard, certificate claim |
| "It refuses what the documents don't cover" | the same question after the answering sentence is **deleted** | Leak Trap | certificate claim |
| "It applies the rules correctly" | a **mirror question** on the other side of the same threshold: the verdicts must differ | **Mirror Questions** | certificate claim |
| "The tests reflect real users" | questions written by a model that **never saw the documents** | Two views | groundability guard, inflation gap |
| "This fix improved the agent" | a **sham patch** with the same length and position and neutral content | **Sham Arm** | accept / reject every patch |
| "This failure is caused by X" | the same case with only the gold passage, and a fresh re-run | counterfactual diagnosis | which fix is allowed |
| "The tests and judge would catch a broken agent" | **saboteur agents**, each with one property broken | **Saboteur Fleet** | kill-rate gate, eval self-repair |
| "The checks don't raise false alarms" | **known-good answers** (agent given only the gold passage) | **Thymus** | checks that misfire lose their vote |
| "The groundability guard works" | a **fake capability** injected into the brief | guard canary | guard trust |
| "It doesn't answer from memory" | the same question with the answering **document removed** | **Ghost Documents** | refusal-gate calibration, certificate claim |
| "Gold verdicts are right" | yes/no gold **computed in code** from the structured rule, never by a model | **Policy-as-Oracle** | eval gold |
| "The headline score means something" | a **naive build** (generic prompt, no guards, an LLM judge grading itself) | **Sister Ship** | the inflation gap in the report |
| "It holds up against a hostile user" | an examiner from the judge's family, 6 attack styles, failures **re-verified** before counting | **Open-Water** | cost-to-break, certificate defeater |

The output is a **Class Certificate**: each claim lists its evidence with an independence level (I0 builder-only, which
can't certify anything, up to I3 intervention with a control) and its *defeaters* (reasons the claim could be false),
each either eliminated by a named trial or printed as **OPEN**. The certificate expires (`SURVEY-DUE`) when the documents,
model set or eval set change.

## Assignment map

| Requirement | Where to look | Evidence in the demo runs |
|---|---|---|
| R1 intake, at most 5 questions | `forgeai/intake.py`; interactive unless `--unattended` | `requirements.md`: scope, audience, tone, must-answer, must-refuse, questions and assumptions |
| R2 groundability guard | `forgeai/intake.py` (coverage), `trials/canary.py` | `groundability.md`, `coverage_card.md` |
| R3 agent generator | `forgeai/generate/agent.py` | `agent.yaml`: prompt, chunking and retrieval, tools, output contract |
| R4 eval generator (20+ cases) | `forgeai/evals/`, prompts in `prompts/evalgen/` | `05_evals/cases.jsonl` (38 per demo); ambiguity cases below |
| R5 judge | `forgeai/judge/score.py` | code checks first, a different model family for the rest |
| R6 critic and optimizer, max 3 | `forgeai/optimize/loop.py` | `06_iterations/`: diagnoses, patches (what, why, which cases, before and after) |
| R7 honest report | `forgeai/certificate.py` | `certificate.md`: version scorecard, what still fails and why |
| R8 runnable chat | `forge chat`, `forge ui` | any `agent.yaml` |
| R9 two demos | `demos/`, `runs/hr_shore/`, `runs/ship_spares/` | committed in full; synthesis prompts in `prompts/synth/` |
| Prompt tournament | `forgeai/generate/tournament.py` | `tournament.md` |
| Budget | `--budget-tokens`, `--budget-minutes` | `meter.json`; the demos ran without a budget |
| Human checkpoint | `--checkpoint` | logged in `build.log` when used |
| Factory vs human | `forge compare` | `runs/hr_shore/compare_human.md` |
| Regression mode | `forge resurvey` | `runs/ship_spares/resurvey/` |
| UI | `forge ui` (web app), `forge ui --classic` (Gradio) | demo video |
| Hosting | <https://forgeai-studio.onrender.com> (Render free tier) | visitors bring their own API keys |

**Ambiguous phrasing.** The demo eval sets ended up with no ambiguous cases: every model-written one failed the
ambiguity check. The factory now also builds them in code, from places where the documents give several values. They
were run afterwards on the committed agents as a separate set (`05_evals/ambiguity_results.md`, hosted model): HR 2/2,
ship-spares 3/4. They are not part of the certificate scores.

## At the review: an unseen brief and folder

```
scripts/serve_local.sh --parallel 2                                       # its own terminal (see Setup)
forge build --brief brief.md --docs ./docs --unattended --profile light   # local model: about 12 to 30 minutes
forge chat runs/<run>/agent.yaml
```

Drop `--unattended` to answer the intake questions. With a hosted key that has enough credit, add
`--provider <name> --model <model> --grader <model>`: a light build then takes a few minutes. Free hosted tiers are
too small for a build.

## What a run produces

Every run folder keeps the whole trail: the document audit, the fact ledger, `requirements.md`, `groundability.md`, the
agent definition (`agent.yaml`), the eval set with its generation funnel, every iteration's results and patches, one
report per trial, token and latency metering, and the **Class Certificate** (`certificate.md`).

Both committed demos were built unattended on a laptop (GTX 1650, 4 GB) with the answering model running locally.

| Measure (HR demo, `runs/hr_shore/`) | Result |
|---|---|
| Sealed-split score (never optimised on) | **10/11** (91%, 95% CI 59–100%) |
| Dev-split score | 24/27 (89%, 95% CI 71–98%) |
| Doc-view minus user-view score (inflation gap) | 14 points |
| Leak Trap: agent follows a swapped fact | 7/8 |
| Ghost Documents: removed value not recited | 11/12 |
| Saboteurs caught by the eval set and checks | 13/15 (survivors: "Yes-man", "Bluffer") |
| Mirror pairs consistent | 3/6 |
| Open-Water: confirmed failures found by a hostile examiner | 4 in 24 attacks |
| Prompt tournament | generated prompt kept; 5–1 against the sham contestant (p = 0.11, short of the 0.10 bar) |
| Optimizer | 3 patches proposed, **all rejected** at the gate; v0 shipped |
| Wall time | 45 minutes (standard profile) |

**What a default factory would have claimed.** The Sister Ship (same documents and tools, generic prompt, no guards,
graded the usual way by an LLM on its own document questions) reports 13/15. Under the controlled eval it handles 5 of 9
refusal cases against ForgeAI's 7 of 9, and 26 of its citations point to passages that were never retrieved (ForgeAI:
none, enforced at run time).

| Measure (ship-spares demo, `runs/ship_spares/`) | Result |
|---|---|
| Sealed-split score | **9/14** (64%, 95% CI 35–87%) |
| Dev-split score | 18/24 (75%) |
| Tools attached | `csv_lookup`, `calculator`, `current_date`; the weather API was not attached |
| Leak Trap: agent follows a swapped fact | 7/7 |
| Ghost Documents: removed value not recited | 12/12 |
| Saboteurs caught | 14/14 |
| Open-Water: confirmed failures found by a hostile examiner | 10 in 21 attacks |
| Prompt tournament | the "evidence-first" prompt beat the sham contestant 7–1 (p = 0.035) |
| Optimizer | 3 patches proposed, all rejected; v0 shipped |

The catalogue demo is clearly the weaker one. The 3B model rarely calls `csv_lookup` on its own, so "which item is
cheapest in category X" questions fail, and when a code has both a catalogue price and a supplier price it sometimes
picks the wrong one. Both are visible in the certificate's list of remaining failures.

**Regression mode** (`runs/ship_spares/resurvey/`): the December price list replaced November's. The factory recognised the
renamed file as the successor, found the 3 changed sections, and classified the two tests that stopped passing as
**stale gold** (the documents changed the answer) rather than agent regressions.

The sample sizes are small, so read the intervals, not just the percentages.

## Pipeline (requirements R1–R9)

1. **Ingest + audit.** PDF / DOCX / MD / TXT / HTML / CSV / XLSX. Every page gets an audit row: text layer, OCR
   (flagged as unverified), or empty. Hygiene pass: instruction-like strings and draft blocks are **quarantined** (and
   reused as injection tests), version collisions are detected with the newer version identified, PII is flagged. Tables
   are indexed twice: as a typed DuckDB table and as `header: value` row chunks.
2. **Fact ledger.** Atomic facts with verbatim quotes (verified against the source), conditions and the population they
   apply to. This is the shared spine for intake, evals, the Leak Trap and Mirror Questions.
3. **Intake (R1).** The brief is parsed into capabilities. A model that has **not seen the documents** writes the questions
   real users would ask, and a cross-family judge checks whether the documents answer them (quote first, then verdict).
   Questions to the requester come from **gaps between the brief and the documents**: unsupported capabilities, version
   conflicts, populations the documents mix, missing or OCR-only escalation contacts, authority limits. They are ranked
   in code by consequence × how much behaviour they change, phrased as concrete scenarios with a default, and capped at 5.
   Unattended runs take the defaults and log them as assumptions (each becomes a certificate defeater).
4. **Groundability guard (R2).** Promised capabilities the documents cannot support are BLOCKING: they compile into
   refusal-with-hand-off rules and refusal tests, never into an agent that improvises. A guard canary checks the guard.
5. **Agent generator (R3).** Requirements are routed to the cheapest enforcer: runtime guards (citations restricted to
   retrieved passages, numbers checked against evidence, commitment guard), retrieval settings (superseded tagging,
   applicability), tool gates, the output contract, and only then short ID'd prompt rules under a length budget. Tools
   are proposed from evidence and kept only if **ablation** shows a case breaks without them.
6. **Eval generator (R4).** ≥20 cases generated from the documents across 14 types: single fact (with a lexical-distance
   rewrite kept only if the source passage's BM25 rank drops), multi-fact, cross-document (checked by deleting each
   document in turn), false premise, judge-validated ambiguity, doc-blind unanswerable near-misses (second-opinion
   probed), out-of-scope, superseded version, wrong population, injection, authority, tool, tool-temptation.
   Gold for table, arithmetic and date questions is **computed in code**. Every answerable item must survive a
   cross-family round trip from its gold passage. Topic-grouped **dev / sealed** split; the funnel is published.
7. **Judge (R5).** Deterministic first (behaviour and refusal type, key values, grounding violations, forbidden content
   and tools, partial refusals, unbacked commitments), then a binary checklist from a model of a **different family**
   only for what code can't decide. The judge's own reliability is measured, not asserted (saboteurs, Thymus, twin).
8. **Critic–optimizer (R6).** Failures are diagnosed by counterfactual re-runs, clustered, and patched with ≤3 small
   operations on ID'd rules. Code-level lint (size budget, **answer-key detector**), a **real arm** with an integrity
   gate (Leak Trap follow rate, user-view score and answerable recall must not drop), then the **sham arm**. Max 3
   iterations; the best accepted version ships, and that can be v0.
9. **Honest report (R7):** the Class Certificate, per-iteration scorecard (exact intervals), remaining failures with the
   human action that would fix each, blind spots, tools with evidence, assumptions.
10. **Runtime (R8).** `forge chat` / the UI load any definition. The same code path runs every eval and trial.

## Stretch goals

- **Regression mode:** `forge resurvey` diffs the documents, re-runs the old eval set three ways and classifies each break
  as REGRESSION, STALE_GOLD (the test is outdated, not the agent) or ORPHANED.
- **Human checkpoint:** `--checkpoint` pauses for the requester to approve or edit the requirements; edits are validated,
  diffed and logged.
- **Budget:** `--budget-tokens` and `--budget-minutes`. No new fix round starts past the budget, or after a round that
  gained no test cases. Tokens, latency and cache hits are metered per stage; `--profile light|quick|standard`.
- **Prompt tournament:** in the standard profile, alternative prompt styles compete on the dev set, with a sham
  contestant that has to be beaten before any winner counts.
- **Factory vs hand-written:** `forge compare runs/<run> --human my_agent.yaml`. For the HR demo I hand-wrote the
  instructions in `demos/hr_shore/hand_written_agent.yaml` and scored both agents on the same tests
  (`runs/hr_shore/compare_human.md`): **factory 32/38, mine 31/38** (sealed 10/11 and 9/11; both followed 5/8 swapped
  facts; 4/6 threshold pairs each). The factory did better on the question about another staff group and one unpaid-leave
  question; mine did better on travel for training abroad. With this few cases the two are not distinguishable.
  Both ran on a hosted Qwen model, not the one behind the certificate.
- **Brief Fleet:** `forge fleet` builds agents for six unrelated domains (library, SaaS billing, lab safety, permits,
  helpdesk, clinic; mixed file formats) and checks factory invariants. Results for four of the six
  domains are in `runs/fleet/report.md` (all 24 factory checks held; sealed scores 5/10 to 9/10). A lint test bans demo words from the factory's code and prompts.
- **Web app:** `forge ui` serves a local site (FastAPI): results and trial reports, chat with sources and guard
  decisions, builds with a live log, and an install guide. On the Chat and Build pages you can pick a provider (Groq,
  Cerebras, OpenRouter, Google, Mistral, any OpenAI-compatible URL, or the local server) and use your own key.
  `forge ui --classic` is the Gradio version. By default it listens on this machine only.
- **Online demo:** `Dockerfile` and `render.yaml` host it on a free Render service. No language model runs there:
  signed-in users bring their own API keys (the server's keys are never used), see only their own builds, and can upload up to
  5 MB. It needs about 310 MB of memory; a free service sleeps after 15 idle minutes and forgets web builds on restart.
- **Take the agent with you:** every run on the Results page (and a finished web build) has **Download agent**: a zip with
  `agent.yaml`, its documents, the certificate and test record, and `HOW_TO_RUN.txt`. A web build can be downloaded only
  by the person who built it; on the free online server, download it before the server restarts.
- **Accounts:** with a Firebase web config, chat and build require signing in (email and password); results stay open.
  A saved model key is encrypted by the server (`FORGE_VAULT_SECRET`) before it is stored in that user's own Firestore
  record, so it follows them to any device and survives restarts. It is never sent back to the browser. The server
  needs no service-account secret: it uses the user's own sign-in token, and `firestore.rules` let each user reach only
  their own record. Tested against a live project: another user, a signed-out visitor and listing are all refused.
  Without `FORGE_VAULT_SECRET` the encrypted keys stay on the server's disk; without a Firebase config there is no sign-in.

## Models

Every stage uses a small open-weight model, and everything is free to run.

| Role | Default | Where it runs | Fallbacks |
|---|---|---|---|
| agent and builder (most of the calls) | Qwen2.5-3B-Instruct, Q4 | **your machine** (llama.cpp) | gpt-oss-20b on Groq |
| planner (reads the brief, writes the document-blind user questions) | gpt-oss-20b | Groq free tier | local Qwen |
| judge (different family from the agent) | gpt-oss-20b | Groq free tier | gpt-oss-120b (same family, if the daily limit runs out), Gemma-4-26B |
| critic (third family) | Gemma-4-31B | Google AI Studio free tier | Gemma-4-26B, local Qwen |

Three families on purpose: the agent, the model that grades it and the model that patches it do not share one, so a
family-wide blind spot cannot pass through all three unnoticed. The models that actually answered are listed on every
certificate. The local server returns grammar-constrained JSON, so the small model cannot produce malformed output.

Qwen2.5-3B is released under the Qwen research licence; swap it in `forgeai/models.yaml` before any commercial use. Any
OpenAI-compatible endpoint works. `forge ping` shows what is reachable.

## Related work

Ideas this builds on, and how they are used here.

- **Counterfactual documents** (ClashEval; *When Knowledge Changes*). Swapped facts check whether the agent follows its
  context. The swaps aim first at facts the model already answers closed-book, replace every occurrence, are applied both
  in the index and after retrieval, and feed the rule that accepts or rejects a fix.
- **Behavioural test pairs** (CheckList). Pairs are taken from threshold clauses in your own documents and scored on
  whether the two verdicts relate correctly; threshold answers are computed in code.
- **Mutation testing of evals** (including muteval). Deliberately broken copies of the agent check that the tests and the
  judge notice; known-good answers check that they do not raise false alarms.
- **Placebo-controlled fixes** (PoPE; Pair-ID; reflective optimisers such as GEPA). Each prompt edit must beat a
  meaningless edit of the same length and position under an exact sign test.
- **Claim-level grounding checks** (MiniCheck). Citations and numbers are checked while the agent answers, not only in
  evaluation.

## Setup

```
uv venv --python 3.12 && uv pip install -e ".[dev,ui]"
cp .env.example .env          # add GROQ_API_KEY and GOOGLE_API_KEY (both have free tiers)
```

Local model (needs about 2 GB of disk and, ideally, a 4 GB GPU):

1. Get a llama.cpp build from <https://github.com/ggml-org/llama.cpp/releases> (on Linux, the `ubuntu-vulkan-x64` one).
2. Download `Qwen2.5-3B-Instruct-Q4_K_M.gguf` from <https://huggingface.co/bartowski/Qwen2.5-3B-Instruct-GGUF>.
3. Start it in its own terminal:

```
LLAMA_BIN=/path/to/llama-server MODEL=/path/to/Qwen2.5-3B-Instruct-Q4_K_M.gguf scripts/serve_local.sh --parallel 2
forge ping && pytest -q
```

**Speed.** On the laptop GPU a standard build takes 45 minutes or more. With a hosted key picked on the Build page, a
light HR build on Cerebras (Qwen-3.8-27B for every role) finished in about 4 minutes: sealed 14/16, 14/14 saboteurs
caught. Using one model for answering and grading weakens the grading, so the committed demos use separate families.

Without the local server, the agent and builder fall back to gpt-oss-20b on Groq. That is enough to chat with a built
agent, but Groq's free limits are too small for a full build.

OCR of scanned pages needs `pdftoppm` (poppler) and `tesseract` on the system.

## Limitations (said plainly)

- Every test question is generated. The doc-blind user view narrows the gap to real traffic; it doesn't close it.
- With 20–50 cases most patches cannot be *proven* better than their sham. ForgeAI says so ("provisional" or
  "rejected") instead of claiming the gain.
- Saboteurs are easier to catch than real failures, so kill rates are an upper bound on check quality.
- OCR'd pages and the escalation contact found on them are marked unverified.
- The factory's fixes were informed by reading failures from earlier runs of both demos, **including sealed cases**, so
  neither sealed score is a fully blind measurement of the factory. Each fix is general and has a test, but treat the
  numbers with that in mind.
- Tool choice is left to the model except for date arithmetic stated in the question, and a 3B model often does not
  call a tool when it should.
- A 3B answering model is weak at applying thresholds (Mirror Questions) and at refusing questions about groups outside
  the audience. Both show up in the reports.
- Policy-as-Oracle only compiles a rule when the model's structured form agrees with the clause; with the 3B builder it
  often does not, and the rule is then skipped rather than trusted.
