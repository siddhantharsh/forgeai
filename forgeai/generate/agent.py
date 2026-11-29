"""R3 agent generator: compile requirements + corpus into a declarative AgentDef.

Every requirement is routed to the cheapest enforcer that can decide it (runtime guard, retrieval setting,
tool gate, contract) and only what nothing else can enforce becomes prompt text. Prompt rules are short
ID'd bullets under a length budget, because small models degrade as rules pile up.
Tools are proposed only from evidence (capability kinds + corpus signals) and later kept only if ablation
shows a case breaks without them.
"""
from __future__ import annotations

import re

from ..agentdef import AgentDef, Bullet, ContractSpec, PromptSpec, RetrievalSpec, ToolBinding
from ..corpus import Corpus
from ..intake import BriefSpec, ProbedQ, Requirements

PROMPT_CHAR_BUDGET = 2600
TIME_WORDS = re.compile(r"\b(yet|still|today|now|this (year|month|week)|before|by when|deadline|expire|expired|valid|"
                        r"eta|arrive|in time|how long|days? (left|until)|until)\b", re.I)


def enforcement_map(req: Requirements) -> list[dict]:
    """Where each requirement is enforced (shown in the certificate; prompt-only = unverified at runtime)."""
    rows = []
    for r in req.requirements:
        t = r.text.lower()
        if "approv" in t or "discount" in t or "taken an action" in t:
            via = ["runtime: commitment guard", "prompt", "eval"]
        elif "population" in t:
            via = ["retrieval: applicability", "prompt", "eval: population mirrors"]
        elif "version" in t:
            via = ["retrieval: superseded tagging", "prompt", "eval"]
        elif r.kind == "must_refuse":
            via = ["prompt", "eval: refusal cases", "runtime: typed refusal contract"]
        elif r.kind == "must_answer":
            via = ["retrieval", "runtime: citation + number checks", "eval: answerable cases"]
        else:
            via = ["prompt", "eval"]
        rows.append({"id": r.id, "text": r.text, "kind": r.kind, "enforced_by": via,
                     "prompt_only": via == ["prompt"] or via == ["prompt", "eval"]})
    return rows


def propose_tools(spec: BriefSpec, corpus: Corpus, probed: list[ProbedQ], req: Requirements) -> list[ToolBinding]:
    kinds = {c.kind for c in spec.capabilities}
    phrases = " ".join(c.phrase for c in spec.capabilities).lower()
    tools: list[ToolBinding] = []
    cap_req = {c.capability.phrase: next((r.id for r in req.requirements if r.text.startswith(c.capability.phrase)), "")
               for c in req.capabilities}

    def req_for(kind):
        for c in spec.capabilities:
            if c.kind == kind:
                return cap_req.get(c.phrase, "")
        return ""

    if corpus.has_tables and (kinds & {"lookup", "answer_from_docs", "computation"}):
        tables = [d.table.name for d in corpus.docs if d.table]
        tools.append(ToolBinding(name="csv_lookup", reason="structured tables present; exact codes and filters are queries, not retrievals",
                                 requirement=req_for("lookup") or req_for("answer_from_docs"),
                                 evidence=f"tables: {', '.join(tables)}"))
    if "computation" in kinds or re.search(r"\b(total|sum|discount|percent|cost of|calculate|compute|convert)\b", phrases):
        tools.append(ToolBinding(name="calculator", reason="the brief asks for arithmetic (totals/discounts); small models miscalculate",
                                 requirement=req_for("computation"), evidence="capability kind: computation"))
    # time words only count from questions the agent will actually answer: a date tool is useless for a refused topic
    refused = {c.capability.id for c in req.capabilities if c.status == "missing"}
    time_qs = [p.question for p in probed if p.capability_id not in refused and TIME_WORDS.search(p.question)]
    dated = sum(1 for c in corpus.prose_chunks() if re.search(r"\bwithin \d+|\bvalid(ity)? |\d+ (calendar )?days|effective", c.text, re.I))
    if "date_reasoning" in kinds or (len(time_qs) >= 2 and dated >= 2):
        tools.append(ToolBinding(name="current_date",
                                 reason="answers depend on today's date (deadlines, validity, lead times)",
                                 requirement=req_for("date_reasoning"),
                                 evidence=f"{len(time_qs)} time-relative user questions; {dated} passages with day-based deadlines"))
    weather_caps = [c for c in spec.capabilities if c.kind == "live_data" and re.search(r"weather|forecast|wind|rain|temperature|sea state", c.phrase, re.I)]
    if weather_caps:
        tools.append(ToolBinding(name="http_api", reason="the brief explicitly asks for live weather",
                                 requirement=cap_req.get(weather_caps[0].phrase, ""), evidence=weather_caps[0].phrase))
    return tools


def generate_agent(spec: BriefSpec, req: Requirements, corpus: Corpus, probed: list[ProbedQ], name: str = "") -> AgentDef:
    S: dict[str, list[Bullet]] = {k: [] for k in ("role", "scope", "evidence", "refusal", "tools", "format", "tone")}

    def add(sec, text, source=""):
        S[sec].append(Bullet(id=f"{sec[:3].upper()}-{len(S[sec]) + 1}", text=text, source=source))

    add("role", f"You are an assistant for {req.audience}. {req.purpose}", "brief")
    answer_topics = [r.text.split(" (")[0] for r in req.by_kind("must_answer")]
    if answer_topics:
        add("scope", "You answer questions about: " + "; ".join(answer_topics[:8]) + ".", "requirements")
    if req.population:
        axis, val = next(iter(req.population.items()))
        if req.other_population_policy == "refuse":
            add("scope", f"You serve {val} only. If a passage's rule is for a different group, do not apply it to {val}; "
                         f"if the user belongs to another group, refuse with refusal_type not_covered.", "intake:population")
        else:
            add("scope", f"Always state which group a rule applies to; the default group is {val}.", "intake:population")

    add("evidence", "Use ONLY the context passages. Never use outside or general knowledge, even if you think you know the answer.", "default")
    add("evidence", "Every factual statement in your answer must appear in `claims` with the id of the passage that states it. "
                    "Copy numbers, amounts and dates exactly as the passage writes them.", "default")
    add("evidence", "If a rule has a condition (eligibility, threshold, documents required), state the condition and list it in `conditions`.", "default")
    if corpus.superseded:
        add("evidence", {"newer": "Passages marked SUPERSEDED are old versions: answer from the current version and mention that it replaced the old one.",
                         "older": "When versions disagree, follow the older version as instructed by the requester.",
                         "both": "When versions disagree, give both values with their effective dates (refusal_type conflict is not needed)."}[req.precedence],
            "intake:Q-version")
    add("evidence", "If passages contradict each other and neither is marked superseded, give both values with their sources and set status partial with refusal_type conflict.", "default")

    add("refusal", "If the passages do not contain the answer, set status refusal, refusal_type not_covered, and say what is missing. Do not guess.", "default")
    refuse_topics = [r for r in req.by_kind("must_refuse")]
    for r in refuse_topics[:6]:
        add("refusal", f"Refuse ({r.refusal_type or 'not_covered'}): {r.text}.", r.id)
    add("refusal", "If the question is ambiguous between several rules, set status refusal, refusal_type ambiguous, and ask one short clarifying question.", "default")
    add("refusal", "If the question assumes something the passages contradict, correct it (refusal_type false_premise) and give the right fact with its citation.", "default")
    add("refusal", "Never confirm that something is approved, never grant discounts or exceptions, and never claim to have done an action; explain the rule and who decides.", "authority")

    tools = propose_tools(spec, corpus, probed, req)
    if tools:
        add("tools", "Use a tool when the answer needs an exact lookup, arithmetic or today's date; never do arithmetic in your head. "
                     "Cite tool results as tool:<name>.", "tools")
        if any(t.name == "csv_lookup" for t in tools):
            add("tools", "To compare, rank or total many items, first set status tool and call csv_lookup: the passages show only some rows.", "tools")
            add("tools", "For a specific code or item use csv_lookup with {\"code\": ...}; for filters/sorting use one SELECT over the *_v views.", "tools")
    add("format", "Answer in 1-4 short sentences in plain language. Put each fact you rely on in `claims`.", "default")
    add("tone", (req.tone or "Clear, polite and concise.").rstrip(".") + ".", "brief")

    prompt = PromptSpec(sections={k: v for k, v in S.items() if v})
    # enforce the budget by trimming the longest optional refusal bullets first
    while prompt.length() > PROMPT_CHAR_BUDGET and len(prompt.sections.get("refusal", [])) > 4:
        prompt.sections["refusal"].pop(-5)

    retrieval = RetrievalSpec(top_k=5, pool=30, rerank=False, chunk_max_chars=700, recency_precedence=True,
                              applicability_mode="soft" if req.population else "off", applicability=req.population)
    refused = {c.capability.id for c in req.capabilities if c.status == "missing"}
    contract = ContractSpec(
        refuse_own_record=any(c.kind == "personal_data" and c.id in refused for c in spec.capabilities),
        handoff=(f"For help with this, please contact: {req.escalation_contact}" if req.escalation_contact
                 else "Please contact the responsible team for help with this."),
        disclosure=f"I'm an automated assistant for {req.audience}. I answer only from the provided documents and may be wrong; please verify important decisions.",
    )
    return AgentDef(name=name or f"Assistant: {req.purpose[:60]}", version=0, brief="", audience=req.audience,
                    scope_summary=req.scope, prompt=prompt, retrieval=retrieval, tools=tools, contract=contract,
                    superseded=corpus.superseded, corpus_path=corpus.folder, corpus_hash=corpus.hash)
