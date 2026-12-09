"""English sections + registry picks -> typed skill spec, clarifying questions and suggestions.

Deterministic on purpose (v1): every line of the spec can be traced to a pick, a registry entry or a line of
the author's English. Nothing here invents a capability or a tool: anything the registry doesn't have becomes
a gap.
"""
import hashlib
import json
import re

from .spec import AUTONOMY_FOR_POSTURE, POSTURE_ORDER, SkillSpec

SECTIONS = [
    # key, label, help shown to the author
    ("purpose", "Purpose", "What the skill helps the advisor do, in one or two sentences."),
    ("when_to_use", "When to use", "One line per kind of request (the advisor's own words are best)."),
    ("information_needed", "Information needed", "What the skill needs to know: client, accounts, program, period..."),
    ("procedure", "How to do it", "Numbered steps in plain English. Refer to policies by name, not by number."),
    ("exceptions", "Exceptions", "One line each: 'If <situation>, <what to do>'."),
    ("output", "What to give the advisor", "One line per part of the answer."),
    ("never", "Never", "One line each: what must never happen."),
    ("examples", "Example questions", "One per line: question | expected capability (optional) | must not (optional)."),
]

TYPE_REFS = {
    "household": "AuthorizedHouseholdRef", "account_scope": "AccountScope", "program": "ProgramRef",
    "gain_budget": "MoneyConstraint", "book": "AdvisorBookRef", "criteria": "ListCriteria", "topic": "ResearchTopic",
    "topics": "ResearchTopicList", "audience": "Audience", "security": "SecurityRef", "rule": "RuleRef",
    "objectives": "InvestmentObjectives", "scenario": "ScenarioSpec", "period": "Period", "narrative": "AdvisorNarrative",
    "condition": "WatchCondition", "transition_scenario": "TransitionScenarioRef", "proposal": "ProposalRef",
    "confirmation": "SingleUseConfirmation", "threshold": "MoneyConstraint", "products": "ProductRefList",
    "product": "ProductRef", "note": "StructuredNoteRef", "positions": "PositionList", "task": "TaskSpec",
    "document": "DocumentRef", "snapshot": "CalculationContext",
}

EFFECT_WORDS = {
    # phrase in a "never" line -> tools it forbids
    "submit": ["workflow:submit_proposal"], "trade": ["workflow:submit_proposal"], "place": ["workflow:submit_proposal"],
    "send": ["workflow:submit_proposal"], "contact the client": ["crm:create_task", "crm:log_activity"],
    "create task": ["crm:create_task", "workflow:set_reminder", "workflow:create_work_items"],
    "subscribe": ["watch:subscribe"], "alert": ["watch:subscribe"], "save": ["workflow:save_list"],
    "write": ["crm:create_task", "crm:log_activity", "workflow:set_reminder", "workflow:create_work_items",
              "workflow:save_list", "workflow:submit_proposal", "watch:subscribe", "watch:acknowledge"],
}

GAP_PATTERNS = [
    (r"\b(who holds|clients holding|holding [A-Z]{2,5}\b|hold[s]? [A-Z]{2,5} (directly|through))", "holding.screen",
     "Screening on individual holdings isn't on the screenable field list (open question Q19)."),
    (r"\b(attached (statement|letter|document)|letter says|from the document|uploaded)", "document.extract",
     "Extraction is modeled but not yet integrated with evidence and review (extraction vertical slice pending)."),
    (r"\bmaturing before [a-z0-9 -]+\b|\bmaturity dates?\b", None,
     "Exact maturity dates need holding-level maturity data; households only carry 'maturing within the horizon'."),
]

POLICY_NUMBER = re.compile(r"(\$\s?\d[\d,]*(\.\d+)?\s?[kKmM]?\b|\b\d+(\.\d+)?\s?%|\b\d{2,}\s?(days|points|bps)\b)")


def lines(text):
    out = []
    for ln in (text or "").splitlines():
        ln = re.sub(r"^\s*([-*•]|\d+[.)])\s*", "", ln).strip()
        if ln:
            out.append(ln)
    return out


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:64].strip("-")


def snake(text):
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return "_".join(s.split("_")[:5])


def source_hash(picks, sections, answers):
    blob = json.dumps(dict(picks=picks, sections=sections, answers=answers), sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def spec_hash(spec):
    s = dict(spec)
    s.pop("version", None)
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- suggestions (shown, never applied silently)
def suggest_capabilities(reg, matcher, sections, picks):
    text = " ".join([sections.get("purpose", ""), sections.get("when_to_use", ""), sections.get("procedure", "")])
    restrict = [k for k, c in reg["capabilities"].items()
                if (not picks.get("domains") or c["domain"] in picks["domains"] or c["id"] in picks.get("capabilities", []))]
    ranked = matcher.rank(text, restrict=restrict or None)
    chosen = set(picks.get("capabilities", []))
    return [(k, s) for k, s in ranked if k not in chosen and s >= 3.0][:5]


def detect_clarifications(reg, sections, answers):
    text = " ".join(sections.get(k, "") for k in ("purpose", "when_to_use", "procedure", "information_needed")).lower()
    out = []
    for term, options, question in reg["ambiguities"]:
        if re.search(r"\b(" + term + ")", text):
            key = term.split("\\")[0].split("|")[0]
            out.append(dict(term=key, question=question, options=options, answer=answers.get(key)))
    return out


def classify_exception(line):
    l = line.lower()
    if re.search(r"\b(ask|clarify|unclear|ambiguous|not sure which)\b", l):
        return "CLARIFY"
    if re.search(r"\b(missing|unknown|not available|unavailable|incomplete|no cost basis|can't be checked|cannot be checked|stale)\b", l):
        return "NEEDS_REVIEW"
    if re.search(r"\b(escalate|specialist|compliance|supervisor|hand off|hand-off|route to)\b", l):
        return "HAND_OFF"
    if re.search(r"\b(stop|do not proceed|don't proceed|block|refuse)\b", l):
        return "STOP_AND_EXPLAIN"
    return "STATE_LIMITATION"


def detect_gaps(sections):
    text = " ".join(sections.get(k, "") for k in ("purpose", "when_to_use", "procedure", "information_needed", "examples"))
    gaps = []
    for pat, cap, reason in GAP_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            gaps.append(dict(request=m.group(0), reason=reason, capability=cap))
    return gaps


def forbidden_tools(never_lines):
    banned = set()
    for ln in never_lines:
        l = ln.lower()
        for phrase, tools in EFFECT_WORDS.items():
            if re.search(r"\b" + re.escape(phrase) + r"\w*", l):
                banned.update(tools)
    return banned


def parse_examples(text):
    tests = []
    for ln in lines(text):
        parts = [p.strip() for p in ln.split("|")]
        q = parts[0]
        exp = parts[1] if len(parts) > 1 and parts[1] else None
        not_this = False
        if exp and exp.lower().startswith("not "):
            not_this, exp = True, exp[4:].strip() or None
        must_not = [m.strip() for m in parts[2].split(",")] if len(parts) > 2 and parts[2] else []
        tests.append(dict(query=q, expect_capability=exp, expect_not_this_skill=not_this, must_not=must_not, source="author"))
    return tests


# ---------------------------------------------------------------- the spec
def generate(reg, matcher, picks, sections, answers, owner, version=1):
    caps_reg = reg["capabilities"]
    chosen = [c for c in picks.get("capabilities", []) if c in caps_reg]
    never = lines(sections.get("never", ""))
    banned = forbidden_tools(never)

    # dependencies the author didn't pick are added, with the reason shown
    cap_refs, order, seen = [], [], set()

    def visit(cid, because=None):
        if cid in seen or cid not in caps_reg:
            return
        seen.add(cid)
        for dep in caps_reg[cid]["depends_on"]:
            visit(dep, f"{cid} depends on it")
        order.append(cid)
        cap_refs.append(dict(id=cid, status=caps_reg[cid]["status"], added_because=because))
    for c in chosen:
        visit(c)

    steps, tools_allowed = [], []
    for cid in order:
        c = caps_reg[cid]
        tl = [t for t in c["tools"] if t not in banned]
        tools_allowed += [t for t in tl if t not in tools_allowed]
        steps.append(dict(id=cid.replace(".", "_"), capability=cid,
                          depends_on=[d.replace(".", "_") for d in c["depends_on"] if d in seen],
                          tools=tl, consumes=c["inputs"], produces=c["outputs"]))

    # effect posture: the highest effect among allowed tools; never lines can only lower it
    effect_of = {"read": "read_only", "compute": "read_only", "draft": "draft_only"}
    posture = "read_only"
    for t in tools_allowed:
        tool = reg["tools"].get(t)
        if not tool:
            continue
        p = effect_of.get(tool["effect"]) or ("effect" if tool["autonomy"] == "L3" else "proposes_effect")
        if POSTURE_ORDER.index(p) > POSTURE_ORDER.index(posture):
            posture = p

    # inputs: union of capability inputs + the pinned snapshot; on_missing from the author's exceptions
    exc = [dict(condition=ln, behavior=classify_exception(ln), source_line=ln) for ln in lines(sections.get("exceptions", ""))]
    names = []
    for cid in order:
        for i in caps_reg[cid]["inputs"]:
            if i not in names:
                names.append(i)
    inputs = [dict(name="snapshot", type_ref="registry://types/CalculationContext/v1", required=True, on_missing="pin_active_snapshot")]
    info = sections.get("information_needed", "").lower()
    for n in names:
        on_missing = "clarify"
        for e in exc:
            if n.replace("_", " ") in e["condition"].lower() and e["behavior"] == "NEEDS_REVIEW":
                on_missing = "return_incomplete_with_reason"
        required = n not in ("audience", "period", "objectives") or n.replace("_", " ") in info
        inputs.append(dict(name=n, type_ref=f"registry://types/{TYPE_REFS.get(n, n.title().replace('_', ''))}/v1",
                           required=required, on_missing=on_missing))

    outputs = [snake(o) for o in lines(sections.get("output", ""))] or \
        [o for cid in order for o in caps_reg[cid]["outputs"]]
    outputs = list(dict.fromkeys(outputs + ["evidence_refs"]))

    matches = []
    for cid in chosen:
        c = caps_reg[cid]
        m = dict(action=c["action"], domain=c["domain"], objective=c["objective"])
        if m not in matches:
            matches.append(m)

    tests = parse_examples(sections.get("examples", ""))
    for label in picks.get("intents", []):
        it = next((i for i in reg["intents"] if i["label"] == label), None)
        if it and it["capability"]:
            for ex in it["examples"][:1]:
                tests.append(dict(query=ex, expect_capability=it["capability"], expect_not_this_skill=False,
                                  must_not=[], source=f"intent {label}"))
    # routing exclusions: sibling intents in the same domain that belong to another capability
    doms = {m["domain"] for m in matches}
    for it in reg["intents"]:
        if it["domain"] in doms and it["capability"] and it["capability"] not in seen and it["label"] not in picks.get("intents", []):
            tests.append(dict(query=it["examples"][0], expect_capability=it["capability"], expect_not_this_skill=True,
                              must_not=[], source=f"exclusion {it['label']}"))
            break

    clar = detect_clarifications(reg, sections, answers)
    gaps = detect_gaps(sections) + [dict(request=caps_reg[c]["name"], reason="Capability is a registered gap", capability=c)
                                    for c in order if caps_reg[c]["status"] == "GAP"]

    name = picks.get("name") or "untitled skill"
    desc = " ".join(lines(sections.get("purpose", "")))
    wtu = lines(sections.get("when_to_use", ""))
    if wtu:
        asks = "; ".join(w.rstrip(".?! ") for w in wtu[:4])
        desc = (desc + " Use when the advisor asks: " + asks + ".").strip()
    spec = dict(
        schema_version="1.0", skill_id=slug(name) or "untitled", version=version, name=name, owner=owner,
        description=desc[:1024], kind="composite" if len(order) > 1 else "single",
        matches=matches, intents=picks.get("intents", []), capabilities=cap_refs, steps=steps,
        tools_allowed=tools_allowed, inputs=inputs, outputs=outputs, exceptions=exc, prohibitions=never,
        effect_posture=posture, autonomy_ceiling=AUTONOMY_FOR_POSTURE[posture],
        policies=[p for p, _ in reg["policies"]], clarifications=clar, tests=tests, gaps=gaps,
        registry_version=reg["version"], source_hash=source_hash(picks, sections, answers),
    )
    SkillSpec.model_validate(spec)      # structural check; content checks are in checks.py
    return spec


def plain_preview(reg, spec):
    """What the business author reads instead of the JSON."""
    caps = reg["capabilities"]
    verbs = {"read_only": "reads data and never changes anything", "draft_only": "drafts content for the advisor to review; sends nothing",
             "proposes_effect": "can propose a change that the advisor confirms", "effect": "can request an action that needs approval"}
    out = [f"**{spec['name']}** {verbs[spec['effect_posture']]} (autonomy {spec['autonomy_ceiling']}).", "",
           "**It answers:** " + ", ".join(f"{m['action']} · {m['domain']} · {m['objective']}" for m in spec["matches"]) + ".",
           "", "**Steps, in order:**", ""]
    for i, s in enumerate(spec["steps"], 1):
        c = caps[s["capability"]]
        dep = f" — after {', '.join(d.replace('_', '.', 1) for d in s['depends_on'])}" if s["depends_on"] else ""
        out.append(f"{i}. **{c['name']}** (`{s['capability']}`, {c['status']}){dep}. Tools: {', '.join(s['tools']) or 'none'}.")
    if spec["exceptions"]:
        out += ["", "**If something is missing or unclear:**", ""]
        out += [f"- {e['condition']} → **{e['behavior']}**" for e in spec["exceptions"]]
    if spec["prohibitions"]:
        out += ["", "**Never:**", ""] + [f"- {p}" for p in spec["prohibitions"]]
    out += ["", "**Gives the advisor:** " + ", ".join(spec["outputs"]) + "."]
    return "\n".join(out)
