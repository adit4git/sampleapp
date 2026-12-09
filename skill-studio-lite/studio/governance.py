"""Who must approve, semantic diff between versions, and the release bundle."""
import io
import json
import zipfile

from . import db

ROLE_NAMES = {"business_owner": "Business owner", "compliance": "Compliance", "engineering": "Engineering"}


def required_roles(spec):
    roles = ["business_owner", "compliance"]
    if spec["effect_posture"] in ("proposes_effect", "effect") or any(c["status"] != "ACTIVE" for c in spec["capabilities"]):
        roles.append("engineering")
    return roles


def approval_state(con, skill_id, version, spec):
    got = {}
    for a in db.approvals(con, skill_id, version):
        got[a["role"]] = a
    need = required_roles(spec)
    rejected = [r for r, a in got.items() if a["decision"] == "reject"]
    done = [r for r in need if got.get(r, {}).get("decision") == "approve"]
    return dict(required=need, approved=done, rejected=rejected, complete=set(done) == set(need) and not rejected, raw=got)


def can_approve(user_role, author, actor, spec):
    if actor == author:
        return False, "The author can't approve their own skill."
    if user_role not in required_roles(spec):
        return False, f"{ROLE_NAMES.get(user_role, user_role)} approval isn't required for this skill."
    return True, ""


# ---------------------------------------------------------------- semantic diff (plain words)
def semantic_diff(old, new):
    if not old:
        return ["First version."]
    out = []

    def ids(spec, key, f=lambda x: x):
        return {f(x) for x in spec.get(key, [])}
    for key, label, f in [("capabilities", "capability", lambda c: c["id"]), ("tools_allowed", "tool", lambda t: t),
                          ("intents", "intent", lambda t: t), ("outputs", "output section", lambda t: t),
                          ("prohibitions", "'Never' rule", lambda t: t),
                          ("exceptions", "exception", lambda e: f"{e['condition']} → {e['behavior']}")]:
        a, b = ids(old, key, f), ids(new, key, f)
        for x in sorted(b - a):
            out.append(f"Adds {label}: {x}")
        for x in sorted(a - b):
            out.append(f"Removes {label}: {x}")
    for key, label in [("effect_posture", "Effect posture"), ("autonomy_ceiling", "Autonomy ceiling"), ("kind", "Kind"),
                       ("description", "Description"), ("owner", "Owner")]:
        if old.get(key) != new.get(key):
            out.append(f"{label} changes from “{old.get(key)}” to “{new.get(key)}”")
    ot = {t["query"] for t in old.get("tests", [])}
    nt = {t["query"] for t in new.get("tests", [])}
    if ot != nt:
        out.append(f"Tests: {len(nt - ot)} added, {len(ot - nt)} removed")
    return out or ["No change in meaning (wording only)."]


# ---------------------------------------------------------------- export
def skill_md(spec, sections):
    def block(title, key):
        txt = (sections.get(key) or "").strip()
        return f"\n## {title}\n{txt}\n" if txt else ""
    meta = {
        "owner": spec["owner"], "version": str(spec["version"]), "effect-posture": spec["effect_posture"],
        "autonomy-ceiling": spec["autonomy_ceiling"], "domains": " ".join(sorted({m["domain"] for m in spec["matches"]})),
        "actions": " ".join(sorted({m["action"] for m in spec["matches"]})),
        "capabilities": " ".join(c["id"] for c in spec["capabilities"]), "intents": " ".join(spec["intents"]),
        "registry-version": spec["registry_version"], "source-hash": spec["source_hash"],
    }
    fm = ["---", f"name: {spec['skill_id']}", f"description: {json.dumps(spec['description'])}", "metadata:"]
    fm += [f"  {k}: {json.dumps(v)}" for k, v in meta.items()]
    fm += [f"allowed-tools: {' '.join(spec['tools_allowed'])}", "---", ""]
    body = f"# {spec['name']}\n" + block("Purpose", "purpose") + block("When to use", "when_to_use") + \
        block("Information needed", "information_needed") + block("How to do it", "procedure") + \
        block("Exceptions", "exceptions") + block("What to give the advisor", "output") + block("Never", "never") + \
        block("Examples", "examples") + "\nThe typed contract is in `spec.json`; values come from the policy release, never from this text.\n"
    return "\n".join(fm) + body


def bundle(con, version_row, approvals):
    spec, sections = version_row["spec"], version_row["sections"]
    manifest = dict(skill_id=spec["skill_id"], version=spec["version"], status=version_row["status"],
                    source_hash=version_row["source_hash"], spec_hash=version_row["spec_hash"],
                    registry_version=spec["registry_version"], generator="skill-studio-lite 1.0 (deterministic)",
                    approvals=[dict(role=a["role"], actor=a["actor"], decision=a["decision"], at=a["at"]) for a in approvals])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        root = f"{spec['skill_id']}/"
        z.writestr(root + "SKILL.md", skill_md(spec, sections))
        z.writestr(root + "spec.json", json.dumps(spec, indent=2))
        z.writestr(root + "tests.json", json.dumps(spec["tests"], indent=2))
        z.writestr(root + "release.json", json.dumps(manifest, indent=2))
    return buf.getvalue()
