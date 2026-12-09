"""Deterministic checks on a generated spec. BLOCK stops submission; WARN is shown to reviewers."""
import re

from .generator import POLICY_NUMBER, lines
from .matcher import words

BLOCK, WARN, INFO = "BLOCK", "WARN", "INFO"


def run_tests(matcher, spec):
    """Route each example question with the matcher and compare with what the author expects."""
    mine = {c["id"] for c in spec["capabilities"]}
    primary = [c["id"] for c in spec["capabilities"] if not c.get("added_because")]
    m = matcher.with_skill(primary, spec.get("_when_to_use", []))
    results = []
    for t in spec["tests"]:
        got, top = m.classify(t["query"], exclude=set(words(t["query"])))
        if t["expect_not_this_skill"]:
            # the request must route elsewhere: not to this skill's entry capability (sub-steps don't count)
            ok = got not in primary and (not t["expect_capability"] or got == t["expect_capability"])
            want = f"not this skill (→ {t['expect_capability'] or 'another capability'})"
        elif t["expect_capability"]:
            ok = got == t["expect_capability"]
            want = t["expect_capability"]
        else:
            ok = got in mine
            want = "one of this skill's capabilities"
        bad_tools = [m for m in t["must_not"] if m in spec["tools_allowed"]]
        ok = ok and not bad_tools
        results.append(dict(query=t["query"], source=t["source"], expected=want, routed_to=got,
                            top3=top, must_not_violations=bad_tools, passed=ok))
    return results


def check(reg, matcher, spec, sections):
    out = []

    def add(sev, code, msg):
        out.append(dict(severity=sev, code=code, message=msg))

    caps, tools = reg["capabilities"], reg["tools"]
    if not spec["capabilities"]:
        add(BLOCK, "C01", "Pick at least one capability (or accept a suggestion).")
    for c in spec["capabilities"]:
        st = caps[c["id"]]["status"]
        if st == "GAP":
            add(BLOCK, "C02", f"{c['id']} is a registered gap: {caps[c['id']]['name']}. It needs engineering work before this skill can be released.")
        elif st == "DRAFT":
            add(WARN, "C03", f"{c['id']} is DRAFT (proposed, not certified). The skill can be approved but not activated until it is certified.")
    for g in spec["gaps"]:
        if not g.get("capability") or caps.get(g["capability"], {}).get("status") == "GAP" or g.get("capability") is None:
            add(BLOCK, "C04", f"Needs something the platform doesn't have: “{g['request']}”. {g['reason']} A backlog request is recorded; no tool is invented.")
    for t in spec["tools_allowed"]:
        if t not in tools:
            add(BLOCK, "C05", f"Tool {t} is not in the tool registry.")
    # prohibitions vs chosen capabilities
    for s in spec["steps"]:
        missing = [t for t in caps[s["capability"]]["tools"] if t not in s["tools"]]
        needed_write = [t for t in missing if tools.get(t, {}).get("effect") == "write"]
        if needed_write:
            add(BLOCK, "C06", f"{s['capability']} needs {', '.join(needed_write)}, but a 'Never' line forbids it. Remove the capability or the line.")
    # protected attributes anywhere but the Never section
    text = " ".join(sections.get(k, "") for k in ("purpose", "when_to_use", "information_needed", "procedure", "exceptions", "output", "examples")).lower()
    for p in reg["protected"]:
        if re.search(r"\b" + re.escape(p) + r"\b", text):
            add(BLOCK, "C07", f"Uses a personal attribute (“{p}”). Personal attributes can't be used until Compliance decides (Q17).")
    # numbers that belong in a policy release
    for k in ("procedure", "exceptions", "when_to_use"):
        for ln in lines(sections.get(k, "")):
            if POLICY_NUMBER.search(ln):
                add(WARN, "C08", f"“{ln}” contains a number. Thresholds and fees belong in the policy release; refer to the policy by name.")
    if not any(e["behavior"] == "NEEDS_REVIEW" for e in spec["exceptions"]):
        add(WARN, "C09", "No exception says what to do when data is missing. Add one ('If … is missing, say so and don't estimate').")
    unresolved = [c["term"] for c in spec["clarifications"] if not c["answer"]]
    if unresolved:
        add(BLOCK, "C10", f"Answer the open questions about: {', '.join(unresolved)}.")
    author_tests = [t for t in spec["tests"] if t["source"] == "author"]
    if len(author_tests) < 2:
        add(BLOCK, "C11", "Add at least two example questions.")
    if not spec["description"] or len(spec["description"]) < 40:
        add(BLOCK, "C12", "Purpose is too short to route on. Say what the skill does and when to use it.")
    if not lines(sections.get("when_to_use", "")):
        add(WARN, "C13", "No 'When to use' lines; routing will rely on the purpose only.")
    if spec["effect_posture"] in ("proposes_effect", "effect"):
        add(INFO, "C14", f"Effect posture {spec['effect_posture']} (autonomy {spec['autonomy_ceiling']}): Engineering approval is required, "
                         "and every effect goes through the policy decision point, the tool gateway and the verifier.")
    if not lines(sections.get("never", "")):
        add(WARN, "C15", "No 'Never' lines. Most skills should state at least what they must not do (submit, trade, contact the client).")
    intent_caps = {i["label"]: i["capability"] for i in reg["intents"]}
    mine = {c["id"] for c in spec["capabilities"]}
    for label in spec["intents"]:
        if intent_caps.get(label) and intent_caps[label] not in mine:
            add(WARN, "C16", f"Intent {label} routes to {intent_caps[label]}, which this skill doesn't include.")
    results = run_tests(matcher, dict(spec, _when_to_use=lines(sections.get("when_to_use", ""))))
    failed = [r for r in results if not r["passed"]]
    if failed:
        add(BLOCK, "C17", f"{len(failed)} of {len(results)} example questions don't route as expected (see Tests).")
    return out, results


def blocking(checks):
    return [c for c in checks if c["severity"] == BLOCK]
