"""Skill Studio Lite: business users write a skill in plain English; the Studio generates the typed spec.

Run:  streamlit run app.py
"""
import json

import pandas as pd
import streamlit as st

from studio import db, generator as G, governance as GV, samples
from studio.checks import BLOCK
from studio.matcher import seed_accuracy
from studio.service import Studio

st.set_page_config(page_title="Skill Studio Lite", page_icon="🧩", layout="wide")


@st.cache_resource
def get_studio():
    s = Studio()
    samples.load(s)
    return s


S = get_studio()
REG = S.reg
CAPS = REG["capabilities"]
DOMAINS = {d["id"]: d for d in REG["domains"]}
ACTIONS = {a["id"]: a for a in REG["actions"]}
INTENTS = {i["label"]: i for i in REG["intents"] if i["capability"]}
USERS = {u: (name, role) for u, name, role in db.USERS}
OWNERS = sorted({p["owner"] for p in REG["packs"]})
TERM_LABEL = {"concentrat": "concentration", "holding": "holding / holds"}
STATUS_BADGE = {"ACTIVE": "🟢 ACTIVE", "DRAFT": "🟡 DRAFT", "GAP": "🔴 GAP"}
SEV_BADGE = {"BLOCK": "🔴 Blocks submission", "WARN": "🟡 Warning", "INFO": "🔵 Note"}

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("🧩 Skill Studio Lite")
    st.caption("Version 1 · no sign-on: pick who you are acting as")
    actor = st.selectbox("Acting as", list(USERS), format_func=lambda u: USERS[u][0], key="actor")
    role = USERS[actor][1]
    page = st.radio("Go to", ["Create or edit a skill", "My skills", "Review queue", "Registry", "Audit log"], key="page")
    st.divider()
    st.caption(f"Registry {REG['version']} · {len(CAPS)} capabilities · {len(REG['tools'])} tools · "
               f"{len(INTENTS)} intents · {len(REG['seed_questions'])} seed questions")


# ---------------------------------------------------------------- helpers
def flash(ok, msg):
    st.session_state["flash"] = (ok, msg)
    st.rerun()


if "flash" in st.session_state:
    ok_, msg_ = st.session_state.pop("flash")
    (st.success if ok_ else st.error)(msg_)


def load_into_form(skill_id):
    v = db.latest(S.con, skill_id)
    p, s = v["picks"], v["sections"]
    st.session_state.update({
        "f_name": p.get("name", ""), "f_owner": v["spec"]["owner"], "f_domains": p.get("domains", []),
        "f_actions": p.get("actions", []), "f_intents": p.get("intents", []), "f_caps": p.get("capabilities", []),
        "editing": skill_id,
    })
    for key, _, _ in G.SECTIONS:
        st.session_state[f"s_{key}"] = s.get(key, "")
    for term, ans in (v["answers"] or {}).items():
        st.session_state[f"a_{term}"] = ans


def add_cap(k):
    st.session_state["f_caps"] = st.session_state.get("f_caps", []) + [k]


def edit_skill(sid):
    load_into_form(sid)
    st.session_state["page"] = "Create or edit a skill"


def clear_form():
    for k in list(st.session_state):
        if k.startswith(("f_", "s_", "a_")) or k == "editing":
            del st.session_state[k]


def current_inputs():
    picks = dict(name=st.session_state.get("f_name", "").strip(), domains=st.session_state.get("f_domains", []),
                 actions=st.session_state.get("f_actions", []), intents=st.session_state.get("f_intents", []),
                 capabilities=st.session_state.get("f_caps", []))
    sections = {k: st.session_state.get(f"s_{k}", "") for k, _, _ in G.SECTIONS}
    answers = {k[2:]: v for k, v in st.session_state.items() if k.startswith("a_") and v}
    return picks, sections, answers, st.session_state.get("f_owner", OWNERS[0])


def plan_dot(spec):
    lines = ['digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fontname="Arial", fontsize=11];']
    for s in spec["steps"]:
        stt = CAPS[s["capability"]]["status"]
        color = {"ACTIVE": "#dcebe3", "DRAFT": "#fdf2d0", "GAP": "#f6d5d1"}[stt]
        lines.append(f'"{s["capability"]}" [fillcolor="{color}", label="{s["capability"]}\\n{CAPS[s["capability"]]["name"]}\\n{stt}"];')
        for d in s["depends_on"]:
            lines.append(f'"{d.replace("_", ".", 1)}" -> "{s["capability"]}";')
        for t in s["tools"]:
            eff = REG["tools"][t]["effect"]
            tc = "#f6d5d1" if eff == "write" else "#e8f0fa"
            lines.append(f'"{t}" [shape=note, fillcolor="{tc}", label="{t}\\n({eff})"]; "{s["capability"]}" -> "{t}" [style=dashed];')
    lines.append("}")
    return "\n".join(lines)


def show_spec_tabs(spec, chk, tests, sections):
    blocks = [c for c in chk if c["severity"] == BLOCK]
    t1, t2, t3, t4, t5, t6 = st.tabs([f"Plain English", f"Checks ({len(blocks)} blocking)",
                                      f"Tests ({sum(t['passed'] for t in tests)}/{len(tests)} pass)", "Plan",
                                      "Typed spec (for engineers)", "SKILL.md"])
    with t1:
        st.markdown(G.plain_preview(REG, spec))
        if spec["gaps"]:
            st.error("**Needs something the platform doesn't have yet**\n\n" +
                     "\n".join(f"- “{g['request']}”: {g['reason']}" for g in spec["gaps"]))
        added = [c for c in spec["capabilities"] if c.get("added_because")]
        if added:
            st.info("Added automatically: " + "; ".join(f"{c['id']} ({c['added_because']})" for c in added))
    with t2:
        if not chk:
            st.success("All checks pass.")
        for c in sorted(chk, key=lambda c: ["BLOCK", "WARN", "INFO"].index(c["severity"])):
            (st.error if c["severity"] == "BLOCK" else st.warning if c["severity"] == "WARN" else st.info)(
                f"**{c['code']}** · {SEV_BADGE[c['severity']]} — {c['message']}")
    with t3:
        st.caption("Each example question is routed by the Studio's stand-in matcher (this skill's 'When to use' lines count "
                   "as routing examples; a question is never matched against itself). In production the platform's own "
                   "matcher runs these tests.")
        df = pd.DataFrame([dict(result="✅" if r["passed"] else "❌", question=r["query"], expected=r["expected"],
                                routed_to=r["routed_to"], runner_up=(r["top3"][1][0] if len(r["top3"]) > 1 else ""),
                                source=r["source"]) for r in tests])
        st.dataframe(df, hide_index=True, use_container_width=True)
    with t4:
        st.caption("Green: certified capability · yellow: draft · red: gap. Dashed lines: tools each step may call (blue read/compute, red write).")
        st.graphviz_chart(plan_dot(spec), use_container_width=True)
    with t5:
        st.json(spec, expanded=1)
    with t6:
        st.code(GV.skill_md(spec, sections), language="markdown")


# ---------------------------------------------------------------- page: create / edit
if page == "Create or edit a skill":
    st.header("Create or edit a skill")
    top = st.columns([3, 1, 1])
    existing = [s["skill_id"] for s in db.list_skills(S.con)]
    with top[0]:
        pick = st.selectbox("Start from", ["— new skill —"] + existing, key="start_from")
    with top[1]:
        st.button("Load", use_container_width=True, disabled=pick == "— new skill —", on_click=load_into_form, args=(pick,))
    with top[2]:
        st.button("Clear form", use_container_width=True, on_click=clear_form)
    if st.session_state.get("editing"):
        st.caption(f"Editing **{st.session_state['editing']}**: saving creates a new draft version; earlier approvals don't carry over.")

    st.subheader("1 · What kind of skill is it?")
    c1, c2 = st.columns(2)
    with c1:
        st.text_input("Skill name", key="f_name", placeholder="e.g. Brokerage transition assessment")
        st.multiselect("Domain (what it is about)", list(DOMAINS), key="f_domains",
                       format_func=lambda d: f"{d} — {DOMAINS[d]['meaning']}")
        st.multiselect("Action (what the advisor wants to do)", list(ACTIONS), key="f_actions",
                       format_func=lambda a: f"{a} — {ACTIONS[a]['meaning']}")
    with c2:
        st.selectbox("Owner", OWNERS, key="f_owner")
        doms, acts = st.session_state.get("f_domains", []), st.session_state.get("f_actions", [])
        intent_opts = [l for l, i in INTENTS.items() if (not doms or i["domain"] in doms) and (not acts or i["action"] in acts)]
        intent_opts = sorted(set(intent_opts) | set(st.session_state.get("f_intents", [])))
        st.multiselect("Advisor requests it should answer (intents)", intent_opts, key="f_intents",
                       format_func=lambda l: f"{l} — “{INTENTS[l]['examples'][0]}”")
        cap_opts = [k for k, c in CAPS.items() if (not doms or c["domain"] in doms) and (not acts or c["action"] in acts)]
        for l in st.session_state.get("f_intents", []):
            if INTENTS[l]["capability"] not in cap_opts:
                cap_opts.append(INTENTS[l]["capability"])
        cap_opts = sorted(set(cap_opts) | set(st.session_state.get("f_caps", [])))
        st.multiselect("Capabilities it uses", cap_opts, key="f_caps",
                       format_func=lambda k: f"{k} — {CAPS[k]['name']} · {STATUS_BADGE[CAPS[k]['status']]}")

    st.subheader("2 · Describe it in plain English")
    for key, label, help_ in G.SECTIONS:
        st.text_area(label, key=f"s_{key}", help=help_, height=110 if key in ("procedure", "examples") else 80,
                     placeholder=help_)

    picks, sections, answers, owner = current_inputs()
    sugg = S.suggestions(picks, sections) if any(sections.values()) else []
    if sugg:
        with st.expander(f"💡 {len(sugg)} capability suggestions from your text", expanded=not picks["capabilities"]):
            for k, score in sugg:
                cc = st.columns([5, 1])
                cc[0].markdown(f"**{k}** — {CAPS[k]['name']} · {STATUS_BADGE[CAPS[k]['status']]} · score {score}")
                cc[1].button("Add", key=f"add_{k}", on_click=add_cap, args=(k,))

    if not picks["name"]:
        st.info("Give the skill a name to generate its spec.")
        st.stop()

    spec, chk, tests = S.build(picks, sections, answers, owner)
    if spec["clarifications"]:
        st.subheader("3 · Questions about your wording")
        for c in spec["clarifications"]:
            st.radio(f"**{TERM_LABEL.get(c['term'], c['term'])}** — {c['question']}", c["options"], key=f"a_{c['term']}", index=None, horizontal=True)
        picks, sections, answers, owner = current_inputs()
        spec, chk, tests = S.build(picks, sections, answers, owner)

    st.subheader("4 · What the Studio generated")
    show_spec_tabs(spec, chk, tests, sections)

    blocks = [c for c in chk if c["severity"] == BLOCK]
    b1, b2, b3 = st.columns([1, 1, 3])
    if b1.button("💾 Save draft", type="secondary", use_container_width=True):
        sid, ver, *_ = S.save(actor, picks, sections, answers, owner)
        st.session_state["editing"] = sid
        flash(True, f"Saved {sid} version {ver} (draft).")
    if b2.button("📨 Submit for review", type="primary", use_container_width=True, disabled=bool(blocks)):
        sid, ver, *_ = S.save(actor, picks, sections, answers, owner)
        flash(*S.submit(actor, sid))
    if blocks:
        b3.caption(f"Submission is disabled until {len(blocks)} blocking check(s) are fixed: " + ", ".join(c["code"] for c in blocks))

# ---------------------------------------------------------------- page: my skills
elif page == "My skills":
    st.header("Skills")
    rows = db.list_skills(S.con)
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    if rows:
        sid = st.selectbox("Open", [r["skill_id"] for r in rows])
        vers = db.versions(S.con, sid)
        vnum = st.selectbox("Version", [v["version"] for v in vers][::-1],
                            format_func=lambda n: f"v{n} · {next(v['status'] for v in vers if v['version'] == n)}")
        v = next(x for x in vers if x["version"] == vnum)
        st.markdown(f"**Status:** {v['status']} · created by {v['created_by']} at {v['created_at']} · "
                    f"source {v['source_hash']} · spec {v['spec_hash']}")
        prev = next((x for x in vers if x["version"] == vnum - 1), None)
        st.markdown("**What changed from the previous version**")
        st.markdown("\n".join(f"- {d}" for d in GV.semantic_diff(prev["spec"] if prev else None, v["spec"])))
        apr = GV.approval_state(S.con, sid, vnum, v["spec"])
        st.markdown("**Approvals needed:** " + ", ".join(
            f"{GV.ROLE_NAMES[r]} {'✅' if r in apr['approved'] else '❌' if r in apr['rejected'] else '⏳'}" for r in apr["required"]))
        spec, chk, tests = S.build(v["picks"], v["sections"], v["answers"], v["spec"]["owner"], v["version"])
        show_spec_tabs(v["spec"], chk, tests, v["sections"])
        c1, c2, c3 = st.columns(3)
        c1.button("✏️ Edit (new draft version)", on_click=edit_skill, args=(sid,))
        if v["status"] == "DRAFT" and c2.button("📨 Submit for review", type="primary"):
            flash(*S.submit(actor, sid))
        if v["status"] == "APPROVED":
            c3.download_button("⬇️ Release bundle (SKILL.md, spec, tests, release.json)", S.export(sid, vnum),
                               file_name=f"{sid}-v{vnum}.zip", mime="application/zip")
        else:
            c3.caption("The release bundle is available once every required role has approved.")
        with st.expander("History"):
            st.dataframe(pd.DataFrame(db.audit_log(S.con, sid)), hide_index=True, use_container_width=True)

# ---------------------------------------------------------------- page: review queue
elif page == "Review queue":
    st.header("Review queue")
    st.caption(f"You are acting as **{USERS[actor][0]}**. Authors can't approve their own skills.")
    queue = [s for s in db.list_skills(S.con) if s["status"] == "SUBMITTED"]
    if not queue:
        st.info("Nothing is waiting for review.")
    for item in queue:
        v = db.latest(S.con, item["skill_id"])
        apr = GV.approval_state(S.con, item["skill_id"], v["version"], v["spec"])
        with st.expander(f"{item['skill_id']} v{v['version']} · by {v['created_by']} · waiting for "
                         f"{', '.join(GV.ROLE_NAMES[r] for r in apr['required'] if r not in apr['approved'])}", expanded=True):
            vers = db.versions(S.con, item["skill_id"])
            last_ok = next((x for x in reversed(vers) if x["status"] == "APPROVED" and x["version"] < v["version"]), None)
            st.markdown("**Changes since the last approved version:**" if last_ok else "**New skill.**")
            if last_ok:
                st.markdown("\n".join(f"- {d}" for d in GV.semantic_diff(last_ok["spec"], v["spec"])))
            spec, chk, tests = S.build(v["picks"], v["sections"], v["answers"], v["spec"]["owner"], v["version"])
            show_spec_tabs(v["spec"], chk, tests, v["sections"])
            comment = st.text_input("Comment", key=f"c_{item['skill_id']}")
            a, r_ = st.columns(2)
            if a.button(f"✅ Approve as {GV.ROLE_NAMES.get(role, role)}", key=f"ap_{item['skill_id']}"):
                flash(*S.decide(actor, role, item["skill_id"], v["version"], "approve", comment))
            if r_.button(f"↩️ Reject as {GV.ROLE_NAMES.get(role, role)}", key=f"rj_{item['skill_id']}"):
                flash(*S.decide(actor, role, item["skill_id"], v["version"], "reject", comment))

# ---------------------------------------------------------------- page: registry
elif page == "Registry":
    st.header("Registry: the shared vocabulary")
    st.caption("Harmonized from the v9.6 architecture deck, the intent-to-skill proposal, the corpus seed catalog and the "
               "Atlas simulation. The source of every row is shown. Engineering owns this registry; authors pick from it.")
    tabs = st.tabs(["Actions", "Domains", "Intents", "Capabilities", "MCP tools", "Seed questions", "Try the matcher"])
    with tabs[0]:
        st.dataframe(pd.DataFrame([dict(action=a["id"], meaning=a["meaning"], synonyms=", ".join(a["synonyms"]), source=a["source"])
                                   for a in REG["actions"]]), hide_index=True, use_container_width=True)
    with tabs[1]:
        packs = {p["id"]: p for p in REG["packs"]}
        st.dataframe(pd.DataFrame([dict(domain=d["id"], meaning=d["meaning"], owner_pack=packs[d["pack"]]["name"],
                                        pack_owner=packs[d["pack"]]["owner"], source=d["source"]) for d in REG["domains"]]),
                     hide_index=True, use_container_width=True)
    with tabs[2]:
        st.dataframe(pd.DataFrame([dict(intent=i["label"], action=i["action"], domain=i["domain"], objective=i["objective"],
                                        capability=i["capability"] or "(sentinel)", example=i["examples"][0], source=i["source"])
                                   for i in REG["intents"]]), hide_index=True, use_container_width=True)
    with tabs[3]:
        st.dataframe(pd.DataFrame([dict(capability=c["id"], name=c["name"], status=c["status"], action=c["action"],
                                        domain=c["domain"], objective=c["objective"], effect=c["effect_posture"],
                                        autonomy=c["autonomy"], depends_on=", ".join(c["depends_on"]),
                                        tools=", ".join(c["tools"]), source=c["source"]) for c in CAPS.values()]),
                     hide_index=True, use_container_width=True)
    with tabs[4]:
        st.dataframe(pd.DataFrame([dict(tool=t["id"], server=t["server"], effect=t["effect"], autonomy=t["autonomy"],
                                        description=t["description"], source=t["source"]) for t in REG["tools"].values()]),
                     hide_index=True, use_container_width=True)
    with tabs[5]:
        hit, n = seed_accuracy(REG)
        st.metric("Stand-in matcher on seed questions (high/medium confidence, leave-one-out)", f"{hit}/{n}",
                  help="Agreement with the seed catalog's first-pass capability labels. Many labels are unverified; "
                       "the platform's matcher replaces this stand-in in production.")
        st.dataframe(pd.DataFrame(REG["seed_questions"]), hide_index=True, use_container_width=True)
    with tabs[6]:
        q = st.text_input("Type an advisor request", "Can Whitaker move to Advisory?")
        got, top = S.matcher.classify(q)
        st.markdown(f"**Routes to:** `{got}`")
        st.dataframe(pd.DataFrame([dict(capability=k, score=s, name=CAPS[k]["name"], status=CAPS[k]["status"]) for k, s in top]),
                     hide_index=True, use_container_width=True)

# ---------------------------------------------------------------- page: audit
else:
    st.header("Audit log")
    st.dataframe(pd.DataFrame(db.audit_log(S.con)), hide_index=True, use_container_width=True)
