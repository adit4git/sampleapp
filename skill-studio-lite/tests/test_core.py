import copy
import pytest

from studio import db, samples, governance as GV
from studio.service import Studio
from studio.matcher import seed_accuracy


@pytest.fixture
def st(tmp_path):
    s = Studio(str(tmp_path / "t.db"))
    samples.load(s)
    return s


def inputs(s, sid):
    v = db.latest(s.con, sid)
    return copy.deepcopy(v["picks"]), copy.deepcopy(v["sections"]), dict(v["answers"]), v["spec"]["owner"]


def codes(chk, sev="BLOCK"):
    return {c["code"] for c in chk if c["severity"] == sev}


def test_registry_counts(st):
    r = st.reg
    assert len(r["actions"]) == 11 and len(r["domains"]) == 12 and len(r["packs"]) == 8
    assert len(r["seed_questions"]) == 153
    assert {"capability_gap", "unknown_intent"} <= {i["label"] for i in r["intents"]}
    for c in r["capabilities"].values():
        assert set(c["tools"]) <= set(r["tools"]), c["id"]
        assert set(c["depends_on"]) <= set(r["capabilities"]), c["id"]


@pytest.mark.parametrize("sid", ["brokerage-transition-assessment", "client-lists"])
def test_samples_have_no_blocking_checks(st, sid):
    spec, chk, tests = st.build(*inputs(st, sid))
    assert not codes(chk), chk
    assert all(t["passed"] for t in tests)


def test_dependencies_added_with_reason(st):
    spec, _, _ = st.build(*inputs(st, "brokerage-transition-assessment"))
    added = {c["id"]: c["added_because"] for c in spec["capabilities"] if c["added_because"]}
    assert {"portfolio.review", "eligibility.evaluate", "fee.compare"} <= set(added)
    assert spec["inputs"][0]["name"] == "snapshot"


def test_unanswered_ambiguity_blocks(st):
    p, s, a, o = inputs(st, "client-lists")
    spec, chk, _ = st.build(p, s, {}, o)
    assert "C10" in codes(chk) and spec["clarifications"]


def test_protected_attribute_blocks(st):
    p, s, a, o = inputs(st, "client-lists")
    s["procedure"] += "\nPrioritise clients by age and marital status."
    _, chk, _ = st.build(p, s, a, o)
    assert "C07" in codes(chk)


def test_gap_blocks_and_never_invents(st):
    p, s, a, o = inputs(st, "client-lists")
    s["when_to_use"] += "\nWho holds NORV directly or through funds?"
    spec, chk, _ = st.build(p, s, a, o)
    assert "C04" in codes(chk)
    assert all(c["id"] in st.reg["capabilities"] for c in spec["capabilities"])


def test_never_conflicts_with_required_write(st):
    p, s, a, o = inputs(st, "client-lists")
    p["capabilities"] = p["capabilities"] + ["proposal.submit"]
    s["never"] += "\nNever submit a proposal."
    _, chk, _ = st.build(p, s, a, o)
    assert "C06" in codes(chk)


def test_effect_needs_engineering(st):
    p, s, a, o = inputs(st, "client-lists")
    p["capabilities"] = p["capabilities"] + ["proposal.submit"]
    spec, _, _ = st.build(p, s, a, o)
    assert spec["effect_posture"] == "effect" and spec["autonomy_ceiling"] == "L3"
    assert "engineering" in GV.required_roles(spec)
    spec2, _, _ = st.build(*inputs(st, "client-lists"))
    assert "engineering" not in GV.required_roles(spec2)


def test_author_cannot_approve_and_full_flow(st):
    sid = "brokerage-transition-assessment"
    assert st.submit("dana", sid)[0]
    ok, msg = st.decide("dana", "business_owner", sid, 1, "approve")
    assert not ok and "author" in msg
    assert not st.decide("lee", "business_owner", sid, 1, "reject", "")[0]  # a reject needs a reason
    for actor, role in [("lee", "business_owner"), ("morgan", "compliance"), ("sam", "engineering")]:
        assert st.decide(actor, role, sid, 1, "approve")[0]
    assert db.latest(st.con, sid)["status"] == "APPROVED"
    assert st.export(sid, 1)[:2] == b"PK"


def test_new_version_resets_approvals(st):
    sid = "client-lists"
    st.submit("dana", sid)
    st.decide("lee", "business_owner", sid, 1, "approve")
    st.decide("morgan", "compliance", sid, 1, "approve")
    p, s, a, o = inputs(st, sid)
    s["never"] += "\nNever create a CRM task."
    _, ver, *_ = st.save("dana", p, s, a, o)
    assert ver == 2
    v2 = db.latest(st.con, sid)
    assert v2["status"] == "DRAFT"
    assert GV.approval_state(st.con, sid, 2, v2["spec"])["approved"] == []
    diff = GV.semantic_diff(db.versions(st.con, sid)[0]["spec"], v2["spec"])
    assert any("Never create a CRM task" in d for d in diff)


def test_unchanged_save_keeps_version(st):
    _, ver, *_ = st.save("dana", *inputs(st, "client-lists"))
    assert ver == 1


def test_routing_examples(st):
    m = st.matcher
    assert m.classify("Can Whitaker move to Advisory?")[0] == "eligibility.evaluate"
    assert m.classify("Should Whitaker move to Advisory?")[0] == "conversion.assess"
    assert m.classify("Who holds NORV directly or through funds?")[0] == "capability_gap:holding.screen"
    assert m.classify("asdf qwerty")[0] == "unknown_intent"


def test_seed_accuracy_reported(st):
    hit, n = seed_accuracy(st.reg)
    assert n == 105 and hit >= 40
