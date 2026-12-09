"""SQLite store: the registry (seeded) and skills with versions, approvals and audit."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from . import registry_seed as R

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "studio.db"
REGISTRY_VERSION = "REG-2026.12-v1"

USERS = [
    # user, display name, role (no SSO in v1: the sidebar picks who you are acting as)
    ("dana", "Dana Ortiz (business author, Program management)", "author"),
    ("lee", "Lee Park (business owner, Advisor practice)", "business_owner"),
    ("morgan", "Morgan Shah (Compliance)", "compliance"),
    ("sam", "Sam Okoye (Engineering)", "engineering"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, meaning TEXT, synonyms TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS packs (id TEXT PRIMARY KEY, name TEXT, owner TEXT);
CREATE TABLE IF NOT EXISTS domains (id TEXT PRIMARY KEY, meaning TEXT, pack TEXT, keywords TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS tools (id TEXT PRIMARY KEY, server TEXT, effect TEXT, autonomy TEXT, description TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS capabilities (id TEXT PRIMARY KEY, name TEXT, action TEXT, domain TEXT, objective TEXT,
  effect_posture TEXT, autonomy TEXT, status TEXT, depends_on TEXT, tools TEXT, inputs TEXT, outputs TEXT,
  keywords TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS intents (label TEXT PRIMARY KEY, action TEXT, domain TEXT, objective TEXT, capability TEXT,
  examples TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS seed_questions (id TEXT PRIMARY KEY, pack TEXT, query TEXT, archetype TEXT, effect TEXT,
  capability TEXT, confidence TEXT, composite INTEGER, reliance INTEGER, doc_ingest INTEGER, new_function INTEGER);
CREATE TABLE IF NOT EXISTS skills (skill_id TEXT PRIMARY KEY, name TEXT, owner TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS skill_versions (skill_id TEXT, version INTEGER, status TEXT, picks TEXT, sections TEXT,
  answers TEXT, spec TEXT, checks TEXT, source_hash TEXT, spec_hash TEXT, created_by TEXT, created_at TEXT, note TEXT,
  PRIMARY KEY (skill_id, version));
CREATE TABLE IF NOT EXISTS approvals (skill_id TEXT, version INTEGER, role TEXT, actor TEXT, decision TEXT,
  comment TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS audit (at TEXT, actor TEXT, action TEXT, skill_id TEXT, version INTEGER, detail TEXT);
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


def connect(path=None):
    con = sqlite3.connect(str(path or DEFAULT_DB), check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    if not con.execute("select 1 from meta where key='registry_version'").fetchone():
        seed_registry(con)
    return con


def seed_registry(con):
    j = json.dumps
    con.executemany("insert into actions values (?,?,?,?)", [(a, m, j(s), src) for a, m, s, src in R.ACTIONS])
    con.executemany("insert into packs values (?,?,?)", R.PACKS)
    con.executemany("insert into domains values (?,?,?,?,?)", [(d, m, p, j(k), s) for d, m, p, k, s in R.DOMAINS])
    con.executemany("insert into tools values (?,?,?,?,?,?)",
                    [(t, t.split(":")[0], e, a, d, s) for t, e, a, d, s in R.TOOLS])
    con.executemany("insert into capabilities values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], j(c[8]), j(c[9]), j(c[10]), j(c[11]), j(c[12]), c[13])
                     for c in R.CAPS])
    con.executemany("insert into intents values (?,?,?,?,?,?,?)",
                    [(i[0], i[1], i[2], i[3], i[4], j(i[5]), i[6]) for i in R.INTENTS])
    seeds = json.loads((ROOT / "data" / "seed_questions.json").read_text())
    con.executemany("insert into seed_questions values (?,?,?,?,?,?,?,?,?,?,?)",
                    [(s["id"], s["pack"], s["query"], s["archetype"], s["effect"], s["capability"], s["confidence"],
                      int(s["composite"]), int(s["reliance"]), int(s["doc_ingest"]), int(s["new_function"])) for s in seeds])
    con.execute("insert into meta values ('registry_version', ?)", [REGISTRY_VERSION])
    con.commit()


# ---------------------------------------------------------------- registry reads
def _rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def _decode(d, keys):
    for k in keys:
        if d.get(k) is not None:
            d[k] = json.loads(d[k])
    return d


def registry(con):
    caps = [_decode(c, ["depends_on", "tools", "inputs", "outputs", "keywords"]) for c in _rows(con, "select * from capabilities order by id")]
    return dict(
        version=con.execute("select value from meta where key='registry_version'").fetchone()[0],
        actions=[_decode(a, ["synonyms"]) for a in _rows(con, "select * from actions")],
        packs=_rows(con, "select * from packs"),
        domains=[_decode(d, ["keywords"]) for d in _rows(con, "select * from domains")],
        tools={t["id"]: t for t in _rows(con, "select * from tools order by id")},
        capabilities={c["id"]: c for c in caps},
        intents=[_decode(i, ["examples"]) for i in _rows(con, "select * from intents order by label")],
        seed_questions=_rows(con, "select * from seed_questions order by id"),
        ambiguities=R.AMBIGUITIES, protected=R.PROTECTED_ATTRIBUTES, policies=R.PLATFORM_POLICIES,
    )


# ---------------------------------------------------------------- skills
def audit(con, actor, action, skill_id=None, version=None, detail=""):
    con.execute("insert into audit values (?,?,?,?,?,?)", [now(), actor, action, skill_id, version, detail])
    con.commit()


def list_skills(con):
    return _rows(con, """select s.skill_id, s.name, s.owner, v.version, v.status, v.created_by, v.created_at
        from skills s join skill_versions v on v.skill_id = s.skill_id
        where v.version = (select max(version) from skill_versions where skill_id = s.skill_id) order by s.skill_id""")


def versions(con, skill_id):
    rows = _rows(con, "select * from skill_versions where skill_id = ? order by version", [skill_id])
    return [_decode(r, ["picks", "sections", "answers", "spec", "checks"]) for r in rows]


def latest(con, skill_id):
    v = versions(con, skill_id)
    return v[-1] if v else None


def save_version(con, actor, skill_id, name, owner, picks, sections, answers, spec, checks, source_hash, spec_hash, note=""):
    """Saving always creates a new DRAFT version if the source changed; approvals never carry over."""
    cur = latest(con, skill_id)
    if cur and cur["source_hash"] == source_hash and cur["spec_hash"] == spec_hash and cur["status"] == "DRAFT":
        con.execute("update skill_versions set answers=?, checks=? where skill_id=? and version=?",
                    [json.dumps(answers), json.dumps(checks), skill_id, cur["version"]])
        con.commit()
        return cur["version"]
    if not cur:
        con.execute("insert into skills values (?,?,?,?,?)", [skill_id, name, owner, actor, now()])
    ver = (cur["version"] + 1) if cur else 1
    if cur and cur["status"] in ("DRAFT", "SUBMITTED"):
        con.execute("update skill_versions set status='SUPERSEDED' where skill_id=? and version=?", [skill_id, cur["version"]])
    spec = dict(spec, version=ver)
    con.execute("insert into skill_versions values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [skill_id, ver, "DRAFT", json.dumps(picks), json.dumps(sections), json.dumps(answers), json.dumps(spec),
                 json.dumps(checks), source_hash, spec_hash, actor, now(), note])
    con.execute("update skills set name=?, owner=? where skill_id=?", [name, owner, skill_id])
    con.commit()
    audit(con, actor, "save_draft", skill_id, ver, note)
    return ver


def set_status(con, skill_id, version, status):
    con.execute("update skill_versions set status=? where skill_id=? and version=?", [status, skill_id, version])
    con.commit()


def approvals(con, skill_id, version):
    return _rows(con, "select * from approvals where skill_id=? and version=? order by at", [skill_id, version])


def record_approval(con, skill_id, version, role, actor, decision, comment):
    con.execute("insert into approvals values (?,?,?,?,?,?,?)", [skill_id, version, role, actor, decision, comment, now()])
    con.commit()
    audit(con, actor, f"{decision}:{role}", skill_id, version, comment)


def audit_log(con, skill_id=None):
    if skill_id:
        return _rows(con, "select * from audit where skill_id=? order by at desc", [skill_id])
    return _rows(con, "select * from audit order by at desc limit 200")
