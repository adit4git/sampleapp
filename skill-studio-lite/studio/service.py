"""The Studio's operations, shared by the UI and the tests."""
from . import checks as C
from . import db, generator as G, governance as GV
from .matcher import Matcher


class Studio:
    def __init__(self, path=None):
        self.con = db.connect(path)
        self.reg = db.registry(self.con)
        self.matcher = Matcher(self.reg)

    # ------------------------------------------------------------ authoring
    def build(self, picks, sections, answers, owner, version=1):
        spec = G.generate(self.reg, self.matcher, picks, sections, answers, owner, version)
        chk, tests = C.check(self.reg, self.matcher, spec, sections)
        return spec, chk, tests

    def suggestions(self, picks, sections):
        return G.suggest_capabilities(self.reg, self.matcher, sections, picks)

    def save(self, actor, picks, sections, answers, owner, note=""):
        spec, chk, tests = self.build(picks, sections, answers, owner)
        sid = spec["skill_id"]
        ver = db.save_version(self.con, actor, sid, spec["name"], owner, picks, sections, answers, spec, chk,
                              spec["source_hash"], G.spec_hash(spec), note)
        return sid, ver, spec, chk, tests

    # ------------------------------------------------------------ governance
    def submit(self, actor, skill_id):
        v = db.latest(self.con, skill_id)
        if v["status"] != "DRAFT":
            return False, f"Only a draft can be submitted (this version is {v['status']})."
        spec, chk, _ = self.build(v["picks"], v["sections"], v["answers"], v["spec"]["owner"], v["version"])
        if G.spec_hash(spec) != v["spec_hash"]:
            return False, "The registry changed since this draft was saved. Save again to regenerate the spec."
        blocks = C.blocking(chk)
        if blocks:
            return False, "Fix the blocking checks first: " + "; ".join(b["code"] for b in blocks)
        db.set_status(self.con, skill_id, v["version"], "SUBMITTED")
        db.audit(self.con, actor, "submit", skill_id, v["version"], "")
        return True, f"Submitted version {v['version']} for review by: " + \
            ", ".join(GV.ROLE_NAMES[r] for r in GV.required_roles(v["spec"]))

    def decide(self, actor, role, skill_id, version, decision, comment=""):
        v = next(x for x in db.versions(self.con, skill_id) if x["version"] == version)
        if v["status"] != "SUBMITTED":
            return False, f"Version {version} is {v['status']}, not waiting for review."
        ok, why = GV.can_approve(role, v["created_by"], actor, v["spec"])
        if not ok:
            db.audit(self.con, actor, "approval_denied", skill_id, version, why)
            return False, why
        if decision == "reject" and not comment.strip():
            return False, "Say why when rejecting."
        db.record_approval(self.con, skill_id, version, role, actor, decision, comment)
        st = GV.approval_state(self.con, skill_id, version, v["spec"])
        if st["rejected"]:
            db.set_status(self.con, skill_id, version, "REJECTED")
            return True, "Rejected; the author can revise and resubmit as a new version."
        if st["complete"]:
            db.set_status(self.con, skill_id, version, "APPROVED")
            db.audit(self.con, actor, "approved", skill_id, version, "all required approvals recorded")
            return True, "Approved by every required role. The release bundle can be exported."
        left = [GV.ROLE_NAMES[r] for r in st["required"] if r not in st["approved"]]
        return True, "Recorded. Still waiting for: " + ", ".join(left)

    def export(self, skill_id, version):
        v = next(x for x in db.versions(self.con, skill_id) if x["version"] == version)
        return GV.bundle(self.con, v, db.approvals(self.con, skill_id, version))
