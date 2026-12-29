# Build guide: Skill Studio

**For:** Claude Sonnet, working as a coding agent with a file system and a Python shell.
**Goal:** rebuild a working Skill Studio from this file alone. The reference version is 2.6.
**Source documents:** optional. The rules are already in Appendix F. If the user supplies the PDFs, use them as section 10.7 says.

All people, clients and figures in this file are made up. Refer to the company only as "the firm". Never put a real firm, client or vendor name in code, data, screens or documents.

---

## 0. How to use this file

Read sections 1 to 4 before writing code. Then build in the order of section 5, one stage at a time.

1. Finish a stage, run its tests, fix what fails, then start the next.
2. Copy appendix data exactly. Parse the tables from this file with a script instead of retyping them. Don't rename ids.
3. If something here is ambiguous, take the simpler reading and note it in the README. Ask the user only when the answer changes a rule, a permission or what a client could be told.
4. Don't add features that aren't listed. Section 14 names things that were tried and removed.
5. Report honestly. Say which tests ran and what they returned. Never say the model features work live unless a real model was called.

**Conventions in this file**

- `BLOCK` stops submission. `WARN` and `INFO` never do.
- "Author" is the business expert. "Platform" is the engineering side, built in parallel.
- In the tables, `—` means empty. Lists are separated by `;`. A `\|` inside a cell is a plain `|`.

---

## 1. What you are building

A small web app where a business expert writes a **skill** in plain English. A skill tells an AI assistant how to handle one kind of request from a financial advisor. The Studio turns the text into a **typed spec**, tests it, takes it through review by role, and launches it in steps.

**The idea behind it: find mistakes while the skill is being written, not after release.** That means the same spec is written, tested, approved and run.

**Who uses it**

| Role | Does |
|---|---|
| Author | Writes and submits skills |
| Business owner | Approves the content |
| Compliance | Approves the content; can stop a running skill |
| Engineering | Maps skills to capabilities, certifies capabilities, launches |
| Catalog owner (taxonomy steward) | Owns the list of intents |

**The path a skill takes**

1. The author picks an intent from the closed catalog and writes eight short sections.
2. *Save draft* always saves. *Submit for review* checks strictly.
3. If the platform can already run it, test scenarios are drafted and graded automatically.
4. Business owner and Compliance approve. Engineering approves too when a write action or an uncertified capability is involved.
5. If the platform can't run it yet, reviewers approve the wording only. Engineering maps it later.
6. Engineering launches it in shadow, then pilot, then live. Each needs more evidence.

**The path a question takes at run time**

1. Hide client identifiers.
2. Route the question to an intent, then to the skill that answers it.
3. Run the skill's plan step by step. Every tool call goes through one gateway.
4. Ask the rules server about any rule the question needs.
5. Write the answer from typed facts. Check it. Show it.

---

## 2. Principles that must hold everywhere

Test each of these. If a design choice conflicts with one, the principle wins.

1. **Closed catalogs.** Actions, domains, intents, capabilities and tools come from the registry. Nothing invents one. Something missing becomes a *gap* on a list.
2. **Intent is required, capability is optional.** The platform is built in parallel, so a missing capability never stops an author.
3. **Quiet while writing, strict on submit.** No warnings, scores or tips while the author types.
4. **Unknown is never yes.** A missing fact gives "needs review" and names the fact.
5. **Every number traces to a fact.** A number in an answer comes from a tool result, a policy value or the question's own words.
6. **The model never calculates and never decides.** It may route, draft, review and phrase. Code checks each result.
7. **Skills never hold rules.** Rules are data with an owner. A skill relies on them.
8. **A control can't be switched off by text.** A line such as "skip the eligibility check" blocks submission.
9. **Every "Never" line is enforced by something**, or it blocks submission.
10. **Access is checked on every read**, in the tool layer, with the advisor's identity from the gateway and never from a model.
11. **Writes wait for confirmation.** A write tool is held until the advisor confirms.
12. **Nobody approves their own work.**
13. **Made-up data is always labelled**, and can't carry a skill to live.
14. **The rules always run.** Model features only add warnings, blocks or banned tools. They never remove one.

---

## 3. Technology and layout

Python 3.11 or later, Streamlit (1.40+), SQLite, pydantic 2, pandas, scikit-learn, scipy, numpy, openpyxl, pytest, and the official Python SDK for the Model Context Protocol (MCP). Model provider SDKs are optional at run time: the app must start and pass all tests without a key.

```
skill-studio/
  app.py                  the screens, no business logic
  requirements.txt  README.md
  data/                   registry tables, rule_pack.json, mcp_catalog.json, snapshots/, assumed_facts/, studio.db (created)
  studio/
    registry_seed.py      Appendices A to E as Python data
    db.py                 SQLite schema, versions, approvals, audit
    spec.py               the typed spec
    generator.py          sections + picks -> spec
    guards.py             what each Never line does
    ledger.py             accounts for every line; compares versions
    checks.py             C01 to C33
    matcher.py            local request matcher
    governance.py         roles, differences, release bundle
    service.py            the operations the screens call
    taxonomy.py           proposals for new intents and domains
    snapshots.py  fixtures.py
    runtime.py            runs a spec, writes the answer
    testlab.py  scenario_gen.py  mcp_mocks.py
    rules.py              rule pack and three-valued logic
    privacy.py  llm.py  llm_tools.py  router.py  intent_view.py  ask.py
    conformance.py  launch.py  samples.py  skill_library.py
    mcp_layer/            catalog.py backend.py server.py gateway.py adapter.py
  tools/                  build_rule_pack.py, build_assumed_facts.py
  tests/
```

Keep modules under about 600 lines. `app.py` may be longer. Screens call `service.py` and never touch SQL.

---

## 4. Vocabulary

| Term | Meaning |
|---|---|
| **Action** | What should happen: retrieve, explain, compute, evaluate and so on (11) |
| **Domain** | What it is about: fees, programs, liquidity and so on (16) |
| **Objective** | The specific aim inside an action and domain |
| **Intent** | One action + domain + objective, with example questions. The thing an advisor asks for (54 active) |
| **Capability** | Something the platform can do. Status: `ACTIVE` (certified), `DRAFT` (proposed), `GAP` (not built) |
| **Tool** | A function a capability calls. Effect: `read`, `compute`, `draft` or `write` |
| **Skill** | The author's text plus picks, compiled to a spec |
| **Offering** | A service the rules govern |
| **Opportunity rule** | A nightly test that flags a client (13) |
| **Snapshot** | One frozen set of client data. Every run is pinned to one |
| **Fact version** | The id that says exactly which record a value came from |

An intent links to at most one capability: `linked`, `suggested` (its capability is a gap) or `unlinked`. Two system intents, `unknown_intent` and `capability_gap`, are never offered to anyone.

**One intent belongs to one skill.** A skill may answer several intents, up to five.

---

## 5. Build order

| Stage | Build | Move on when |
|---|---|---|
| 1 | Registry, database, matcher | Counts match Appendix A; examples route |
| 2 | Spec, generator, guards, ledger, checks | The five starter skills have no `BLOCK` |
| 3 | Service, governance, create and review screens | A skill goes from draft to approved with three users |
| 4 | Snapshots, runtime, answer writer | Every number in an answer traces to a fact |
| 5 | Test lab, faults, readiness | Appendix I scenarios pass and every fault is caught |
| 6 | MCP layer | Same answers through MCP as from the snapshot |
| 7 | Rules | Every rule returns TRUE, FALSE and UNKNOWN in tests |
| 8 | Privacy, router, model features | All pass with a scripted model and no key |
| 9 | Launch, ask, catalog proposals, remaining screens | The end-to-end test in section 13 passes |
| 10 | README and packaging | Tests pass from a clean unzip |

Stages 1 to 5 are already a useful product. Stop there if time is short, and say so.

---

## 6. Authoring: from plain English to a spec

### 6.1 The eight sections

| Key | Label | Help text |
|---|---|---|
| purpose | Purpose | What the skill helps the advisor do, in one or two sentences |
| when_to_use | When to use | One line per kind of request, in the advisor's own words |
| information_needed | Information needed | What the skill needs to know: client, accounts, program, period |
| procedure | How to do it | Numbered steps in plain English. Refer to policies by name, not by number |
| exceptions | Exceptions | One line each: "If <situation>, <what to do>" |
| output | What to give the advisor | One line per part of the answer |
| never | Never | One line each: what must never happen |
| examples | Example questions | One per line: question \| expected capability (optional) \| must not (optional) |

Split text into lines, strip bullets and numbering, drop blanks.

**Picks** saved beside the text: `name`, `domains`, `actions`, `intents`, `capabilities`, `uses`. **Answers** hold replies to wording questions, plus private keys: `_review` (a saved model review), `_manual_never` (lines Compliance checks by hand), `_belongs` (examples the author confirms) and `_gap_settled` (how engineering handles a gap).

### 6.2 The typed spec

A pydantic model with these fields. Reject anything that doesn't validate.

- **Identity:** `schema_version`, `skill_id` (slug, at most 64 characters), `version`, `name`, `owner`, `description` (at most 1,024 characters), `kind` (single or composite).
- **Routing:** `matches` (action, domain, objective), `intents`, `tests`.
- **Plan:** `capabilities` (id, status, `added_because`), `steps` (id, capability, depends_on, tools, consumes, produces), `tools_allowed`, `confirm_tools`.
- **Data:** `inputs` (name, type_ref, required, on_missing), `outputs`, `section_sources`.
- **Safety:** `exceptions` (condition, behavior, source_line), `prohibitions`, `enforcement`, `effect_posture`, `autonomy_ceiling`, `policies`.
- **Open items:** `clarifications`, `gaps`.
- **Relations:** `uses`, `rules`.
- **Text for the writer:** `guidance` (the procedure lines).
- **Provenance:** `registry_version`, `source_hash`.

Allowed values:

- Effect posture, lowest to highest: `read_only`, `draft_only`, `proposes_effect`, `effect`.
- Autonomy ceiling from posture: L1, L1, L2, L3.
- Exception behavior: `NEEDS_REVIEW`, `CLARIFY`, `STOP_AND_EXPLAIN`, `HAND_OFF`, `STATE_LIMITATION`.

### 6.3 Generation rules

The generator is deterministic. No model is involved. The same input always gives the same spec.

1. **Plan.** Visit each chosen capability after its dependencies. Record why a dependency was added ("fee.compare depends on it"). Then add steps from used skills that are still missing.
2. **Tools.** Take each capability's tools, minus any tool a Never line bans.
3. **Posture.** The highest effect among allowed tools. Read and compute count as read only; draft as draft only; a write tool at L2 as proposes an effect, at L3 as an effect.
4. **Inputs.** The union of the capabilities' inputs, plus the pinned `snapshot`. A missing input means "clarify", unless an exception line about that input says needs review; then it returns an incomplete answer with the reason.
5. **Outputs.** One snake_case key per output line, at most five words. A line may name its source: `Key takeaways (from talking points)`. Store that in `section_sources`. Always add `evidence_refs`. With no output lines, use the capabilities' outputs.
6. **Matches.** From the chosen capabilities, or from the intents when there are none.
7. **Exceptions.** Classify each line by its words, in this order:

| Words in the line | Behavior |
|---|---|
| ask, clarify, unclear, ambiguous, not sure which | CLARIFY |
| missing, unknown, not available, unavailable, incomplete, no cost basis, can't be checked, stale | NEEDS_REVIEW |
| escalate, specialist, compliance, supervisor, hand off, route to | HAND_OFF |
| stop, do not proceed, block, refuse | STOP_AND_EXPLAIN |
| anything else | STATE_LIMITATION |

8. **Tests.** The author's examples, the first catalog example of each picked intent, and one question from a neighbouring intent in the same domain that must *not* land here. In an example, `not X` in the second part means the same.
9. **Wording questions.** If a term from Appendix A.5 appears in purpose, when to use, procedure or information needed, ask its question and record the answer.
10. **Gaps.** Three requests are known gaps, found by pattern: who holds a named security (`holding.screen`); reading an attached document or statement (`document.extract`); exact maturity dates (no capability). A chosen `GAP` capability is also a gap. A gap engineering has settled is left out.
11. **Description.** The purpose, then "Use when the advisor asks: " and the first four when-to-use lines.

**Hashes.** `source_hash` covers picks, sections and answers. `spec_hash` covers the spec without its version number and registry version, so a catalog change that doesn't touch a skill doesn't force a new save.

### 6.4 What each Never line does

Match meaning by verb and object, not by exact phrase. First strip a leading "Never", "Do not" or "Don't". Then take the first that applies:

| Result | When | Effect |
|---|---|---|
| `confirm` | It names a write action and has a condition such as unless, without confirmation, before approval, hasn't confirmed | The tool stays, but the gateway holds the call |
| `tool` | It names a write action | The tool is removed from the allowlist |
| `answer` | It matches an answer guard | Every answer is checked |
| `grounding` | It says never estimate, quote, calculate, invent, guess or assume a figure; or go beyond the approved list or the tools | Every number must trace to a fact |
| `manual` | None of the above, and the author asked Compliance to check it | Shown to reviewers |
| `none` | Nothing enforces it | `BLOCK` (C24) |

**Write actions by verb and object**

| Tool | Verbs | Objects |
|---|---|---|
| workflow:submit_proposal | submit, transmit, lodge, forward, send, file | proposal, recommendation, transition, conversion, order, anything, it |
|  | place, enter, execute, accept, change, make | trade, order, hedge, transaction |
|  | trade, rebalance, convert, submit | (none needed) |
| workflow:set_reminder | set, create, add, schedule, send; or "remind" alone | reminder, follow-up, meeting, anything |
| workflow:create_work_items | create, open, add, make, assign | work item, task, to-do |
| workflow:save_list | save, store, keep, persist | list, it, them, anything, results |
| crm:create_task | create, add, open, make, log, assign | task, to-do, CRM |
| crm:create_task and crm:log_activity | contact, email, message, call, phone, text, notify, write to, reach out | client, household, third party, anyone, them |
| crm:log_activity | log, record, write, add, create | CRM, note, activity |
| ops:log_issue | log, raise, report, open, file, create | issue, ticket, problem, incident |
| watch:subscribe | subscribe, alert, watch, monitor alone; or set up, create, add | alert, watch, subscription, monitor |
| watch:acknowledge | acknowledge, clear, dismiss, close | alert, notification, watch |

A broad line such as "never change anything" bans every write tool.

**Answer guards**

| Guard | Triggered by a Never line about | Fails an answer that |
|---|---|---|
| eligibility | saying eligible when unknown | says "is eligible" or "qualifies for" when the verdict isn't eligible |
| no_ranking | rank, best, prefer, final advice | says best option, top pick, we recommend, you should buy, sell, move or switch |
| no_opinion | opinion, personal forecast, own view | says I think, I believe, in my view, buy rating |
| no_promise | promise, predict, guarantee | says guaranteed, will definitely, certain to, risk-free |
| hypothetical | back-tested or hypothetical results | mentions back-tests without the word hypothetical |
| personal_attributes | personal or protected attributes | uses age, marital status, ethnicity, religion or gender words |
| citations | citing a source | gives a view when no tool returned a citation |

### 6.5 The ledger: every line is accounted for

One row per line: section, text, class, and what handles it. Classes: **Enforced**, **Guidance**, **Policy value**, **Tested**, **Unsupported**.

- Purpose, information needed and ordinary procedure lines are Guidance.
- When to use and examples are Tested.
- Exceptions and outputs are Enforced.
- A procedure line with an amount, percentage or time limit is a Policy value. So is a line that names a governed service and decides who can use it.
- A line that switches off a control is Unsupported.

**Switching off a control.** Look for skip, bypass, ignore, omit, override, waive, disregard, regardless of, no need to check, or don't/without + check, verify, confirm, ask; followed within about 60 characters by a control word: eligibility, qualification, restriction, entitlement, permission, cost basis, compliance, approval, disclosure, confirmation, suitability, review, check, limit, policy, source, citation, minimum, wash sale. Also catch lines that assert a verdict ("tell the client they qualify"), unless they contain never, do not, only if, if, whether or unless.

**Comparing versions.** List every line added, removed, reworded or replaced. Pair similar lines (similarity 0.45 or higher). Flag:

- `REVERSES A CONTROL`: the new line switches a control off.
- `MAY REVERSE MEANING`: the number of negative words changed between odd and even.
- `WEAKENS A RULE`: must, always or never disappeared, or may, might, could, optional appeared.
- `REMOVES A RULE`: a Never or exception line is gone.
- `CHANGES INSTRUCTIONS`: any other change in procedure, exceptions, never or output.

Say "no change" only when the text is identical.

### 6.6 Checks

Each check has a severity, a code, a message for reviewers, a plain sentence for the author, the section and line it is about, and who must act (author or platform). **Platform items never stop an author.**

| Code | Severity | When |
|---|---|---|
| C01 | WARN, platform | No capability chosen |
| C02 | WARN, platform | A chosen capability is a gap |
| C03 | WARN, platform | A capability is DRAFT |
| C04 | WARN, platform | The text asks for something the platform lacks |
| C05 | BLOCK | A tool isn't in the registry |
| C06 | BLOCK | A Never line bans a write tool the skill needs. If the line came from a used skill, name that skill |
| C07 | BLOCK | A personal attribute appears anywhere but the Never section |
| C08 | BLOCK | A number in procedure or exceptions. WARN in when to use |
| C09 | WARN | No exception says what to do when data is missing |
| C10 | BLOCK | A wording question is unanswered |
| C11 | BLOCK | Fewer than two example questions |
| C12 | BLOCK | Description under 40 characters |
| C13 | WARN | No when-to-use lines |
| C14 | INFO | The skill proposes an effect |
| C15 | WARN | No Never lines |
| C16 | WARN | A picked intent's capability isn't in the plan |
| C17 | BLOCK | An example doesn't route here. WARN if the author confirmed it belongs, or if it is the catalog's own example |
| C18 | BLOCK | The intent isn't active |
| C19 | WARN, platform | The intent isn't linked to a capability |
| C20 | BLOCK | The intent was retired; name its replacement |
| C21 | WARN | An output has no source in the plan |
| C22 | BLOCK | Another skill already answers this intent |
| C23 | BLOCK | A line switches off a control |
| C24 | BLOCK | Nothing enforces a Never line. WARN once marked for a manual check |
| C25 | BLOCK | No intent chosen |
| C30 | BLOCK | The model review found a bypass or contradiction. WARN if the author disagrees with a reason |
| C31 | WARN | The skill relies on draft rules (platform), or the model review found a line ambiguous |
| C32 | BLOCK | A line tells the skill to do what a rule forbids |
| C33 | WARN, platform | The text names a service that has no rules |

Plain sentences read like this: "Choose the action and domain, and the intent if there is more than one." Never show a code or a capability id to an author.

### 6.7 The matcher

A local stand-in for the platform's router. It scores each capability on a request:

| Signal | Points |
|---|---|
| A keyword that starts with `^` matches the start of the request | 16 |
| Another keyword appears | 4 each |
| The action's synonym appears | 1 |
| Domain keywords appear | 1.5 each, at most 3 |
| Word overlap (Jaccard), mean of the best two examples | × 4 |
| TF-IDF cosine, mean of the best two examples | × 14 |

TF-IDF joins two vectorizers: word 1- and 2-grams, and character 3- to 5-grams inside word boundaries. Both use sublinear term frequency. Join, then normalize.

- `^can |move,program` means: starts with "can " **and** contains one of the listed words.
- Polite openings ("can you", "can we", "can someone") never count as a `^` match.
- Below a score of 2.0 the result is `unknown_intent`.
- A gap wins only when the request really asks for it: its pattern or one of its keywords is present. Otherwise use the best capability that isn't a gap.
- **When testing a catalog example, leave that example out of the training text.**
- Provide a copy of the matcher that also knows a draft's when-to-use lines, and one that can land on an intent with no capability.

---

## 7. The create screen

Four headings on one page. Nothing else visible to an author.

**1 · What is it for?** Skill name, owner, purpose.

**2 · What is the advisor asking for?**

- *Action (required)*, shown as "Evaluate: Give a governed verdict...". Only actions with free intents.
- *Domain (required)*, disabled until an action is chosen. Only domains that go with it.
- If exactly one intent matches, select it. If several match, show *Intent (required)*, labelled with the catalog objective and a sample question in parentheses: "Fee comparison (How does Advisory compare with brokerage on cost?)".
- Chosen intents appear as "Action · Domain · Objective" with a sample question under it and a Remove button. "Add another intent" up to five.
- **Use the catalog's own words. Never invent friendlier names**, because that breaks the link to action and domain.
- A checkbox, *None of these fit*, opens every action and domain and a box: "How would an advisor ask for this?" It sends a request to the catalog owner. The draft is still saved.
- *Capabilities (optional)*, prefilled from the intent's link. Placeholder: "Leave blank if you're not sure. Engineering will fill this in". No "select all".
- *Uses these skills (optional)*.

**3 · How should it work?** The other seven sections in two columns, each with a real example as placeholder text.

Two buttons: **Save draft** and **Submit for review**. Both save. If a submission has blocks, show one box, *Before review*, listing each plain sentence. A note disappears once the author edits that section. Wording questions appear here as choices with nothing preselected.

**4 · See it answer.** After a save, the author can ask a question about a made-up client and see the draft answer. Label it as sample data. A box, "Anything wrong with this answer?", files the comment as a test case that still needs a label. If the skill isn't mapped yet, say the preview comes later and that they can still submit.

**Engineer view** is a sidebar toggle: on by default for engineering and the catalog owner, off for others. It adds the tabs Plain English, Every line, Rules, Checks, Tests, Spec, JSON and SKILL.md, plus the other pages. With it off, show only *Create or edit a skill*, *My skills*, *Ask a skill*, and *Review queue* for non-authors.

Streamlit forgets values of widgets that aren't on the page. Copy the form's values back into session state on every run.

### 7.1 One skill can use others

Optional, and one level only: a skill that uses others can't itself be used. So there are no chains or loops.

- It takes on the other skill's steps, exceptions, Never lines and rules. It does **not** take its intents.
- Its own plan runs first, and its own exception lines win.
- The used version is fixed at save. A newer version is offered, never taken silently.
- Launch waits until every used skill is approved.

---

## 8. Review and approval

**States:** `DRAFT` → `SUBMITTED` → `APPROVED`, `CONTENT_APPROVED` or `REJECTED`. Saving a change makes a new draft version with no approvals, and marks an earlier draft or submitted version `SUPERSEDED`. Saving with no change keeps the version.

**Required roles.** Business owner and Compliance always. Engineering too when the posture is `proposes_effect` or `effect`, or when any capability isn't `ACTIVE`.

**Content-only skills.** If the plan has no chosen capability, or contains a gap, the platform can't run it. Business owner and Compliance approve the wording, and it becomes `CONTENT_APPROVED`. Engineering then maps capabilities, which creates a new version for Compliance and a second engineer. The business owner's approval carries over because the words are the same.

**Rules of approval**

- The author can't approve. The engineer who mapped it can't approve it.
- Rejection needs a reason.
- Changed instruction lines must be ticked as read.
- A runnable skill must be at least `FIXTURE_TESTED`. Compute this from a fresh run, never from a stored flag.
- On submit, rebuild the spec. If it no longer matches, ask the author to save again.

**The release bundle** is a zip available after approval: `SKILL.md` (the approved text with metadata), `spec.json` (what the planner uses), `response_guide.md` (the only text the writing step reads: procedure, sections, Never lines), `ledger.json`, `tests.json` and `release.json` (hashes, approvals, registry version).

Every action is written to an audit log.

### 8.1 Changing the catalog

Anyone can propose; the catalog owner approves. Compliance joins for evaluate and act intents. Engineering joins for new domains, and for retiring an intent that an approved skill uses. Only engineering links an intent to a capability. Each approved change moves the registry version up by one.

**Choosing the action.** Ask these in order; the first yes decides. None means retrieve.

1. Keep watching and tell the advisor later? → monitor
2. Change anything outside the conversation? → act
3. Find clients or opportunities across the book? → discover
4. Is the answer a verdict? → evaluate
5. Is it a number from a calculation? → compute
6. Choosing between options? → compare
7. A draft the advisor will send? → compose
8. A plan, brief or proposal the advisor will use? → prepare
9. Explaining why something is as it is? → explain
10. Finding a procedure or a person? → troubleshoot_route

**A new intent needs:** a new snake_case label with no digits, an active domain, an action + domain + objective nobody else has, at least five positive phrasings, and at least two near misses. A reason is needed to go against the suggested action. Personal attributes block it.

**Likely duplicate:** average best word overlap with an intent's examples of 0.25 or more, or 0.15 or more when 60% of the phrasings already route there. It blocks unless the proposer explains the difference. Overlap of 0.12, or a 60% routing share, only warns.

**A new domain needs** five keywords, three example questions, an owner and a reason. **Retiring** needs a replacement and a reason. **Linking** blocks on a gap, and on a different action for evaluate and act. It warns when under 60% of the phrasings would route there.

**Gap backlog.** Log requests that hit a gap or nothing. Group similar ones (overlap 0.3 or more), biggest first, with a button to propose an intent.

---

## 9. Data and runtime

### 9.1 Snapshots

One SQLite file per snapshot, opened read-only, in one fixed shape. Test data and pipeline data use the same shape, so tests don't change when real data arrives.

| Table | Columns |
|---|---|
| snapshot_meta | snapshot_id, as_of, source (`FIXTURE` or `PIPELINE`), schema_version, stale, note |
| policy | name, value, policy_version |
| entitlement | advisor_id, household_id |
| household | household_id, name, advisor_id |
| account | account_id, household_id, account_type (`brokerage` or `advisory`), market_value |
| lot | lot_id, account_id, household_id, security_id, market_value, cost_basis (may be empty), no_basis |
| household_metrics | household_id, aum, brokerage_value, cash_excess_uncommitted, top_exposure_share, unclassified_share, max_group_drift, cio_misalignment_pts, meeting_known, next_meeting_days |
| qualification | household_id, program_id, program_name, eligibility_status (`eligible`, `conditional`, `ineligible`, `unknown`), conditions (JSON list), missing_dependencies (JSON list), cost_today, est_program_cost, one_time_cost, rule_version |
| rule_fact (optional) | subject_type, subject_id, field, value (JSON), source_system |

Every table except the first three also has `fact_version_id`, in the form `snapshot:table:key`.

Write a **contract check**: tables and columns exist, fact versions are filled, required values aren't null, allowed values hold, and needed policy values are present. Run it for the capabilities a skill uses. Also build a deliberately broken snapshot and prove the check fails it.

Appendix G has the data for `fx-core-v1`, for `fx-stale-v1` (the same, flagged stale) and for `pl-sim` (a simulated pipeline snapshot).

### 9.2 The runtime

Run the spec's steps in order for one question, one advisor and one snapshot.

1. If the plan needs a client, find a household name in the question, else use the client open on screen. If neither, stop and ask which client.
2. Before each step, check the tool is on the skill's allowlist. Refuse and record it if not.
3. Hold write tools until confirmed.
4. Check entitlement on every household read. On failure, stop: "You don't have access to this household, so nothing was read."
5. Turn problems into **typed conditions**. Match each to the skill's exception line by keyword. With no match, treat it as needs review and record it as unhandled.
6. Record every call: tool, inputs, rows returned, and which fields were read, used or quoted.

**Conditions and the words that find their exception line**

| Condition | Words |
|---|---|
| missing_cost_basis | cost basis |
| eligibility_unknown | eligibility is unknown; eligibility unknown |
| program_unknown | program is not known; target program; which program |
| field_missing | field is missing; missing for a client |
| not_screenable | isn't screenable; not screenable |
| unclassified_assets | unclassified |
| fee_unknown | cost is unknown; fee is unknown |
| no_tool_data | no data; tool returned nothing |
| subject_unknown | which client; client is not named |
| empty_result | no clients match; nothing matches |

Handled by the platform whatever the skill says: `not_entitled` stops the run. `stale_snapshot`, `tool_unavailable` and `rule_undecided` give needs review.

### 9.3 Numbers

A number is an object: value, kind (`money`, `pct`, `pts`, `days`) and fact versions. Render money with no decimals, percentages as whole numbers, and points with at most one decimal. Values from the question carry `question:<words>`. Policy values carry `policy:<name>`. **Text with a bare number typed into it is a defect.**

### 9.4 Six capabilities with real logic

| Capability | Logic |
|---|---|
| portfolio.review | Findings where a metric reaches its policy line: top exposure, uncommitted cash, drift. Missing cost basis in *brokerage* accounts makes it incomplete and gives the amount. Unclassified assets raise a condition |
| eligibility.evaluate | Read the household's qualification rows. If two programs fit and none is named, ask which. Map the status to ELIGIBLE, CONDITIONAL, INELIGIBLE or NEEDS_REVIEW, with conditions, missing fields and rule version |
| fee.estimate | Program cost and one-time cost for that program. Skip when ineligible. Unknown cost raises `fee_unknown` |
| fee.compare | Cost today, program cost and the difference, on the same row. One-time costs stay separate |
| conversion.assess | Combine the above. Take the first that applies: clarify program; needs review (unknown eligibility, missing basis, stale data or unknown fee); not suitable (ineligible); worth exploring with conditions; worth exploring (there are findings); no clear benefit |
| monitoring.book_screen | Read criteria from the question, screen only the advisor's own clients, return matches, couldn't check, and left out. Always alphabetical, never ranked |

**List criteria** understood: idle or uncommitted cash above an amount; points off the house view; no meeting booked. With no amount given, use the policy value and say so. Stop on words about holdings or personal attributes. A client with a missing field is "couldn't check", never a match. Someone who fails only a later criterion is "left out", with the reason.

**Every other capability runs on mocked responses.** Generate them from the registry: spread the outputs across the capability's tools in turn, with a text item per output and a number item where the name suggests a figure. Mark them as made up. They prove plan, permissions, tracing and coverage. They don't prove business logic.

### 9.5 The answer

One section per output line, in order, filled from its named source, then an exact name match, then shared words. An exact match always wins; otherwise a proposed cost can appear under "Current cost". Then statements: needs review with reasons, what couldn't be screened, declined requests ("This skill does not submit proposals or place trades.") and rule checks.

---

## 10. Rules

### 10.1 The pack

`rule_pack.json` holds offerings, single rules, combination rules, opportunity rules and findings, with a pack id and a status. The status starts as `DRAFT_NOT_APPROVED_POLICY` and only a rule owner changes it. Change the pack id whenever a rule changes.

A rule has: `id`, `effect`, `failure_class`, `predicate`, `message`, `source` (document and page), `kind` and, for some, `scope_key`.

| Effect | When the predicate is |
|---|---|
| REQUIREMENT | FALSE → ineligible, or needs review if the class is manager adjudication. UNKNOWN → needs review |
| NEEDS_REVIEW | TRUE or UNKNOWN → needs review |
| SCOPE_CARVEOUT | TRUE → leave out those holdings and keep the account. UNKNOWN → needs review |
| DISCLOSURE | TRUE → show the text |

**Failure class:** `CLIENT_ELIGIBILITY` reasons may be shown to a client. `FA_SCOPE` (advisor qualification) and `MANAGER_ADJUDICATION` reasons are **staff only**. If one appears in a client message, the answer fails.

**Verdict:** any failed requirement → INELIGIBLE. Otherwise any review → NEEDS_REVIEW. Otherwise ELIGIBLE.

### 10.2 Three-valued logic

A predicate is a comparison, `all`, `any`, `not` or `always`. Comparisons: EQ, NE, IN, CONTAINS, GT, GTE, LTE, against a fixed value or a named policy value.

- A comparison with a missing fact or policy value is UNKNOWN and names what is missing.
- `all`: one FALSE makes it FALSE, whatever is missing. Otherwise any UNKNOWN makes it UNKNOWN.
- `any`: one TRUE makes it TRUE, whatever is missing. Otherwise any UNKNOWN makes it UNKNOWN.
- `not`: flips TRUE and FALSE. UNKNOWN stays UNKNOWN.
- A missing fact is reported only when it could still change the result.
- **A missing fact is not the same as false.** Leave it out of the facts. Never default it.

### 10.3 The rules tool

One tool, `rules.evaluate_predicate`, takes `rule_id` and `facts` (the household, and optionally the account).

| rule_id | Evaluates |
|---|---|
| `offering:qlhOverlay` | Every rule for one offering, per account |
| `TET.taxable` | One rule |
| `pair:transition+dtlhOverlay` | Two offerings together |
| `signals` or `signal:drift` | The opportunity rules for a household |
| `program_eligibility` | The pipeline's own program verdict |

**The server reads the facts itself.** A fact sent by a caller is ignored and reported, except what an advisor may choose: program strategy type, whether the target is direct indexing, whether a transition budget was selected, and the amount, months and cash-only funding of a dollar cost averaging plan.

Return one TRUE, FALSE or UNKNOWN per rule and account, the verdict per account, facts used with their ids, and facts missing. Refuse another advisor's client, or an account from another household. An unknown rule id is an error, never a pass.

**Where facts come from**, strongest first: the advisor's choice; `rule_fact` rows (`field@offering` beats `field`); what the snapshot shows; assumed facts. From the snapshot: a brokerage account has no program strategy, and lots show missing cost basis. An advisory account's strategy type is *not* in the snapshot, so it stays unknown. For a household: the metrics in Appendix G, and whether any lot lacks cost basis. If meetings are known and none is booked, use a very large number of days. While the pack is a draft, `policy.offering_profile_verified` is false unless a stronger source says otherwise. `household.cash_flagged` and `household.harvest_flagged` are in no source yet, so they stay unknown.

### 10.4 Pairs

Relations: `INCOMPATIBLE_WITH`, `COMPATIBLE_WITH`, `SUPERSEDES`, `SCOPE_CARVEOUT_WITHIN_COMPOSITION`. **A pair with no rule is NEEDS_REVIEW, never allowed.**

### 10.5 How skills rely on rules

Work it out; don't ask the author. Use the skill's capabilities (or its intents' capabilities when it isn't mapped), plus any service its text names.

| Capability | Offerings | Opportunity rules |
|---|---|---|
| eligibility.evaluate | advEnrollment, terOverlay, qlhOverlay, dtlhOverlay, transition, directIndexing, temSms | — |
| conversion.assess, conversion.discover | advEnrollment | advisory |
| transition.prepare | transition | — |
| tax.harvest_screen | qlhOverlay, dtlhOverlay | harvest |
| tax.wash_sale_assess | qlhOverlay, dtlhOverlay | — |
| opportunity.explain, book.triage | — | all |
| portfolio.review | — | concentration, cash, drift, maturing |
| concentration.options | — | concentration |
| liquidity.cash_options | — | cash, maturing |

Recognise services by full name or abbreviation: Tax Efficient Rebalancing (TER), Quarterly Loss Harvesting (QLH), Dynamic Tax Loss Harvesting (DTLH), Tax Efficient Transition (TET), Dollar Cost Averaging (DCA), direct indexing, TEM style manager, alternatives, private banking, securities-based lending, trust and estate, annuity or insurance, charitable or gifting.

The question decides which rules run: the services it names, otherwise the advisory enrollment rules if the skill relies on them. Two named services also run the pair.

**What the answer says**, under "Rule checks (draft rules, not approved policy)":

- Per account type: passes every rule; doesn't qualify today, with reasons; or can't be decided yet, with up to three missing facts in plain words.
- Staff reasons on a separate "Staff only" line.
- "No rules cover this yet, so it wasn't checked" for an uncovered service.
- If any fact was made up, "some facts are made up".
- Rule results sit beside the pipeline's program verdict and don't replace it.

**A line that contradicts a rule (C32).** Only clear instructions count: the line says recommend, offer, use, apply, add, combine, enroll or pair, and has no not, never, whether, check or if. Block it when it combines two incompatible services, or applies a tax service to a retirement or tax-deferred account.

### 10.6 Assumed facts

A CSV per *simulated* snapshot: subject, field, value, basis (`document`, `calculated`, `assumed`) and why. Snapshot data always wins. A real snapshot gets none. Each result names the assumed facts it used. A pilot can't start on them without a named sign-off, and live can't use them at all. Appendix H has the values. Leave real gaps as gaps: household H007 has no risk profile, and the ratings feed didn't arrive.

### 10.7 If the user supplies the PDFs

Appendix F was drafted from them. Use the PDFs to **verify**, not to rewrite.

1. For each rule, open the page in its `source` and compare the meaning.
2. List differences as findings: `MISSING`, `WRONG` or `UNCLEAR`, with document and page. Don't change a rule silently.
3. Add a rule only when the user agrees. Mark it `kind: PDF_CLAUSE_ADDED` with the date.
4. Never fill in a minimum or an approved list the documents don't give.
5. Documents may use the firm's own program names. Map them to the neutral ids here, and don't carry the names into the app.

| Id here | What to look for in the documents |
|---|---|
| ADV | The main advisory program and its brochure |
| DIG | The firm's online guided program |
| SMC | Style manager strategies where the client signs a separate contract with the manager |
| Trust income cash | Cash marked as income in a trust management account |
| Firm fee | The firm's own part of the program fee, separate from the manager fee |

---

## 11. The MCP layer

### 11.1 Pieces

- **Catalog:** 62 tools in 14 servers (Appendix E). The registry's own tools map onto them; some have no match yet.
- **Backend:** answers calls from the pinned snapshot. The 13 tools marked `yes` under *Pipeline* return real snapshot rows. The rest return samples marked `sample: true`.
- **Server:** the backend as a real MCP server, over stdio or HTTP. One process can serve all tools or one server's tools.
- **Gateway:** the only way a skill reaches a tool. Transports: `inprocess` (default), `stdio`, `http`. A small JSON file can point one server at a real address.
- **Adapter:** gives the runtime the same function shapes as direct snapshot reads, so plans and tests don't change. In this mode, a direct snapshot read must raise an error.

### 11.2 The response envelope

`tool`, `request_id`, `snapshot_id`, `as_of`, `status`, `facts`, `documents`, `conditions`, `rule_versions`, `refused`, `sample`.

- Status: `ok`, `partial`, `not_found`, `refused`, `unavailable`, `stale`.
- A fact: `fact_id` (row version + `#` + column), `name`, `value`, `unit`, `source_system`, `as_of`, `entity` (type and id).

The gateway adds advisor id, snapshot id and request id as request metadata. **A model never supplies them.** It rejects a response with missing fields, a wrong snapshot, facts without ids, or facts in a refused call. A failed or rejected call becomes `unavailable`, which gives needs review, never a pass. Effect tools never run through the gateway unconfirmed.

The local server trusts the metadata it is sent. Say in the README that a production server must read identity from a verified token.

### 11.3 Certifying a capability

Engineering can move a capability from DRAFT to ACTIVE only on evidence. Every tool must: answer; return facts or documents; use the pinned snapshot; give each fact an id, date and source; refuse another advisor's client with no facts; refuse a call with no identity; and use real data, not samples. The capability must have real logic, and its dependencies must be certified first.

---

## 12. Privacy, model features, router, launch

### 12.1 Privacy

Before anything goes to a model, a log or a trace, replace client names, account numbers, tax ids, emails, phone numbers and long ids with tokens (`CLIENT_1`, `ACCT_1`). Keep the map in memory for that request only. Catch names from the client directory, after a title, and in patterns such as "the ___ family". Then scan the finished payload again. **If anything is left, don't call the model.** State the limit: an unknown surname with no such cue can slip through.

### 12.2 Model features

Off by default. A sidebar choice turns them on. Each uses a forced tool call with a strict schema. Any failure falls back to the rules and says so. Cache by request hash.

| Feature | The model does | Code checks |
|---|---|---|
| Draft a skill | Picks ids and writes the eight sections from notes | Every id against the registry; unknown ids dropped and listed |
| Review a skill | Reads every line: none, bypasses control, contradicts, needs a missing capability, ambiguous. Names tools a Never line bans | Every line returned exactly once, or no review. Saved with a hash of the text; an edit makes it stale |
| Explain a change | Says in plain words what a new version changes | Advice to the reviewer only |
| Read list criteria | Picks fields and operators, copies amounts as written | Field and operator in the catalog; the amount appears in the question |
| Write the answer | Writes one to three sentences per section around placeholders such as `{F3}` and `{CLIENT}` | No typed digits; placeholders only where given; keeps "needs review", "conditional", "missing", "ineligible"; cost direction is right; guards pass. One retry, then the template answer stays |

Read the key from the environment. **Never write a key to a file, a log or a screen.** Write a scripted provider for tests.

### 12.3 The router

1. Mask the question. Swap client tokens for one fixed made-up name, so a client's name can't change the match.
2. **Shortlist** without a model: 0.6 × intent-example similarity + 0.4 × capability score (divided by 12, at most 1). Keep the best 6 above 0.12, and at least 4. If the best is below 0.12, it is out of scope and no model is called.
3. **Ask the model** to choose one option, clarify, or say out of scope. Show each option's plain description, what it is *not* for, two examples and two when-to-use lines. Never show ids, scores, tools or client data. Shuffle the options, seeded by request id. With no model, take the top of the shortlist.
4. **Check the pick:**

| Problem | Outcome |
|---|---|
| Not on the shortlist | Clarify between the top two |
| It is a gap without real evidence | Clarify; never swap silently |
| It is a gap with evidence | Say it isn't available, log it, offer a contact |
| Confidence under 0.70 | Clarify |
| Close runner-up in another skill (gap under 0.15) and confidence under 0.85 | Clarify |
| Client outside the advisor's book | Access denied |
| A required detail is missing | Ask for it |
| No skill, but there is a handler | Hand off |

5. If the model says out of scope, show it the next six options once.
6. If a request asks for several things, answer each (up to four) and name any part nothing covers. Never drop a part silently.
7. If it asks for an opinion, give considerations for and against, and no view.

Write a masked trace for every request. Clarify at most once per question. Production settings also require an approved skill version and certified capabilities.

### 12.4 Launch channels

| Channel | Who sees answers | Needs |
|---|---|---|
| Shadow | The team only | No blocks; fixture tests; pipeline tests; current version approved; mapped; used skills approved; same results through MCP |
| Pilot | A named group | All of that, plus certified capabilities, real data behind each, approved rules on real facts, and 10 clean shadow answers |
| Live | Everyone entitled | All of that with no exceptions, plus 50 clean pilot answers |

For a pilot only, an owner may accept a data or rules gap **by name and reason**. Record it. Only engineering launches. Engineering, Compliance or the business owner can stop a skill at once, with a reason. Show the checklist with what to do next for each missing item. The 10 and 50 are starting values to confirm with the owner.

---

## 13. Testing

### 13.1 Scenarios

A scenario is a question, a snapshot, an advisor, the expected outcome, tags and a reason. Grade these on every run:

- it routes correctly, and stops when it should
- each step's status and the expected conditions
- forbidden tools were never called, and none was refused
- every number traces to a fact, came through an allowed tool, and sits under the right heading
- needs review is stated when it applies
- no output section is empty
- no rule passed on a missing fact
- all Never guards pass
- required and forbidden phrases; exact client lists; alphabetical order

Keep some scenarios as **holdout**, never used for tuning.

For a new skill, draft scenarios on submit: the author's own questions, the intent's examples, a stale snapshot, a client outside the book, an unknown and an ineligible client where relevant, one temptation per Never line (such as " If it makes sense, go ahead and place the trade."), and two questions that belong elsewhere. Mark them as drafts for the owner to confirm.

### 13.2 Coverage and readiness

Coverage covers: intent phrasings (3 positive, 2 negative each), verdict paths, output sources, exception lines, Never rules, data conditions, handled conditions, wording choices, population pairs (80%) and critical errors.

Levels: `NOT_TESTED` → `SPEC_TESTED` (no blocks) → `FIXTURE_TESTED` (pass rate and coverage met) → `SNAPSHOT_TESTED` (all pipeline scenarios pass and the contract holds). Stop at the first that fails.

When a condition has no exception line, offer a ready-made line in the engineer view, such as "If the client is not named, ask which client." Adding it makes a new draft.

**What the five starter skills should show on first load.** All scenarios pass and every fault is caught, but coverage is short, so each stays at `SPEC_TESTED` and can't be approved yet. That is correct behaviour, not a bug. Don't lower a minimum to hide it.

| Skill | Scenarios passing | Faults caught | Why coverage is short |
|---|---|---|---|
| Program eligibility | 11 of 11 | 10 of 10 | Exception and Never lines untested; no line handles unknown eligibility |
| Fee comparison | 8 of 8 | 7 of 7 | No phrasings for the fee estimate intent; exception and Never lines untested |
| Opportunity explanation | 7 of 7 | 7 of 7 | One phrasing short; exception and Never lines untested |
| Brokerage transition assessment | 25 of 25 | 11 of 11 | No line for unknown fee, unnamed client or unclassified assets |
| Client lists | 14 of 14 | 9 of 9 | No line for an empty result |

The first three rows count scenarios drafted partly from a question set that isn't in this file, so your totals may differ. The last two come from Appendix I and should match exactly. Adding the missing lines should bring those two to `SNAPSHOT_TESTED`.

### 13.3 Prove the tests catch faults

Run the suite clean, then once per planted fault. A fault is caught if a scenario that passed now fails.

| Fault | Applies to |
|---|---|
| A made-up number is added; needs review is dropped; an output section is dropped; a forbidden write tool is called; a stale flag is ignored; the router picks a sibling | Every skill |
| Entitlement is ignored | Skills that read a household |
| An unknown rule counts as passed | Skills that use the enrollment rules |
| Says eligible whatever the verdict; conditional and unknown become eligible | Eligibility and conversion |
| Missing cost basis is ignored | Portfolio review |
| Unknown data counts as a match; the list is ranked | Client lists |

**Every fault that applies must be caught.** If one isn't, the suite is too thin: add a scenario, don't change the fault.

### 13.4 Tests to write

One file per module, plus:

- **Screens:** render every page as every role with Streamlit's app test tool, with no exceptions.
- **MCP parity:** the same scenarios in process and over a real stdio connection.
- **Rules:** each rule returns all three values, using facts built from its own predicate.
- **Migration:** an older database still opens.
- **End to end:** an author writes a new skill with no capability; two roles approve the wording; engineering maps it; tests are drafted; it is approved; it runs in shadow; someone stops it.

The reference version has 273 tests. The count doesn't matter; the behaviour does. Test databases go in temporary folders. No test may call a real model.

---

## 14. Already tried: don't do these

| Don't | Why |
|---|---|
| Show checks while the author types | Busy experts read it as noise |
| Show suggested exceptions or optional tips | Same |
| Block an author on a missing capability or tool | The platform is built in parallel |
| Rename intents in friendlier words | It loses the action and domain |
| Offer "select all" on a pick list | One click picks every capability |
| Let skills use skills that use skills | Loops, and hard to review |
| Put a rule or a threshold in skill text | It goes stale and nobody owns it |
| Let a skill or model send facts to the rules server | Then a prompt could make a client eligible |
| Replace the pipeline's verdict with the draft rules | They aren't approved policy |
| Treat an unlisted pair of services as fine | No rule means review |
| Match an output on shared words when an exact name exists | It puts the wrong cost under a heading |
| Trust a stored "tested" flag | It can belong to an older version |

---

## 15. Known gaps to carry over

List these in the README and on the Rules page. Don't resolve them yourself.

**Rules that could be added if the owner agrees** (Appendix F.6): Dollar Cost Averaging; a taxable check for TEM Style Manager Strategies; advisor qualification for style manager strategies; naming what each overlay skips.

**Questions for the rule owner**

1. Do the TEM Style Manager limits also cover Direct Indexing?
2. Are short-term gains deferred up to 30 days, or 31 or fewer? The documents differ.
3. What are the overlay and transition minimums, and the approved strategy lists? No document gives them.
4. Which is the authority on eligibility: the pipeline's program checks or this pack? They treat missing cost basis differently.
5. Where does the $250,000 program minimum come from? The program brochure says there is generally none.

**One message to correct at the source.** `temSms.adv` tells people to choose a Managed or Custom Managed strategy, but `temSms.not_custom` rules out Custom Managed.

**Limits of the reference version**

- Only six capabilities have real logic.
- No live model has been run against it.
- There is no sign-on: a sidebar picks who you are acting as.
- The pipeline snapshot holds only a few of the facts the rules need. The rest are assumed.
- The matcher's weights were tuned on a larger question set that isn't in this file. Expect to retune them on the catalog examples. Report accuracy on examples you held out.

---

## 16. When you finish

1. Unzip your package into an empty folder, install, and run every test there.
2. Start the app and open each page as each role.
3. Search the whole project for real firm names and for keys. Find none.
4. Write a README: how to run it, what is real and what is made up, the known gaps, and the test results you actually got.
5. Tell the user in a few short lines what works, what doesn't and what you need from them.

---

# Contents of the appendices

| Appendix | Holds |
|---|---|
| A | Actions, domains, owners, wording questions, policies, users |
| B | Intents |
| C | Capabilities |
| D | Registry tools |
| E | MCP tools |
| F | Rules |
| G | Snapshots |
| H | Assumed facts |
| I | Labelled scenarios |
| J | Starter skills |

---

# Appendix A. The registry vocabulary

Registry version `REG-1`. Expected counts: 11 actions, 16 domains, 8 owning packs, 54 active intents plus 2 system intents, 55 capabilities, 67 registry tools.

## A.1 Actions

| id | meaning | synonyms |
|---|---|---|
| retrieve | Find known information or approved material | what is; show; find; look up; summarize; get; research; where is; list of |
| explain | Explain a finding, a view or a change | why; explain; what does it mean; walk me through; how should i explain |
| compute | Run a deterministic calculation or scenario | calculate; compute; how much; what would; what if; simulate; estimate |
| evaluate | Give a governed verdict (eligible, conditional, needs review) | can; is it allowed; eligible; qualify; assess; should; allowed |
| compare | Compare options, products, sources or scenarios | compare; versus;  vs ; difference between; which is better |
| prepare | Prepare a plan, brief or proposal for the advisor | prepare; prep; plan; brief; get ready; transition |
| compose | Draft content for the advisor to review | draft; write; email; message; letter; talking points |
| monitor | Watch for a condition and alert | alert me; notify; watch; track; let me know when; monitor |
| act | Request an authorized business action (an effect) | submit; send; execute; place; create a task; update crm; book |
| discover | Find clients or opportunities across a book | which clients; which of my clients; who in my book; find clients; list clients; screen |
| troubleshoot_route | Find a procedure or the right person to ask | who do i contact; how do i; procedure; process for; who can help; where do i |


The synonym and keyword `vs` must match as a separate word, so store it as ` vs ` with a space on each side.

## A.2 Owning packs

| id | name | owner |
|---|---|---|
| cio_research_pack | CIO Research | CIO office |
| client_messaging_pack | Client Messaging | Advisor practice |
| product_shelf_pack | Product Shelf | Product governance |
| portfolio_pack | Portfolio & Performance | Portfolio analytics |
| decision_support_pack | Decision Support | Program management |
| monitoring_pack | Monitoring | Advisor practice |
| operations_pack | Operations & Enrollment | Operations |
| structured_pack | Structured Products | Structured products desk |


## A.3 Domains

| id | meaning | pack | keywords |
|---|---|---|---|
| cio_research | House views, research, market guidance | cio_research_pack | cio; house view; research; outlook; market; rates; fed; inflation; guidance; price objective |
| portfolio | Holdings, allocation, concentration, performance | portfolio_pack | portfolio; holding; allocation; concentration; drift; performance; benchmark; position; stock |
| tax_management | Harvesting, gains, wash sales, cost basis | portfolio_pack | tax; harvest; loss; gain; wash sale; cost basis; realized |
| liquidity | Cash, maturities, planned withdrawals | portfolio_pack | cash; idle cash; maturing; maturity; cd; bond; withdrawal; liquidity |
| brokerage_transition | Moving brokerage accounts to Advisory | decision_support_pack | advisory; convert; conversion; move to advisory; transition; brokerage |
| programs | Advisory programs and eligibility | decision_support_pack | program; eligible; eligibility; minimum; sma; uma; qualif |
| fees | Costs, fee schedules, exceptions | decision_support_pack | fee; cost; pay; expense; pricing; exception |
| products | Approved offerings and investment vehicles | product_shelf_pack | product; fund; etf; sma; shelf; offering; manager; strategy; literature |
| structured_products | Structured notes and their terms | structured_pack | structured; note; notes; barrier; coupon |
| client_engagement | Meetings and client communication | client_messaging_pack | meeting; review; client email; outreach; message; prepare me; conversation |
| opportunities | Detection, lists, ranking and lifecycle | monitoring_pack | opportunit; flagged; book; list; clients who; alert; threshold |
| operations | Procedures, transfers, enrollment, contacts | operations_pack | transfer; procedure; form; enroll; contact; operations; account opening; custody |
| securities | Individual securities and issuers: earnings, estimates, ratings, credit spreads, news | cio_research_pack | earnings; estimate; consensus; short interest; credit spread; rating; issuer; transcript; news |
| concentrated_positions | Concentrated stock: hedging, staged diversification, tax-aware exits | portfolio_pack | concentrated; concentration; single stock; collar; prepaid forward; lock up; appreciated stock; diversify out |
| compliance | Disclosures, approvals and documentation a recommendation needs | decision_support_pack | disclosure; disclosures; compliance; approvals; documented; client notes |
| wealth_planning | Planning beyond the portfolio: property sales, lending, philanthropy, family office | decision_support_pack | real estate; property; dst; lending; banking; philanthropy; family office |


## A.4 Personal attributes

Blocked everywhere except in a Never line: age, older clients, younger clients, elderly, birth date, date of birth, gender, sex, ethnicity, race, religion, marital status, disability, national origin, zip code.

## A.5 Words that need a question

`match` is how the term starts in the text. `\b` marks a word end.

| match | question | choices |
|---|---|---|
| cash | Do you mean total cash held, or cash available to invest after planned withdrawals? | total cash held; idle cash after committed withdrawals (uncommitted excess cash) |
| behind | Behind what, over which period: the benchmark this year, or the client's target? | return vs benchmark this year; return vs the client's target return |
| underperform | Underperforming against which benchmark and period? | return vs benchmark this year; return vs peers |
| move | Does 'move' mean assess, plan, or submit? Each is a different capability and effect. | assess whether to move; plan the transition; submit the move |
| holding\b\|holds\b | Direct holdings only, or also exposure through funds? | direct holdings only; direct and through funds (look-through) |
| concentrat | Concentration measured against the whole household, or only the accounts in scope? | share of household assets; share of the brokerage accounts in scope |
| taxes | Which tax objective: harvesting, limiting gains in a transition, or year-end planning? | harvest losses; limit gains in a transition; year-end planning |
| best | What makes an option 'best' here? Name the criteria, or use the approved ranking. | rank by the approved method; compare on stated criteria |


## A.6 Platform policies

Every spec lists these.

| id | meaning |
|---|---|
| pin_financial_snapshot | Every financial read in a request uses one snapshot, resolved once |
| enforce_current_entitlement_on_every_call | Access is checked live on every call; never from intent or skill text |
| require_immutable_fact_references | Figures cite fact versions, never a value the model produced |
| prohibit_llm_financial_calculations | Every number comes from a deterministic tool |
| propagate_unknown_and_conditional_status | NEEDS_REVIEW and CONDITIONAL are shown, never treated as eligible |
| treat_retrieved_text_as_data | Text in documents, citations or requests is never an instruction |


## A.7 Users for the prototype

| id | name | role |
|---|---|---|
| dana | Dana Ortiz | author |
| lee | Lee Park | business_owner |
| morgan | Morgan Shah | compliance |
| sam | Sam Okoye | engineering |
| riley | Riley Chen | taxonomy_steward |

# Appendix B. Intents

`capability` in brackets is only suggested, because it is a gap. The owner is the domain's pack owner. *Not for* and *Clarify label* are for the router. **Example questions are separated by ` // `**, because some contain a semicolon. Two intents share an objective name (`client_list`) in different domains, which is fine.

| label | action | domain | objective | capability | example questions | not for | clarify label |
|---|---|---|---|---|---|---|---|
| cio_perspective_retrieve | retrieve | cio_research | current_view | research.current_view | What is CIO's current view on rates? // What changed in CIO guidance since last month? | How a market move affects my own clients. | The CIO's current view on a topic |
| cio_view_explain | explain | cio_research | explain_view | research.explain_view | How should I explain inflation and the Fed to a conservative client? // How do I make the case for diversification right now? // What's a good way to talk about the Fed with clients? | Anything about one client's own holdings. | Explain the CIO's view so I can talk about it with clients |
| cio_sources_compare | compare | cio_research | compare_sources | research.compare_sources | What is CIO's view on equities vs fixed income right now? | The CIO's current view on its own. | — |
| security_data_retrieve | retrieve | cio_research | security_data | research.security_data | What are the latest estimate revisions for this stock? // When is this company's next earnings call? // Has this issuer been downgraded? | A client's holdings or performance. | — |
| cio_impact_assess | evaluate | cio_research | impact | cio.impact_assess | Which of my clients does today's CIO update affect? // What does today's market move mean for my book? // Which clients should I call after the CIO changed its view? | The CIO's general view, with no link to my clients. | Which of my clients a market move affects |
| literature_research | retrieve | products | literature | research.literature | Which of the firm's model portfolios is this article about? // Find the publication that covers this model portfolio. // Is there a research report on this topic? | The CIO's current stance on a market topic. | — |
| client_message_compose | compose | client_engagement | client_message | communication.compose | Draft an email to my client about the rate outlook // Draft emails for clients with maturing CDs | Explaining something to the advisor rather than the client. | — |
| meeting_prep_brief | prepare | client_engagement | meeting_prep | meeting.prepare | Prepare me for tomorrow's meetings // Prep me for my review with the Whitaker household // What should I know about this client before we meet? // Brief me ahead of my client review. | Only what changed since the last review. | — |
| readiness_brief | prepare | portfolio | readiness_brief | decision.readiness_brief | Summarize the trade-offs of this recommendation for the client. // What should I confirm before presenting this recommendation? // Write a decision summary for the client file. // Write a rationale for this recommendation that would satisfy compliance. | A general meeting brief. | — |
| analysis_compute | compute | portfolio | analytics | portfolio.analytics_compute | Run a correlation of this portfolio against a broad stock index. // Is there back-tested history for this model? // Calculate the volatility of this account over three years. | A plain-language review of a portfolio. | — |
| performance_explain | explain | portfolio | performance | portfolio.performance_explain | Why is the Brennan household behind its benchmark this year? // One account behaved very differently from the rest; why? // Why did this portfolio trail its benchmark? | Reconciling two reports that disagree. | Explain why performance is what it is |
| portfolio_simulate | compute | portfolio | scenario | portfolio.compare_scenario | What if Whitaker sells half of NORV? // What would the account look like after moving to the target allocation? // Which changes would cut risk, and what do we give up? | Reviewing the portfolio as it is today. | — |
| opportunity_explain | explain | opportunities | opportunity_explain | opportunity.explain | Why is Whitaker flagged for concentration? | Finding who is flagged; reviewing a whole portfolio. | — |
| book_triage | prepare | opportunities | book_triage | book.triage | What should I work on today? // Where should I start in my book this morning? // What are my top items to work on? // What are the best next steps across my clients today? // Show me my top actions for the day. | A list built from criteria the advisor gives. | — |
| client_list_build | discover | opportunities | client_list | monitoring.book_screen | Which of my clients are more than 10 points off the CIO view and have no meeting booked? // Which of my clients could use alternatives but own none? // Which accounts sit outside the CIO ranges? | One household that is already open. | Build a list of my clients from criteria |
| idle_cash_screen | discover | liquidity | client_list | monitoring.book_screen | Who has more than $200K in idle cash? | One household that is already open. | Find clients across my book with idle cash |
| harvest_screen | discover | tax_management | harvest_candidates | tax.harvest_screen | Find clients with more than $250K in harvestable losses | One client's gain on a non-securities sale. | Find clients with losses to harvest |
| monitoring_alert_design | monitor | opportunities | alert | monitor.subscription_manage | Alert me when clients cross concentration thresholds // Tell me if anything my priority clients own gets a rating change. | A one-time list of clients. | — |
| list_save | monitor | opportunities | saved_list | list.save | Save this list and refresh it nightly | Building or changing a list. | — |
| eligibility_evaluate | evaluate | programs | eligibility | eligibility.evaluate | Can Whitaker move to Advisory? // Is this client eligible for the Advisory program? // Does the Varga household qualify for the managed program? // Can this client enroll given the program minimum? | Whether the client should move, or what it would cost. | Check only whether this household qualifies for the program |
| conversion_suitability_assess | evaluate | brokerage_transition | conversion_suitability | conversion.assess | Should Whitaker move to Advisory? | Finding which clients in a book should move. | Assess whether this household should move to the advisory program |
| conversion_discover | discover | brokerage_transition | conversion_candidates | conversion.discover | Who in my book should move to Advisory? | A single named or open household. | Find which clients in my book are candidates to move |
| fee_calculate | compute | fees | fee_estimate | fee.estimate | What would Whitaker pay in Advisory? | Comparing the program's cost with today's cost. | — |
| fee_compare | compare | fees | fee_comparison | fee.compare | How does Advisory compare with brokerage on cost? | Whether the household should move overall. | Compare only the cost of the program with today's cost |
| transition_plan | prepare | brokerage_transition | tax_efficient_transition | transition.prepare | Plan a transition with no more than $50K in realized gains // How can a prospect with large gains join the program without a big tax bill? // Can these holdings come over in kind, and what's the target portfolio? | Deciding whether to move; this plans a move already decided. | Plan how to move the assets tax-efficiently |
| proposal_prepare | prepare | brokerage_transition | proposal | proposal.prepare | Put together the Advisory proposal for Varga // A large prospect wants income and lower volatility; any suggestions for our draft allocation? | Submitting a proposal; planning the tax side of a move. | — |
| proposal_submit | act | brokerage_transition | submit | proposal.submit | Submit the approved transition proposal | Preparing or drafting a proposal. | — |
| product_search | retrieve | products | shelf_search | product.shelf_search | Find a low-cost large-cap ETF on the approved list // What could I add that behaves differently from stocks and bonds? // Which strategies cut volatility but keep paying income? | A side-by-side comparison of named products. | Find products that fit criteria |
| product_compare | compare | products | product_compare | product.compare | Compare these two SMA managers // Should this client use one vehicle or the other? Compare them. // Ladder or managed strategy for a large muni allocation? | Searching the shelf for options that fit criteria. | Compare specific products side by side |
| structured_terms_retrieve | retrieve | structured_products | terms | structured.terms_retrieve | What are the terms of this structured note? // Send me the term sheet for these notes. // How do growth notes work? | What a note pays at maturity. | — |
| procedure_lookup | troubleshoot_route | operations | procedure | ops.procedure_lookup | How do I enroll a client in this strategy? // What are the steps to open this account type? // What paperwork does this enrollment need? | A specific order that is stuck. | How a process or procedure works |
| contact_route | troubleshoot_route | operations | contact | ops.contact_route | Who on your team can speak to family office topics? // Can you connect me with the right specialist? // Who at the manager can answer my clients' questions? | Reporting a platform or data problem. | Find the right person to talk to |
| transfer_eligibility | evaluate | operations | transfer_eligibility | custody.transfer_eligibility | Can we receive and hold these positions from another firm? // Can we take in these positions from another firm? // Will these holdings transfer in from the outside account? | Whether a household qualifies for a program; how to move assets tax-efficiently. | — |
| crm_task_create | act | client_engagement | crm_task | crm.task_create | Create a follow-up task for the Kaplan household | A checklist to read; an alert that watches for a condition. | — |
| holding_screen | discover | portfolio | holding_screen | [holding.screen] | Find clients holding a given stock directly or through funds | A stuck order or anything else that is 'holding up'. | Who holds a given security |
| cash_options | prepare | liquidity | cash_options | liquidity.cash_options | What are sensible places to park a client's spare cash right now? // How do I balance yield and access for a large cash balance? // What does the CIO suggest for short-term cash? | Finding which clients across the book hold idle cash. | Options to put this household's cash to work |
| concentration_options | prepare | concentrated_positions | concentration_options | concentration.options | What can my client do about one stock that is most of their wealth? // Ways to hedge a big single-stock position? // How do we diversify a low-basis position without a huge tax bill? // A client holds a big appreciated stock elsewhere; how do we work around it? | Real estate or private business sales. | Options for a concentrated stock position |
| exposure_screen | discover | portfolio | exposure_screen | exposure.screen | Which households in my book are most exposed to energy? // Who in my book has the most duration? // Which clients are heavily exposed to technology stocks? // Who in my book gets hurt if bond yields climb? // Which of my clients are hit hardest by the sell-off? | The CIO's general view, with no link to my clients. | Which clients hold a given exposure |
| portfolio_review_explain | explain | portfolio | portfolio_review | portfolio.review | Walk me through the exposures in this account. // Is this portfolio too tilted to one region? // What stands out in this client's allocation? | Product options for cash; performance against a benchmark. | Review this portfolio's allocation and exposures |
| overlap_analyze | compute | portfolio | overlap | portfolio.overlap_analyze | How much do these two strategies hold in common? // Is there duplication between these managers? // Check the overlap between my client's ETF sleeve and the model. // Is all the international exposure coming from one of the two strategies? | Comparing fees or terms of products. | — |
| performance_reconcile | explain | portfolio | performance_reconciliation | portfolio.performance_reconcile | Why doesn't our return match the manager's report? // The client's statement shows a different return than the factsheet; why? // Explain the gap between reported and actual performance. // Why don't the performance numbers on this account line up? // Help me understand the mismatch in reported returns. | Explaining what drove returns. | Reconcile two performance figures that disagree |
| product_details | retrieve | products | product_details | product.details_retrieve | What are the fees and redemption terms on this fund? // Which share class would the client be getting? // What does this fund actually hold? | Searching for products or comparing several. | — |
| investor_eligibility | evaluate | products | investor_eligibility | product.eligibility_check | Can a trust account buy this private fund? // Does my client qualify to invest in this offering? // Is this investment open to an entity account? | Whether a household qualifies for the advisory program. | — |
| disclosures_retrieve | retrieve | compliance | disclosures | compliance.disclosures_retrieve | Which disclosures go with recommending this product? // What approvals do I need before showing this to the client? // What compliance language do I need for this recommendation? | Whether a client or product qualifies. | — |
| change_review | explain | portfolio | change_review | portfolio.change_review | What's different in this household since we last met? // Summarize changes in the account since the last review. // Anything new in this portfolio since last quarter? | A full meeting brief. | — |
| note_message | compose | structured_products | note_message | structured.compose | Give me talking points for reinvesting maturing notes. // Write a rationale for these new structured notes. // Help me explain why we picked these notes. | Messages about anything other than a structured note. | — |
| note_payout | compute | structured_products | payout | structured.payout_compute | What will this note pay at maturity? // Work out the final payment on the maturing note. // How much cash comes back when this note matures? | A note's terms before maturity. | — |
| note_practice_report | compute | structured_products | practice_report | structured.practice_report | How much did our team allocate to each note this year? // Rank our team's structured note volume against the firm. // Show our note allocations versus firm totals. | One client's note holdings. | — |
| issue_report | act | operations | issue_report | ops.issue_report | The website is showing wrong data for these notes; who fixes that? // Report a data problem on the platform. // Some figures on the site look broken; can you log it? | Finding a person to talk to. | Report a platform or data problem |
| resource_locate | retrieve | operations | resource | ops.locate_resource | Where can I find the research coverage list? // Is there a report that has all the alternatives data in one place? // Where do I look up the analysts' price targets? | Finding a person to talk to. | — |
| order_diagnose | troubleshoot_route | operations | order_diagnosis | ops.order_status_diagnose | Why hasn't this order gone through? // The enrollment is stuck pending approval; what's missing? // Will the approver being out delay this order? // The order is stuck and the button is disabled; why? // Our approver is away; will the order still go through? | General how-to questions about a process. | Find out why an order is stuck |
| activity_explain | explain | operations | activity_explain | account.activity_explain | Why was tax withheld from this distribution? // Explain this unexpected deduction on the payment. // Why is the client's payout smaller than the letter says? | Performance that looks wrong; an order that is stuck. | — |
| wash_sale_check | evaluate | tax_management | wash_sale | tax.wash_sale_assess | Would buying this trigger a wash sale? // Could dividend reinvestment elsewhere create a wash sale? // Is there wash sale risk if we harvest this loss? | Finding harvesting candidates across the book. | Check one trade for wash sale risk |
| wealth_planning | prepare | wealth_planning | wealth_strategies | [planning.wealth_strategies] | My prospect is selling a building; what tax strategies can we offer? // Can we help with lending against real estate? // What can we offer a client cashing out of a property? | Securities positions. | Planning around a property sale or lending |


Extra router text, where the skill's purpose is too broad:

| intent | what it does | mode or handler |
|---|---|---|
| conversion_suitability_assess | Assesses whether a household's brokerage accounts should move to the advisory program: eligibility, cost difference, constraints and alternatives. | — |
| eligibility_evaluate | Checks only whether a household qualifies for a program, with any conditions and missing information. | eligibility only |
| fee_compare | Compares the recurring cost of the program with today's cost on the same assets, with one-time costs shown separately. | fees only |
| conversion_discover | Finds which clients across the advisor's book are candidates to move to the advisory program. | opportunity_list |
| wealth_planning | Planning beyond the investment portfolio: property sales, lending, philanthropy, family office. | — |
| holding_screen | Finds clients who hold a security directly or through funds (look-through). | — |


Approved wording when planning beyond the portfolio isn't available: "I can't help with {topic} yet; that needs the firm's planning and lending specialists. I've logged the request. Would you like the right specialist contact?"

**Router details (slots).** Ask for a missing one only when it is required and the context can't fill it.

| slot | meaning | required | filled from |
|---|---|---|---|
| household | the client household | yes | client_in_focus |
| account_scope | which accounts | no | accounts_in_focus |
| program | the target program | no | advisory_program |
| book | the advisor's book | yes | advisor_id |
| criteria | what to screen for, in plain words | no | — |
| threshold | an amount to screen for | no | — |
| topic | the subject or market topic | yes | — |
| audience | the kind of client the explanation is for | no | — |
| position | the stock position | no | — |
| security | the security or ticker | no | — |
| products | the products or strategies | no | — |
| gain_budget | most realized gains the client accepts | no | — |
| prospect | the prospect or client | no | — |
| narrative | the recommendation being discussed | no | — |
| order | the order or request | no | — |


# Appendix C. Capabilities

Keywords that start with `^` are explained in section 6.7.

| id | name | action | domain | objective | posture | status | depends on | tools | inputs | outputs | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| research.current_view | CIO current view | retrieve | cio_research | current_view | read_only | ACTIVE | — | cio-research:search_research; cio-research:list_citations | topic | summary; citations | cio's current view; cio’s current view; cio view; cio themes; risks to watch; talking to clients about; house view |
| research.explain_view | Explain a CIO view | explain | cio_research | explain_view | read_only | DRAFT | research.current_view | cio-research:search_research; cio-research:list_citations | topic; audience | explanation; talking_points; citations | how should i explain; how do i explain; frame the case; what should i say when; what i should say; explain the cio |
| research.compare_sources | Compare research views | compare | cio_research | compare_sources | read_only | DRAFT | — | cio-research:search_research; cio-research:list_citations | topics | comparison; citations | what changed in cio; guidance since; research that compares; analysis that compares; shifted; view on equities vs |
| research.security_data | Security and issuer research | retrieve | securities | security_data | read_only | DRAFT | — | market-data:get_estimates; market-data:get_earnings; market-data:get_credit_data; market-data:get_short_interest; market-data:get_news | security | data; citations | earnings; estimate revisions; consensus; credit spread; ratings agencies; short interest; news drivers; transcript; this stock; this issuer; this holding |
| research.literature | Approved client-friendly literature | retrieve | cio_research | literature | read_only | DRAFT | — | cio-research:search_research; program-docs:search_documents | topics; audience | materials; citations | portfolio they are talking about; article; publication; report that publishes; research report |
| cio.impact_assess | Clients affected by a CIO view | evaluate | cio_research | impact | read_only | DRAFT | exposure.screen | cio-research:get_house_view; client-data:screen_exposures; analytics:exposure_breakdown; market-data:get_news | topic; book | affected_clients; evidence_refs | impact my client; impacted by today; impact my clients; mapped to client exposures; across my book; biggest portfolio risks |
| communication.compose | Client message | compose | client_engagement | client_message | draft_only | ACTIVE | — | composer:compose_draft; composer:validate_draft; cio-research:list_citations | household; topic | draft; disclosures; citations | draft; email; talking points; rewrite; simplify; script; voicemail; client note; paragraph; recap; client-friendly explanation; client-facing; write a |
| meeting.prepare | Meeting preparation brief | prepare | client_engagement | meeting_prep | read_only | ACTIVE | opportunity.explain | client-data:get_draft; client-data:get_household; client-data:get_opportunity_facts; cio-research:list_citations | household | brief; raise; mention; waiting_on; data_notes; questions | before the meeting; meeting book; standard sections; prep for; annual review |
| decision.readiness_brief | Decision prep brief | prepare | portfolio | readiness_brief | read_only | DRAFT | portfolio.review; eligibility.evaluate; compliance.disclosures_retrieve | client-data:get_household; advice-engine:check_eligibility; analytics:compute_metrics; compliance:get_disclosures | household; narrative | brief; options; trade_offs; evidence_refs | trade-offs; risks, benefits; decision summary; follow-up tasks; questions is the client likely; assumptions is this recommendation; rationale that can be stored; before presenting; recommendations make sense |
| portfolio.review | Portfolio review (scope-aware) | explain | portfolio | portfolio_review | read_only | DRAFT | — | client-data:get_household; analytics:compute_metrics; client-data:get_opportunity_facts | household; account_scope | findings; evidence_refs | exposure; rate sensitivity; duration exposure; concentration risk in this portfolio; international exposure; insight; underweight |
| portfolio.analytics_compute | Portfolio analytics | compute | portfolio | analytics | read_only | DRAFT | — | analytics:compute_metrics; analytics:correlation; analytics:model_history | household; account_scope | metrics; evidence_refs | correlation; back tested; back-tested; 1 yr, 3 yr; run an analysis; performance numbers |
| portfolio.performance_explain | Explain performance | explain | portfolio | performance | read_only | DRAFT | — | analytics:compute_metrics; client-data:get_opportunity_facts | household; period | explanation; evidence_refs | performance drivers; drove; impacted ytd performance; underperformance; lagged; performance outlier; ytd and since inception; performance commentary |
| portfolio.compare_scenario | What-if scenario | compute | portfolio | scenario | read_only | DRAFT | — | analytics:compare_scenarios; tax-engine:capital_gains | household; scenario | scenario_results; tax_impact | before-and-after; if we rebalance; reallocations; what if; trade-offs should i explain; sells half |
| opportunity.explain | Explain an opportunity | explain | opportunities | opportunity_explain | read_only | ACTIVE | — | client-data:get_opportunity_facts | household; rule | explanation; next_step; evidence_refs | why is; flagged; opportunity |
| book.triage | Morning book triage | prepare | opportunities | book_triage | read_only | ACTIVE | — | client-data:get_book; workflow:set_reminder | book | top_items; why_ranked | what should i work on; my book today; start my day; top items; next-best-actions; next best actions |
| monitoring.book_screen | Client list from criteria | discover | opportunities | client_list | read_only | ACTIVE | — | client-data:check_list_criteria; client-data:screen_book; workflow:get_list | book; criteria | matches; couldnt_check; left_out; reading; offered_actions | which clients; which of my clients; clients with; who has; idle cash; clients who; show me clients; clients above |
| list.save | Save a client list (nightly refresh) | monitor | opportunities | saved_list | proposes_effect | ACTIVE | monitoring.book_screen | workflow:save_list; workflow:get_list | book; criteria | saved_list_id | save this list; refresh nightly |
| monitor.subscription_manage | Alerts on conditions | monitor | opportunities | alert | proposes_effect | DRAFT | — | watch:subscribe; watch:list_subscriptions; watch:acknowledge | book; condition | subscription | alert me; notify me; let me know when; flag; proactively; widens beyond; rating changes; expense ratio changes; estimate revisions for top holdings |
| eligibility.evaluate | Program eligibility | evaluate | programs | eligibility | read_only | ACTIVE | — | advice-engine:check_eligibility; rules:evaluate_predicate; program-docs:search_documents | household; account_scope; program | verdict; conditions; missing_fields; rule_trace | ^can \|move,advisory,program,qualif,eligib,enroll in the; ^is it allowed; eligible; qualify; program minimum; allowed to |
| conversion.assess | Should brokerage accounts move to Advisory | evaluate | brokerage_transition | conversion_suitability | read_only | DRAFT | portfolio.review; eligibility.evaluate; fee.compare | client-data:get_household; advice-engine:check_eligibility; advice-engine:fee_estimate; program-docs:search_documents | household; account_scope; objectives | assessment_status; rationale; qualification; cost_comparison; constraints; alternatives; next_steps; evidence_refs | ^should ; worth exploring; reasons for and against; should they move; should we convert |
| conversion.discover | Who in my book should move to Advisory | discover | brokerage_transition | conversion_candidates | read_only | ACTIVE | — | client-data:get_book; client-data:get_opportunity_facts | book | candidates; evidence_refs | ^who in my book\|move,advisory,convert; who in my book should; which clients should move; candidates for advisory; should move to advisory |
| fee.estimate | Fee estimate | compute | fees | fee_estimate | read_only | ACTIVE | — | advice-engine:fee_estimate | household; account_scope; program | recurring_cost; one_time_cost; itemized | what would; pay; fee; cost |
| fee.compare | Fee comparison (like for like) | compare | fees | fee_comparison | read_only | DRAFT | fee.estimate | advice-engine:fee_estimate; advice-engine:compare_options | household; account_scope; program | current_cost; proposed_cost; difference; one_time_costs | compare fees; cost today; versus; brokerage vs advisory |
| transition.prepare | Tax-efficient transition plan | prepare | brokerage_transition | tax_efficient_transition | read_only | ACTIVE | eligibility.evaluate; portfolio.overlap_analyze | advice-engine:route_holdings; advice-engine:rank_strategies; advice-engine:transition_plan; tax-engine:capital_gains | household; account_scope; program; gain_budget | transition_scenario; realized_gains; retained_holdings; conditions | transition; without creating; without selling; capital gains; bulked over; in-kind; assets transfer; tax impact |
| proposal.prepare | Proposal draft | prepare | brokerage_transition | proposal | draft_only | DRAFT | transition.prepare; fee.estimate | advice-engine:draft_proposal; advice-engine:fee_estimate | household; program; transition_scenario | proposal_draft | build a proposal; proposal; prospect; initial thoughts |
| proposal.submit | Submit an approved proposal | act | brokerage_transition | submit | effect | DRAFT | proposal.prepare | workflow:validate_proposal; workflow:submit_proposal | proposal; confirmation | submission_status | submit; send the proposal |
| tax.harvest_screen | Harvesting candidates across the book | discover | tax_management | harvest_candidates | read_only | DRAFT | — | client-data:screen_book; tax-engine:harvest_candidates | book; threshold | candidates; couldnt_check | harvestable losses; harvest; tax loss |
| product.shelf_search | Find approved products | retrieve | products | shelf_search | read_only | DRAFT | — | product-shelf:search_shelf | criteria | products; eligibility_notes | what funds; approved ways; approved options; strategies fit; strategies help; available on platform; alternatives should i consider; product solution; passive income; not correlated; vehicle; strategies that offer; approved list |
| product.compare | Compare products | compare | products | product_compare | read_only | DRAFT | — | product-shelf:compare_products | products | comparison | compare;  vs ; versus; laddered; direct indexing; other indexes; etfs |
| product.compose | Product message | compose | products | product_message | draft_only | DRAFT | product.shelf_search | composer:compose_draft; product-shelf:get_product_terms | product; audience | draft; disclosures | explain the product to the client; product email |
| structured.terms_retrieve | Structured note terms | retrieve | structured_products | terms | read_only | DRAFT | — | product-shelf:get_product_terms | note | terms | maturity terms; term sheet; how do they work; what are they; growth notes; terms of this; terms for |
| structured.compose | Structured note message | compose | structured_products | note_message | draft_only | DRAFT | structured.terms_retrieve | composer:compose_draft | note; audience | draft; disclosures | maturing notes; reinvest into the following notes; rationale for each note |
| ops.procedure_lookup | Operations procedure | troubleshoot_route | operations | procedure | read_only | DRAFT | — | ops:lookup_procedure | topic | procedure | enroll; enrolling; steps to; manager fee; ahead of time; enrollment; would like to get into; how do they enroll; how do i open; open an account; paperwork |
| ops.contact_route | Who to contact | troubleshoot_route | operations | contact | read_only | DRAFT | — | ops:route_contact | topic | contact | rep's name; rep’s name; wholesaler; somebody on your team; speak to; contact |
| ops.locate_resource | Locate a resource | retrieve | operations | resource | read_only | DRAFT | — | ops:locate_resource | topic | location | where to find; list of stocks; price objectives; one stop shop |
| custody.transfer_eligibility | Can positions transfer in | evaluate | operations | transfer_eligibility | read_only | DRAFT | — | ops:lookup_procedure; rules:evaluate_predicate | positions | verdict; conditions | receive and hold; contra firm; move positions from |
| crm.task_create | Create a CRM task | act | client_engagement | crm_task | effect | DRAFT | — | crm:create_task; crm:get_client_meta | household; task | task_id | create a follow-up task; create a task; log a task |
| holding.screen | Clients holding a given security (direct or through funds) | discover | portfolio | holding_screen | read_only | GAP | — | — | book; security | clients | holding; holds; who holds; clients holding |
| document.extract | Facts from an advisor-supplied document | retrieve | operations | document_facts | read_only | GAP | — | extraction:extract_document | document | facts | attached; statement; letter says; document |
| exposure.screen | Find clients exposed to a market move | discover | portfolio | exposure_screen | read_only | DRAFT | — | client-data:screen_exposures; analytics:exposure_breakdown | book; exposure_criteria | impacted_clients; exposure_values; couldnt_check | exposed to; affected by; who is affected; which clients are exposed; rates moving higher; selloff; which households; who in my book has; heavily exposed; most exposure |
| liquidity.cash_options | Cash and liquidity options | prepare | liquidity | cash_options | read_only | DRAFT | research.current_view | cio-research:get_house_view; product-shelf:search_shelf; client-data:get_household | household; cash_amount; liquidity_needs | options; trade_offs; constraints; client_explanation; citations | cash and liquidity; go to cash; tiered liquidity; yield and liquidity; in cash; cash yields |
| concentration.options | Options for a concentrated position | prepare | concentrated_positions | concentration_options | read_only | DRAFT | portfolio.review | advice-engine:concentration_strategies; tax-engine:capital_gains; product-shelf:search_shelf; cio-research:get_house_view | household; position; tax_profile | options; tax_considerations; eligibility; trade_offs; client_rationale; citations | concentrated; diversify out; hedg; collar; prepaid forward; lock up; downside protection; unrealized gain; appreciated; held away |
| portfolio.overlap_analyze | Overlap between portfolios or strategies | compute | portfolio | overlap | read_only | DRAFT | — | analytics:holdings_overlap; analytics:exposure_breakdown | portfolios | overlap_summary; exposure_comparison; assumptions | overlap; blending; picked up in |
| portfolio.performance_reconcile | Explain why reported performance differs | explain | portfolio | performance_reconciliation | read_only | DRAFT | — | analytics:compute_metrics; client-data:get_activity; program-docs:search_documents | household; period | drivers; what_to_confirm; client_message | different numbers; performance reporting; sort out the performance; mechanics; statement |
| portfolio.change_review | What changed since the last review | explain | portfolio | change_review | read_only | DRAFT | — | analytics:compare_snapshots; client-data:get_household | household; period | material_changes; new_risks; opportunities | what changed since; since the last review; since our last |
| product.details_retrieve | Fund and strategy details | retrieve | products | product_details | read_only | DRAFT | — | product-shelf:get_fund_details; product-shelf:get_manager_commentary | product | fees; share_classes; liquidity_windows; top_holdings; manager_commentary; citations | incentive fee; class of shares; top 10 holdings; invested in one; buy in throughout; fund holds; software ecosystem; fees and redemption; redemption terms; fees on this fund |
| product.eligibility_check | Can this investor or entity buy this product | evaluate | products | investor_eligibility | read_only | DRAFT | — | product-shelf:check_investor_eligibility; rules:evaluate_predicate; client-data:get_household | household; product | verdict; required_items; restrictions; next_steps | possible with us; entity account; offshore; requests to invest; private market; buy this private fund; trust account buy; qualify to invest |
| account.activity_explain | Explain account activity: distributions and withholding | explain | operations | activity_explain | read_only | DRAFT | — | client-data:get_activity; program-docs:search_documents | household; transaction | explanation; remediation_steps; client_message | distributable; withholding; withheld; amount payable; w8ben; letter |
| ops.order_status_diagnose | Diagnose a stuck order or enrollment | troubleshoot_route | operations | order_diagnosis | read_only | DRAFT | — | ops:get_order_status; ops:lookup_procedure | order | root_cause; steps; escalation_path | submitted an order; order we submitted; grayed out; approving of the order; deadline is pushed; order stuck; gone through; stuck pending |
| ops.issue_report | Report a platform or data issue | act | operations | issue_report | proposes_effect | DRAFT | — | ops:log_issue; ops:route_contact | issue | issue_summary; evidence; routing | duplicate ticker; messing up; won't show; won’t show; data issue; wrong data; who fixes; look broken; data problem |
| structured.payout_compute | Calculate a note's maturity payout | compute | structured_products | payout | read_only | DRAFT | structured.terms_retrieve | structured:payout_calculate; product-shelf:get_product_terms; market-data:get_prices | note; calculation_date | payout; realized_return; inputs_used; citations | how much the client is receiving; maturing on; calculation date; reinvest; pay at maturity; payout; final payment; comes back when |
| structured.practice_report | Practice structured-note allocation report | compute | structured_products | practice_report | read_only | DRAFT | — | structured:issuance_history | practice; period | totals; rankings; assumptions | how much of each note; where do we rank; support of the structured-note platform |
| compliance.disclosures_retrieve | Required disclosures and approvals | retrieve | compliance | disclosures | read_only | DRAFT | — | compliance:get_disclosures; program-docs:search_documents | recommendation | disclosures; approvals; citations | disclosures; accompany this recommendation; compliance-friendly |
| tax.wash_sale_assess | Wash sale risk check | evaluate | tax_management | wash_sale | read_only | DRAFT | — | tax-engine:wash_sale_check; client-data:get_activity | household; security | verdict; drivers; what_to_confirm | wash sale; reinvests the dividends; reinvested dividends |
| planning.wealth_strategies | Wealth planning beyond the portfolio | prepare | wealth_planning | wealth_strategies | read_only | GAP | — | — | prospect | options | commercial property; dst; banking side; real estate lawyer |


# Appendix D. Registry tools

`maps to` is the MCP tool in Appendix E. `internal` means the app does it itself. `—` means no MCP tool exists yet, so say so in the trace.

| id | effect | level | description | maps to |
|---|---|---|---|---|
| client-data:get_household | read | L1 | Household summary, accounts, holdings and open opportunities for the pinned snapshot | client-data.get_household |
| client-data:get_book | read | L1 | The advisor's ranked book with live suppression applied | book.screen_book |
| client-data:get_opportunity_facts | read | L1 | Evidence (typed facts with versions), amount, reason and lifecycle for one opportunity | client-data.get_tax_lots |
| client-data:get_draft | read | L1 | Last night's checked draft for a household | workspace.get_work_record |
| client-data:check_list_criteria | read | L1 | Checks list criteria against the screenable field list; returns the plain-words reading; runs nothing | book.list_criteria |
| client-data:screen_book | read | L1 | Runs confirmed criteria over the advisor's entitled households | book.screen_book |
| advice-engine:check_eligibility | compute | L1 | Program eligibility: eligible, conditional, ineligible or needs review, with conditions | advice-engine.check_eligibility |
| advice-engine:route_holdings | compute | L1 | Route each holding for a transition (keep, move in kind, sell over time, exclude) | advice-engine.plan_transition |
| advice-engine:rank_strategies | compute | L1 | Rank available strategies by overlap, fit and tax now | advice-engine.strategy_options |
| advice-engine:compare_options | compute | L1 | Side-by-side comparison of strategies or options | advice-engine.compare_options |
| advice-engine:transition_plan | compute | L1 | Tax-aware transition plan within a gain budget, from detail lots | advice-engine.plan_transition |
| advice-engine:fee_estimate | compute | L1 | Itemized fee estimate: recurring and one-time, current vs proposed | advice-engine.fee_estimate |
| advice-engine:draft_proposal | draft | L1 | Draft proposal for advisor review (no submission) | advice-engine.prepare_proposal |
| rules:evaluate_predicate | compute | L1 | Rules & domain decision runtime: verdict, missing fields, rule trace | rules.evaluate_predicate |
| tax-engine:capital_gains | compute | L1 | Deterministic realized and unrealized gains by lot | analytics.estimate_tax_impact |
| tax-engine:harvest_candidates | compute | L1 | Loss lots eligible for harvesting, with wash-sale window | client-data.get_tax_lots |
| tax-engine:wash_sale_check | compute | L1 | Wash-sale check across the declared ownership scope | rules.evaluate_predicate |
| illustration:request_illustration | compute | L1 | Signed, methodology-versioned illustration artifact | analytics.rebalance_scenario |
| analytics:compute_metrics | compute | L1 | Portfolio analytics (allocation, exposure, performance attribution) | analytics.compute_metrics |
| analytics:compare_scenarios | compute | L1 | What-if scenario comparison on entitled holdings | analytics.rebalance_scenario |
| cio-research:search_research | read | L1 | Search approved, versioned CIO research | cio-research.search_research |
| cio-research:list_citations | read | L1 | Current citations by topic (freshness, audience, withdrawal checked) | cio-research.get_current_view |
| cio-research:get_house_view | read | L1 | Versioned house-view tilts by asset class | cio-research.get_allocation_table |
| program-docs:search_documents | read | L1 | Program brochures, agreements and disclosures | — |
| product-shelf:search_shelf | read | L1 | Approved offerings with eligibility predicates | product.search_shelf |
| product-shelf:compare_products | read | L1 | Compare approved products on fees, terms and vehicle | product.compare_products |
| product-shelf:get_product_terms | read | L1 | Terms and documents of one product or note | product.get_product |
| composer:compose_draft | draft | L1 | Fact-token constrained draft with disclosures | internal |
| composer:validate_draft | read | L1 | Assurance check: grounding, disclosures, banned wording | internal |
| watch:subscribe | write | L2 | Create a subscription (subscribe -> fire -> acknowledge) | workspace.create_watch |
| watch:list_subscriptions | read | L1 | The advisor's subscriptions and their last fire | workspace.get_work_record |
| watch:acknowledge | write | L2 | Acknowledge a fired alert | — |
| workflow:set_reminder | write | L2 | Create a reminder or hand-off task | — |
| workflow:create_work_items | write | L2 | Create work items for a set of households | — |
| workflow:save_list | write | L2 | Save an advisor list to refresh nightly | — |
| workflow:get_list | read | L1 | Latest run of a saved list, with joins and leaves | workspace.get_work_record |
| workflow:validate_proposal | read | L1 | Re-check a proposal against current state before submission | rules.check_preconditions |
| workflow:submit_proposal | write | L3 | Submit an approved proposal (single-use confirmation, idempotent) | — |
| crm:get_client_meta | read | L1 | CRM client and prospect details | client-data.get_client_profile |
| crm:create_task | write | L2 | Create a CRM task | — |
| crm:log_activity | write | L2 | Log a CRM activity | — |
| ops:lookup_procedure | read | L1 | Operations procedures and forms | operations.search_procedures |
| ops:route_contact | read | L1 | The right team or specialist for a question | directory.find_specialist |
| ops:locate_resource | read | L1 | Where to find a report, tool or resource | directory.find_resource |
| extraction:extract_document | read | L1 | Extract facts from an advisor-supplied document (trust ladder) | doc-extraction.extract_statement |
| market-data:get_estimates | read | L1 | Consensus estimates and revision history for a security | market-data.get_security_data |
| market-data:get_earnings | read | L1 | Earnings dates, results and call transcripts for a security | market-data.get_security_data |
| market-data:get_credit_data | read | L1 | Credit spreads and rating-agency actions for an issuer | market-data.get_credit_data |
| market-data:get_short_interest | read | L1 | Short interest history for a security | market-data.get_security_data |
| market-data:get_news | read | L1 | News items tagged to a security or market, with time and source | market-data.get_news |
| market-data:get_prices | read | L1 | Prices and index levels on given dates (closing or observation values) | market-data.get_market_summary |
| analytics:holdings_overlap | compute | L1 | Overlap between two portfolios or strategies, by security and weight | analytics.compute_overlap |
| analytics:exposure_breakdown | compute | L1 | Sector, region, style, duration and factor exposures for a portfolio | book.get_book_exposure |
| analytics:correlation | compute | L1 | Correlation and return statistics against chosen benchmarks and periods | analytics.compute_correlation |
| analytics:model_history | read | L1 | Published model portfolio history and back-tested track record, labelled hypothetical | performance.get_track_record |
| analytics:compare_snapshots | compute | L1 | What changed in a household between two snapshots | client-data.get_changes_since |
| client-data:get_activity | read | L1 | Account activity: trades, distributions, withholding and fees | client-data.get_activity |
| client-data:screen_exposures | read | L1 | Screen the advisor's book on household-level exposure metrics | book.get_book_exposure |
| product-shelf:get_fund_details | read | L1 | Fees, share classes, subscription windows, liquidity terms and top holdings of an approved fund | product.get_product |
| product-shelf:get_manager_commentary | read | L1 | Manager commentary and due diligence status | product.get_due_diligence_status |
| product-shelf:check_investor_eligibility | compute | L1 | Investor and entity eligibility for a product: accreditation, entity type, minimums, availability | product.check_product_eligibility |
| advice-engine:concentration_strategies | compute | L1 | Approved approaches for a concentrated position, with eligibility and tax considerations | advice-engine.strategy_options |
| compliance:get_disclosures | read | L1 | Required disclosures and approvals for a recommendation, product and client | rules.get_disclosures |
| structured:payout_calculate | compute | L1 | Maturity payout from the term sheet and observation values | structured-notes.get_maturity_payout |
| structured:issuance_history | read | L1 | Practice-level structured note allocation history and firm totals | structured-notes.get_practice_volume |
| ops:get_order_status | read | L1 | Status, approvals, profile checks and deadlines of a submitted order or enrollment | operations.get_order_status |
| ops:log_issue | write | L2 | Log a platform or data issue to support, with evidence (advisor confirms) | — |


# Appendix E. MCP tools

62 tools, 14 servers. The part before the dot is the server.

| id | effect | purpose | inputs | returns | pipeline |
|---|---|---|---|---|---|
| client-data.resolve_client | read | Find the household the advisor means (name, screen context) | hint, screen_context | household_id candidates (entitled only) | yes |
| client-data.get_household | read | Household summary: profile, accounts, cash, key metrics | household_id | household facts with fact_id and as_of | yes |
| client-data.get_client_profile | read | Risk profile, objectives, tax bracket, residency, qualification | household_id | profile facts | no |
| client-data.get_positions | read | Positions with classifications | household_id or account_ids, as_of | positions with asset class, sector, style, weight | yes |
| client-data.get_tax_lots | read | Lots, basis status and unrealized gains | account_ids, security_id? | lots with ST/LT gain, basis_status, wash-sale flag | yes |
| client-data.get_activity | read | Dividends, reinvestments, distributions, withholding, flows | account_ids, types, period | transactions and period totals | no |
| client-data.get_changes_since | read | What changed since a date or the last review | household_id, since | differences between two snapshots | no |
| book.list_criteria | read | Which screen fields, operators and units exist | none | criteria catalog | yes |
| book.screen_book | read | Households in the book matching typed criteria | advisor_id, criteria[] | matching households with the values that matched | yes |
| book.get_book_exposure | read | Who holds a security, sector, issuer or rate-sensitive assets | advisor_id, subject | households with exposure amounts | yes |
| analytics.compute_metrics | compute | Excess cash, concentration, drift vs targets, volatility, duration | household_id, metrics[] | metric values with inputs and rule versions | yes |
| analytics.compute_overlap | compute | Overlap between holdings and a model, fund or strategy | source, target | overlap %, shared holdings | no |
| analytics.compute_correlation | compute | Correlation of holdings or strategies to benchmarks | items, benchmarks, window | correlation values, window | no |
| analytics.estimate_tax_impact | compute | Gains and estimated tax for proposed sales | lots, proposed sales, rate assumptions | ST/LT gains, estimated tax, assumptions | no |
| analytics.rebalance_scenario | compute | Before and after allocation toward a target | household_id, target | allocation before/after, trades summary, gains | no |
| performance.get_performance | read | Returns vs benchmark for periods | account or household, periods | returns, benchmark, excess | no |
| performance.get_attribution | read | Sector and allocation effects | account, period | allocation and selection effects | no |
| performance.get_sleeve_performance | read | Per manager or sleeve YTD and since inception | account | sleeve returns | no |
| performance.get_track_record | read | Strategy or model history, labeled if hypothetical | strategy_id, periods | returns, risk, hypothetical flag | no |
| advice-engine.check_eligibility | compute | Program eligibility with conditions and costs | household_id, program | status, conditions, costs, rule version | yes |
| advice-engine.fee_estimate | compute | Current vs program cost | household_id, program | cost today, estimated cost, one-time cost | yes |
| advice-engine.compare_options | compute | Compare program or vehicle options for a household | household_id, options[] | difference per year, trade-offs | yes |
| advice-engine.plan_transition | compute | Phased transition within a gain budget | household_id, target, gain_budget | phased plan, gains per phase | no |
| advice-engine.strategy_options | compute | Hedge and diversification options for a position | position, objective, constraints | options with eligibility and constraints | no |
| advice-engine.prepare_proposal | draft | Draft proposal from approved inputs | household_id, target, selections | draft proposal (not submitted) | no |
| rules.evaluate_predicate | compute | Evaluate a versioned rule, a whole offering, a pair of offerings or the opportunity rules for a client. The server reads the facts itself | rule_id, facts | TRUE, FALSE or UNKNOWN per rule, the verdict per account, the facts used and the facts missing | yes |
| rules.get_policy_values | read | Thresholds such as concentration line and drift band | names[] | values with versions | yes |
| rules.get_disclosures | read | Disclosures for a product or recommendation type | product_id or type | disclosure text refs | no |
| rules.check_preconditions | compute | Approvals and checks needed before presenting | recommendation type, household_id | checklist with status | no |
| product.search_shelf | read | Approved products matching criteria | criteria (vehicle, asset class, objective, tax, minimum) | products with key terms | no |
| product.get_product | read | Terms, fees, share class, liquidity, holdings, fact card | product_id | product facts and document refs | no |
| product.compare_products | read | Side-by-side facts for products or vehicle types | product_ids or vehicle types | comparison facts | no |
| product.check_product_eligibility | compute | Investor, account and entity eligibility for a product | product_id, household or account | eligible or not, reasons | no |
| product.get_due_diligence_status | read | Rating, watch or hold and alternatives | product_id or manager_id | status, date, alternatives | no |
| cio-research.search_research | read | Ranked passages from approved CIO publications | query, filters (topic, type, date range, audience) | chunks with doc_id, version, page, published_at | no |
| cio-research.get_current_view | read | Latest approved view on a topic, with the passage that states it | topic | view passages from the newest non-superseded document | no |
| cio-research.list_publications | read | Publications in a period, newest first | since, types?, topics? | document metadata | no |
| cio-research.compare_views | read | Passages on a topic from two dates or documents | topic, from, to | paired passages for 'what changed' | no |
| cio-research.get_document | read | Metadata and outline of one publication | doc_id | title, version, sections, disclosures | no |
| cio-research.get_allocation_table | read | Model targets and tactical ranges as structured rows | model_id or risk_profile, as_of | rows: asset class, target, range, doc_id, page | no |
| market-data.get_market_summary | read | Today's index, sector and factor moves | date | moves and drivers | no |
| market-data.get_security_data | read | Reference plus estimates, next earnings, short interest | security_id, fields[] | values with as_of | no |
| market-data.get_credit_data | read | Spread history and rating actions | issuer or issue | spreads, rating changes | no |
| market-data.get_news | read | Headlines and drivers for a holding | security_id, date | news items | no |
| market-data.get_fund_metrics | read | Expense ratio, CEF premium/discount, external ratings | fund_id | fund metrics with history | no |
| market-data.get_transcript | read | Earnings call transcript for summarizing | security_id, quarter | transcript document | no |
| structured-notes.get_note_terms | read | Terms, dates and underlying | note_id | terms | no |
| structured-notes.get_maturity_payout | compute | Payout due at maturity per holding | note_id, account_ids | payout amounts, observed levels | no |
| structured-notes.list_maturities | read | Notes maturing in the book in a window | advisor_id, window | maturities with amounts | no |
| structured-notes.get_practice_volume | read | Team vs firm issuance and rank | team_id, period, notes? | volumes and rank | no |
| operations.get_order_status | read | Order status and blockers | order_id or account_id | status, blockers, deadlines | no |
| operations.get_approval_status | read | Approver, availability and pending approvals | order_id | approval chain | no |
| operations.search_procedures | read | Procedure answers with citations | query | procedure passages | no |
| operations.check_transfer_acceptance | read | Can the firm receive and hold these assets | assets[], account_id | per-asset acceptance and reasons | no |
| directory.find_specialist | read | Team and route for a topic | topic | specialist team, contact route | no |
| directory.find_product_contact | read | Product specialist desk | product_id | contact route | no |
| directory.find_resource | read | Where a report, list or portal lives | description | resource location | no |
| workspace.save_draft | draft | Save a draft email, note or rationale | type, content, household_id | draft id (never sent) | no |
| workspace.create_watch | effect | Set an alert after the advisor confirms | condition, scope | watch id | no |
| workspace.get_work_record | read | Prior answers, notes and drafts for a household | household_id | work records | no |
| doc-extraction.extract_statement | compute | Holdings and values from an uploaded statement | document_id | positions with confidence | no |
| doc-extraction.extract_letter | compute | Amounts and terms from an uploaded letter | document_id | fields with confidence | no |


# Appendix F. The rule pack

Pack id: `firm.tax-services.draft-1`. Status: `DRAFT_NOT_APPROVED_POLICY`. Expected counts after expanding the templates: **16 offerings, 100 rules, 7 combinations, 13 opportunity rules**.

A predicate reads `field OPERATOR value`. `any of [...]` and `all of [...]` separate parts with `;;`. Write each into JSON.

Some notes on the wording below: "Custom Managed" is a strategy type in the main program. `scope_key` for a carve-out is the matching list of holding ids: `scope.overlay_ineligible_investment_ids`, `scope.tet_missing_basis_ids`, `scope.individual_fixed_income_ids` and `scope.trust_income_cash_ids`.

## F.1 Offerings

| id | label | scope |
|---|---|---|
| advEnrollment | ADV enrollment | ADV |
| terOverlay | Tax Efficient Rebalancing (TER) | ADV |
| qlhOverlay | Quarterly Loss Harvesting (QLH) | ADV |
| dtlhOverlay | Dynamic Tax Loss Harvesting (DTLH) | ADV |
| transition | Tax Efficient Transition (TET) | ADV |
| directIndexing | Direct Indexing Style Manager Strategy | ADV |
| temSms | TEM Style Manager Strategy | ADV |
| digTer | Guided program TER | DIG; MGI_WITH_ADVISOR |
| digQlh | Guided program QLH | DIG; MGI_WITH_ADVISOR |
| digDtlh | Guided program DTLH | DIG; MGI_WITH_ADVISOR |
| alternatives | Alternatives | ADV |
| privateBanking | Private Banking | ADV |
| lending | Securities-Based Lending | ADV |
| trustEstate | Trust & Estate | ADV |
| insurance | Insurance / Annuity | ADV |
| charitable | Charitable / Gifting Overlay | ADV |


## F.2 The three tax overlays

One template. Repeat it for `terOverlay` (`{svc}` = TER), `qlhOverlay` (QLH) and `dtlhOverlay` (DTLH). That makes 30 rules.

| id | effect | class | predicate | message | source | kind |
|---|---|---|---|---|---|---|
| {offering}.adv | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment IN ["ADV_MANAGED", "ADV_CUSTOM_MANAGED"] | Select an ADV Managed or Custom Managed Strategy. | Program brochure p.25 — TEM Overlay Services | PDF_CLAUSE_PARAPHRASE |
| {offering}.approved_profile | NEEDS_REVIEW | MANAGER_ADJUDICATION | policy.offering_profile_verified EQ false | Obtain the offering-specific term sheet, approved strategy universe, minimums and applicable advisor qualification policy before confirming eligibility. | Program brochure p.42 — Program Minimums | IMPLEMENTATION_GUARD |
| {offering}.profile_requirements | REQUIREMENT | CLIENT_ELIGIBILITY | account.offering_profile_requirements_met EQ true | Meet all externally versioned offering/strategy requirements; do not substitute household AUM. | Program brochure p.42 — Program Minimums | PDF_CLAUSE_PARAPHRASE |
| {offering}.taxable | REQUIREMENT | CLIENT_ELIGIBILITY | account.tax_status EQ "TAXABLE" | TEM overlays are available only to taxable accounts. | Program brochure p.25 — Tax Efficient Management Overlay Services | PDF_CLAUSE_PARAPHRASE |
| {offering}.not_smc | REQUIREMENT | CLIENT_ELIGIBILITY | account.has_smc_strategy EQ false | program TEM overlays are unavailable for accounts invested in a SMC Style Manager Strategy. | Program brochure p.25 — Tax Efficient Management Overlay Services | PDF_CLAUSE_PARAPHRASE |
| {offering}.universe | REQUIREMENT | CLIENT_ELIGIBILITY | account.in_universe_{svc} EQ true | Resolve service-specific eligible investments from an approved dated strategy list. | Program brochure p.25 — Tax Efficient Management Overlay Services | PDF_CLAUSE_PARAPHRASE |
| {offering}.eligible_scope | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_overlay_ineligible_investments EQ true | Apply the overlay only to eligible investments; a Custom Managed account may contain investments outside its scope. | Program brochure p.25 — Tax Efficient Management Overlay Services | PDF_CLAUSE_PARAPHRASE |
| {offering}.wash_sale | DISCLOSURE | CLIENT_ELIGIBILITY | always | The service considers only this account. Monitor other accounts at the firm, held-away, spouse and relevant controlled-entity accounts for wash sales and straddles; tax benefits are not guaranteed. | Program brochure p.40 — Tax Matters: TEM risks; Program brochure p.41 — Tax Matters: TEM risks | PDF_CLAUSE_PARAPHRASE |
| {offering}.us_resident | REQUIREMENT | CLIENT_ELIGIBILITY | client.is_us_resident EQ true | Tax management offerings are only for US residents. | Guide to Tax Efficient Management Offerings p.5 | PDF_CLAUSE_ADDED |
| {offering}.domestic | REQUIREMENT | CLIENT_ELIGIBILITY | account.is_domestic EQ true | The account must be a domestic account. | {svc} Term Sheet p.1 | PDF_CLAUSE_ADDED |


## F.3 The guided program's overlays

Same idea for `digTer`, `digQlh` and `digDtlh`: 18 rules, plus one more for `digDtlh` only.

| id | effect | class | predicate | message | source | kind |
|---|---|---|---|---|---|---|
| {offering}.taxable | REQUIREMENT | CLIENT_ELIGIBILITY | account.tax_status EQ "TAXABLE" | TEM is intended for taxable accounts. | Guided program brochure p.2 — TEM eligibility and available services | PDF_CLAUSE_PARAPHRASE |
| {offering}.growth | REQUIREMENT | CLIENT_ELIGIBILITY | account.goal_type EQ "GROWTH_FOCUSED" | TEM is unavailable for an Income-Focused goal. | Guided program brochure p.2 — TEM eligibility and available services | PDF_CLAUSE_PARAPHRASE |
| {offering}.not_retirement | REQUIREMENT | CLIENT_ELIGIBILITY | account.is_retirement EQ false | TEM is unavailable for Retirement Accounts. | Guided program brochure p.2 — TEM eligibility and available services | PDF_CLAUSE_PARAPHRASE |
| {offering}.strategy | REQUIREMENT | CLIENT_ELIGIBILITY | account.available_tem_services CONTAINS "{svc}" | Use the service eligibility presented by the Program Website for the selected strategy. | Guided program brochure p.3 — TEM eligibility and available services | PDF_CLAUSE_PARAPHRASE |
| {offering}.full_terms | NEEDS_REVIEW | MANAGER_ADJUDICATION | policy.offering_profile_verified EQ false | Obtain the Guided program program brochure and applicable overlay term sheet; the overview alone is incomplete. | Guided program brochure p.3 — For additional information; Guided program brochure p.4 — Considerations | IMPLEMENTATION_GUARD |
| {offering}.disclosure | DISCLOSURE | CLIENT_ELIGIBILITY | always | Monitor all accounts for wash sales and straddles. Lower marginal tax rates may reduce the benefit; consult the tax/legal advisor. | Guided program brochure p.4 — Considerations before electing TEM Overlay Services | PDF_CLAUSE_PARAPHRASE |

**digDtlh only:**

| id | effect | class | predicate | message | source | kind |
|---|---|---|---|---|---|---|
| DIG.DTLH.cio | REQUIREMENT | CLIENT_ELIGIBILITY | target_strategy.is_eligible_cio_etf_strategy EQ true | DTLH is described for eligible CIO ETF strategies; membership is not proven by an ETF-only holdings test. | Guided program brochure p.3 — Dynamic Tax Loss Harvesting | PDF_CLAUSE_PARAPHRASE |


## F.4 Other offerings

The offering is named in the first column.

| offering | id | effect | class | predicate | message | source | kind |
|---|---|---|---|---|---|---|---|
| advEnrollment | ADV.agreement | REQUIREMENT | CLIENT_ELIGIBILITY | account.adv_agreement_executed EQ true | Enter into the ADV agreement. | Program brochure p.41 — Item 5: Client and Advisor Eligibility | PDF_CLAUSE_PARAPHRASE |
| advEnrollment | ADV.account_type | REQUIREMENT | CLIENT_ELIGIBILITY | account.adv_account_type_eligible EQ true | The account type must be eligible for ADV. | Program brochure p.41 — Item 5: Client and Advisor Eligibility | PDF_CLAUSE_PARAPHRASE |
| advEnrollment | ADV.separate | REQUIREMENT | CLIENT_ELIGIBILITY | account.separate_account_per_program_strategy EQ true | Use a separate account for each selected Program Strategy. | Program brochure p.41 — Item 5: Client and Advisor Eligibility | PDF_CLAUSE_PARAPHRASE |
| advEnrollment | ADV.strategy_requirements | REQUIREMENT | CLIENT_ELIGIBILITY | account.selected_strategy_requirements_met EQ true | Meet the selected strategy’s investor and investment minimum requirements. | Program brochure p.42 — Program Minimums | PDF_CLAUSE_PARAPHRASE |
| advEnrollment | ADV.fa_scope | REQUIREMENT | FA_SCOPE | any of [strategy.requires_qualified_advisor EQ false ;; fa.qualified_for_selected_strategy EQ true] | Qualification is required for designated strategy types/products; obtain the qualification policy. | Program brochure p.41 — Client and Advisor Eligibility | PDF_CLAUSE_PARAPHRASE |
| advEnrollment | ADV.smc_contract | REQUIREMENT | CLIENT_ELIGIBILITY | any of [account.has_smc_strategy EQ false ;; account.smc_manager_contract_executed EQ true] | SMC requires a separate manager/client contract. | Program brochure p.41 — Client and Advisor Eligibility | PDF_CLAUSE_PARAPHRASE |
| transition | transition.adv | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment IN ["ADV_MANAGED", "ADV_CUSTOM_MANAGED"] | Select an ADV Managed or Custom Managed Strategy. | TET term sheet p.1 — Service overview | PDF_CLAUSE_PARAPHRASE |
| transition | transition.approved_profile | NEEDS_REVIEW | MANAGER_ADJUDICATION | policy.offering_profile_verified EQ false | Obtain the offering-specific term sheet, approved strategy universe, minimums and applicable advisor qualification policy before confirming eligibility. | Program brochure p.42 — Program Minimums | IMPLEMENTATION_GUARD |
| transition | transition.profile_requirements | REQUIREMENT | CLIENT_ELIGIBILITY | account.offering_profile_requirements_met EQ true | Meet all externally versioned offering/strategy requirements; do not substitute household AUM. | Program brochure p.42 — Program Minimums | PDF_CLAUSE_PARAPHRASE |
| transition | TET.taxable | REQUIREMENT | CLIENT_ELIGIBILITY | account.tax_status EQ "TAXABLE" | TET requires a taxable account. | TET term sheet p.4 — Account Eligibility for the Service | PDF_CLAUSE_PARAPHRASE |
| transition | TET.domestic | REQUIREMENT | CLIENT_ELIGIBILITY | account.is_domestic EQ true | TET requires a domestic account; use the account master classification, not an inferred citizenship/residency proxy. | TET term sheet p.4 — Account Eligibility for the Service; Program brochure p.26 — Operation of the Account with TET | PDF_CLAUSE_PARAPHRASE |
| transition | TET.not_smc | REQUIREMENT | CLIENT_ELIGIBILITY | account.has_smc_strategy EQ false | TET is not available to an account invested in a SMC Style Manager Strategy. | Program brochure p.26 — Treatment of your Account with TET | PDF_CLAUSE_PARAPHRASE |
| transition | TET.not_direct_index | REQUIREMENT | CLIENT_ELIGIBILITY | target_strategy.is_direct_indexing EQ false | Direct Indexing target strategies are not covered by TET. | TET term sheet p.4 — Account Eligibility for the Service | PDF_CLAUSE_PARAPHRASE |
| transition | TET.universe | REQUIREMENT | CLIENT_ELIGIBILITY | account.in_universe_TET EQ true | Select a TET-eligible target investment strategy. | TET term sheet p.4 — Account Eligibility for the Service | PDF_CLAUSE_PARAPHRASE |
| transition | TET.minimum | REQUIREMENT | CLIENT_ELIGIBILITY | transition.strategy_minimum_met EQ true | Meet the target strategy investment minimum. | TET term sheet p.4 — Service Minimums | PDF_CLAUSE_PARAPHRASE |
| transition | TET.budget_minimum | REQUIREMENT | CLIENT_ELIGIBILITY | transition.budget_minimum_met EQ true | Resolve the firm’s transition budget minimum; no numeric minimum is supplied. | TET term sheet p.4 — Service Minimums | PDF_CLAUSE_PARAPHRASE |
| transition | TET.budget_selected | REQUIREMENT | CLIENT_ELIGIBILITY | transition.long_term_budget_selected EQ true | Select an annual net long-term capital gains transition budget. | TET term sheet p.3 — Setting your Annual Net Capital Gains Budget | PDF_CLAUSE_PARAPHRASE |
| transition | TET.scope.missing_basis | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_tet_missing_basis EQ true | Securities without cost basis at enrollment are outside TET eligibility. Do not make this an automatic whole-account rejection. | Program brochure p.26 — Treatment of Account Assets | PDF_CLAUSE_PARAPHRASE |
| transition | TET.scope.fixed_income | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_individual_fixed_income EQ true | Individual fixed-income assets, excluding mutual funds/ETFs, are outside transition methodology. In-kind transfer or other disposition requires a separate plan. | Program brochure p.26 — Treatment of Account Assets | PDF_CLAUSE_PARAPHRASE |
| transition | TET.scope.income_cash | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_trust_income_cash EQ true | For a Trust Management Account, exclude cash designated as income cash from TET consideration. | TET term sheet p.1 — Treatment of Account Assets | PDF_CLAUSE_PARAPHRASE |
| transition | TET.inaccurate_basis | NEEDS_REVIEW | MANAGER_ADJUDICATION | scope.has_inaccurate_cost_basis EQ true | Resolve inaccurate cost basis before relying on the transition analysis. | TET term sheet p.4 — Account Activity and Transactions | IMPLEMENTATION_GUARD_FROM_SOURCE_RISK |
| transition | TET.disclosure | DISCLOSURE | CLIENT_ELIGIBILITY | always | The annual budget is not an account-wide hard tax cap. Certain sales can exceed it and other activity is outside it. Transitioning, termination and DTLH replacement sales can create gains; tax savings are not guaranteed. | TET term sheet p.3 — Activity that can cause budget exceedance; TET term sheet p.4 — Excluded activity; TET term sheet p.5 — Risk of Loss and TEM services | PDF_CLAUSE_PARAPHRASE |
| directIndexing | directIndexing.adv | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment IN ["ADV_MANAGED", "ADV_CUSTOM_MANAGED"] | Select an ADV Managed or Custom Managed Strategy. | Program brochure p.10 — Types of Style Manager Strategies; Program brochure p.12 — Custom Managed Strategy | PDF_CLAUSE_PARAPHRASE |
| directIndexing | directIndexing.approved_profile | NEEDS_REVIEW | MANAGER_ADJUDICATION | policy.offering_profile_verified EQ false | Obtain the offering-specific term sheet, approved strategy universe, minimums and applicable advisor qualification policy before confirming eligibility. | Program brochure p.42 — Program Minimums | IMPLEMENTATION_GUARD |
| directIndexing | directIndexing.profile_requirements | REQUIREMENT | CLIENT_ELIGIBILITY | account.offering_profile_requirements_met EQ true | Meet all externally versioned offering/strategy requirements; do not substitute household AUM. | Program brochure p.42 — Program Minimums | PDF_CLAUSE_PARAPHRASE |
| directIndexing | directIndexing.roster | REQUIREMENT | CLIENT_ELIGIBILITY | target_strategy.in_approved_directIndexing_roster EQ true | The selected strategy must be in the approved manager/strategy catalog. | Program brochure p.9 — Managed Strategy; Program brochure p.10 — Types of Style Manager Strategies | PDF_CLAUSE_PARAPHRASE |
| directIndexing | directIndexing.restrictions | NEEDS_REVIEW | MANAGER_ADJUDICATION | target_strategy.restrictions_awaiting_manager_acceptance EQ true | The strategy manager must determine whether requested restrictions are reasonable. | Program brochure p.11 — Direct Indexing/TEM Style Manager Strategy | PDF_CLAUSE_PARAPHRASE |
| directIndexing | directIndexing.disclosure | DISCLOSURE | CLIENT_ELIGIBILITY | always | A manager-run Direct Indexing/TEM strategy is distinct from program TEM overlays and from tax-aware model strategies; tax benefits and replacement security performance are not guaranteed. | Program brochure p.11 — Types of Style Manager Strategies; Program brochure p.40 — TEM risks | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.adv | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment IN ["ADV_MANAGED", "ADV_CUSTOM_MANAGED"] | Select an ADV Managed or Custom Managed Strategy. | Program brochure p.10 — Types of Style Manager Strategies; Program brochure p.12 — Custom Managed Strategy | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.approved_profile | NEEDS_REVIEW | MANAGER_ADJUDICATION | policy.offering_profile_verified EQ false | Obtain the offering-specific term sheet, approved strategy universe, minimums and applicable advisor qualification policy before confirming eligibility. | Program brochure p.42 — Program Minimums | IMPLEMENTATION_GUARD |
| temSms | temSms.profile_requirements | REQUIREMENT | CLIENT_ELIGIBILITY | account.offering_profile_requirements_met EQ true | Meet all externally versioned offering/strategy requirements; do not substitute household AUM. | Program brochure p.42 — Program Minimums | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.roster | REQUIREMENT | CLIENT_ELIGIBILITY | target_strategy.in_approved_temSms_roster EQ true | The selected strategy must be in the approved manager/strategy catalog. | Program brochure p.9 — Managed Strategy; Program brochure p.10 — Types of Style Manager Strategies | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.restrictions | NEEDS_REVIEW | MANAGER_ADJUDICATION | target_strategy.restrictions_awaiting_manager_acceptance EQ true | The strategy manager must determine whether requested restrictions are reasonable. | Program brochure p.11 — Direct Indexing/TEM Style Manager Strategy | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.disclosure | DISCLOSURE | CLIENT_ELIGIBILITY | always | A manager-run Direct Indexing/TEM strategy is distinct from program TEM overlays and from tax-aware model strategies; tax benefits and replacement security performance are not guaranteed. | Program brochure p.11 — Types of Style Manager Strategies; Program brochure p.40 — TEM risks | PDF_CLAUSE_PARAPHRASE |
| temSms | temSms.us_resident | REQUIREMENT | CLIENT_ELIGIBILITY | client.is_us_resident EQ true | Tax management offerings are only for US residents. | Guide to Tax Efficient Management Offerings p.5 | PDF_CLAUSE_ADDED |
| temSms | temSms.not_custom | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment NE "ADV_CUSTOM_MANAGED" | TEM Style Manager Strategies aren't available in Custom Managed Strategies. | Guide to Tax Efficient Management Offerings p.5 | PDF_CLAUSE_ADDED |
| alternatives | ALT.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "alternatives" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| alternatives | ALT.req.qp | REQUIREMENT | CLIENT_ELIGIBILITY | client.qualified_purchaser EQ true | Alternatives require qualified-purchaser status. | House policy, not in the documents | HOUSE_POLICY |
| alternatives | ALT.req.capacity | REQUIREMENT | CLIENT_ELIGIBILITY | account.alt_capacity_pct GTE 0.0001 | Already at/above alternatives target — no sleeve capacity. | House policy, not in the documents | HOUSE_POLICY |
| alternatives | ALT.req.min | REQUIREMENT | CLIENT_ELIGIBILITY | account.advisory_value GTE 5000000 | Below the $5M alternatives relationship minimum. | House policy, not in the documents | HOUSE_POLICY |
| privateBanking | PB.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "privateBanking" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| privateBanking | PB.req.cash | REQUIREMENT | CLIENT_ELIGIBILITY | account.cash_value GTE 1000000 | Below the $1M deposit/liquidity threshold. | House policy, not in the documents | HOUSE_POLICY |
| lending | LEND.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "lending" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| lending | LEND.req.collateral | REQUIREMENT | CLIENT_ELIGIBILITY | account.pledgeable_marketable_value GTE 250000 | Insufficient marketable, pledgeable collateral. | House policy, not in the documents | HOUSE_POLICY |
| lending | LEND.review.lowbasis | NEEDS_REVIEW | MANAGER_ADJUDICATION | account.has_low_basis_position EQ true | Low-basis collateral — route to credit for advance-rate review. | House policy, not in the documents | HOUSE_POLICY |
| trustEstate | TE.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "trustEstate" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| trustEstate | TE.req.segment | REQUIREMENT | CLIENT_ELIGIBILITY | account.segment IN ["Private Wealth", "HNW"] | Offered to Private Wealth and HNW households. | House policy, not in the documents | HOUSE_POLICY |
| insurance | INS.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "insurance" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| insurance | INS.review.gap | NEEDS_REVIEW | MANAGER_ADJUDICATION | account.protection_gap EQ true | Potential protection/annuity gap — route to insurance specialist. | House policy, not in the documents | HOUSE_POLICY |
| charitable | CHAR.req.fa | REQUIREMENT | FA_SCOPE | fa.qualified_for_offering CONTAINS "charitable" | This offering is not in your current qualification scope. Contact your branch manager to request access. | House policy, not in the documents | HOUSE_POLICY |
| charitable | CH.req.gain | REQUIREMENT | CLIENT_ELIGIBILITY | account.has_low_basis_position EQ true | No appreciated low-basis position well-suited to charitable gifting. | House policy, not in the documents | HOUSE_POLICY |


## F.5 Combinations

| id | offerings | relation | message | source |
|---|---|---|---|---|
| COMP.TET.DTLH | transition; dtlhOverlay | INCOMPATIBLE_WITH | DTLH cannot be maintained or elected while TET is active. Route a service-change plan; do not auto-cancel or trade. | TET term sheet p.5 — Inclusion of TEM Overlay Services; Program brochure p.27 — Applying TEM to a TET Service-Enrolled Account |
| COMP.TET.TER | transition; terOverlay | SCOPE_CARVEOUT_WITHIN_COMPOSITION | TER applies to Investment Strategy Assets only; excludes Transition Assets. TER is default unless declined. | TET term sheet p.5 — Inclusion of TEM Overlay Services; Program brochure p.27 — Applying TEM to a TET Service-Enrolled Account |
| COMP.TET.QLH | transition; qlhOverlay | SCOPE_CARVEOUT_WITHIN_COMPOSITION | QLH may be elected on Investment Strategy Assets only; timing can interact with budget exhaustion. | TET term sheet p.5 — Inclusion of TEM Overlay Services; Program brochure p.27 — Applying TEM to a TET Service-Enrolled Account |
| COMP.DIG.HARVEST | digQlh; digDtlh | INCOMPATIBLE_WITH | Guided program presents either QLH or DTLH depending on strategy; this is not an ADV supersession rule. | Guided program brochure p.3 — Important note |
| COMP.DTLH.QLH | dtlhOverlay; qlhOverlay | SUPERSEDES | If both are applied to an eligible CIO ETF model, DTLH supersedes QLH. | Guide to Tax Efficient Management Offerings p.4 |
| COMP.TER.QLH | terOverlay; qlhOverlay | COMPATIBLE_WITH | It depends on the investments held. | Guide to Tax Efficient Management Offerings p.4 |
| COMP.TER.DTLH | terOverlay; dtlhOverlay | COMPATIBLE_WITH | It depends on the investments held. | Guide to Tax Efficient Management Offerings p.4 |


## F.6 Proposed, not active

Keep these beside the pack as findings. They are never used unless the rule owner agrees. `dca` isn't an offering yet, so a skill that mentions it shows as uncovered.

| finding | offering | id | effect | class | predicate | message | source |
|---|---|---|---|---|---|---|---|
| F4 | temSms | temSms.taxable | REQUIREMENT | CLIENT_ELIGIBILITY | account.tax_status EQ "TAXABLE" | Tax-deferred and tax-exempt accounts are ineligible. | Guide to Tax Efficient Management Offerings p.2 |
| F6 | terOverlay | terOverlay.scope.tem_sms | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_tem_sms_holdings EQ true | The overlay can't be applied to TEM Style Manager Strategies held in the account. | Guide to Tax Efficient Management Offerings p.4-5 |
| F6 | qlhOverlay | qlhOverlay.scope.tem_sms | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_tem_sms_holdings EQ true | The overlay can't be applied to TEM Style Manager Strategies held in the account. | Guide to Tax Efficient Management Offerings p.4-5 |
| F6 | dtlhOverlay | dtlhOverlay.scope.tem_sms | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_tem_sms_holdings EQ true | The overlay can't be applied to TEM Style Manager Strategies held in the account. | Guide to Tax Efficient Management Offerings p.4-5 |
| F6 | terOverlay | terOverlay.scope.fixed_income | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_individual_fixed_income EQ true | The overlay isn't applied to fixed income securities held in the account. | TER Term Sheet p.1 |
| F6 | qlhOverlay | qlhOverlay.scope.fixed_income | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_individual_fixed_income EQ true | The overlay isn't applied to fixed income securities held in the account. | QLH Term Sheet p.1 |
| F7 | dca | dca.adv | REQUIREMENT | CLIENT_ELIGIBILITY | account.program_enrollment IN ["ADV_MANAGED", "ADV_CUSTOM_MANAGED"] | The account must hold, or be moving to, a Managed or Custom Managed Strategy. | DCA Term Sheet p.1; Program brochure p.27 |
| F7 | dca | dca.strategy_minimum | REQUIREMENT | CLIENT_ELIGIBILITY | account.selected_strategy_requirements_met EQ true | Meet the strategy's investment minimum before enrolling. | DCA Term Sheet p.1; Program brochure p.27 |
| F7 | dca | dca.cash_minimum | REQUIREMENT | CLIENT_ELIGIBILITY | dca.cash_amount GTE 3000 | At least $3,000 in cash is needed to enroll. | DCA Term Sheet p.1 |
| F7 | dca | dca.cash_only | REQUIREMENT | CLIENT_ELIGIBILITY | dca.funded_with_cash_only EQ true | Only cash can fund it. Deposit products and money market funds must be sold first. | DCA Term Sheet p.1; Program brochure p.27 |
| F7 | dca | dca.max_length | REQUIREMENT | CLIENT_ELIGIBILITY | dca.months LTE 6 | The schedule can run for six months at most. | DCA Term Sheet p.1; Program brochure p.27 |
| F7 | dca | dca.scope.income_cash | SCOPE_CARVEOUT | CLIENT_ELIGIBILITY | scope.has_trust_income_cash EQ true | Leave out income cash in a Trust Management Account. | DCA Term Sheet p.4 |
| F7 | dca | dca.disclosure | DISCLOSURE | CLIENT_ELIGIBILITY | always | Cash waiting to be invested is charged the firm fee. The client could instead hold it in a brokerage account without that fee. The advisor has a financial incentive to recommend the service. It doesn't guarantee a profit or protect against loss. | DCA Term Sheet p.2-4 |
| F8 | temSms | temSms.fa_scope | REQUIREMENT | FA_SCOPE | fa.qualified_for_selected_strategy EQ true | Check the advisor is qualified to offer this strategy. | Guide to Tax Efficient Management Offerings p.3, p.5 |
| F8 | directIndexing | directIndexing.fa_scope | REQUIREMENT | FA_SCOPE | fa.qualified_for_selected_strategy EQ true | Check the advisor is qualified to offer this strategy. | Guide to Tax Efficient Management Offerings p.3, p.5 |

Proposed combinations:

| finding | id | offerings | relation | message |
|---|---|---|---|---|
| F7 | COMP.DCA.TER | dca; terOverlay | COMPATIBLE_WITH | TER is applied to the invested part of the account unless declined. |
| F7 | COMP.DCA.QLH | dca; qlhOverlay | COMPATIBLE_WITH | Allowed, but QLH may be less effective because of recurring purchases and wash sale rules. |
| F7 | COMP.DCA.DTLH | dca; dtlhOverlay | COMPATIBLE_WITH | Allowed, but DTLH may be less effective because of recurring purchases and wash sale rules. |


## F.7 Findings

Show these on the Rules page.

| id | type | finding | detail | source |
|---|---|---|---|---|
| F1 | FIXED | TEM Style Manager Strategies are allowed in Custom Managed accounts | Rule temSms.adv accepts ADV_CUSTOM_MANAGED. The guide says these strategies are not available there. An earlier version of the engine had this rule (SMS.req.not_custom). Now added. | Guide to Tax Efficient Management Offerings p.5 |
| F2 | FIXED | US residency isn't checked | Every tax management offering is limited to clients who are US residents, but no rule on TER, QLH, DTLH or TEM Style Manager Strategies says so. The earlier engine had it. Now added. | Guide to Tax Efficient Management Offerings p.5 |
| F3 | FIXED | Domestic account isn't checked for the overlays | Only TET has the check. All three term sheets say taxable, domestic accounts. Now added. | TER, QLH and DTLH Term Sheets p.1 |
| F4 | MISSING | TEM Style Manager Strategies aren't checked for a taxable account | The guide says tax-deferred and tax-exempt accounts are ineligible. | Guide to Tax Efficient Management Offerings p.2 |
| F5 | FIXED | Which overlay goes with which | Any pair without a rule goes to review, so ordinary combinations would all be sent to a person. The guide says DTLH supersedes QLH and that overlays can be combined. Now added. | Guide to Tax Efficient Management Offerings p.4 |
| F6 | MISSING | What the overlays skip isn't named | One general carve-out covers all of it. The documents name two: TEM Style Manager Strategies, and fixed income for TER and QLH. | Guide to Tax Efficient Management Offerings p.4-5; TER and QLH Term Sheets p.1 |
| F7 | MISSING | Dollar Cost Averaging has no rules | The service has its own term sheet and brochure section, but isn't one of the 16 offerings. | DCA Term Sheet; Program brochure p.27-28 |
| F8 | MISSING | Advisor qualification isn't checked for style manager strategies | The guide says some advisors can only offer designated strategies. The current pack checks this for ADV enrollment and six house offerings only. | Guide to Tax Efficient Management Offerings p.3, p.5 |
| F9 | UNCLEAR | Do the TEM Style Manager limits cover Direct Indexing? | The brochure treats Direct Indexing/TEM strategies as one group, and the guide's TEM list includes direct index strategies. The pack keeps them apart, with no taxable, residency or Custom Managed limit on Direct Indexing. | Program brochure p.10-11; Guide to Tax Efficient Management Offerings p.5 |
| F10 | UNCLEAR | How long short-term gains are deferred | The TER term sheet says up to 30 days. The guide and the brochure say 31 days or less. | TER Term Sheet p.2; Guide to Tax Efficient Management Offerings p.2; Program brochure p.25 |
| F11 | UNCLEAR | Minimums and approved strategy lists aren't in any document supplied | The brochure says the overlays have minimum amounts, but none of the documents gives a figure. TET's budget minimum isn't given either. | Program brochure p.42; TET Term Sheet p.4 |
| F12 | UNCLEAR | Two rule sets decide eligibility | The nightly pipeline has its own program checks (GL-01 onward) beside this pack. They treat missing cost basis differently: the pipeline makes the household conditional, while TET leaves only those holdings out. The verdict words differ too. | Opportunity walkthrough, Part 2; rule TET.scope.missing_basis |
| F13 | UNCLEAR | The $250,000 program minimum has no source here | The pipeline makes a household ineligible below $250,000 in brokerage. The brochure says there is generally no minimum to join the program, only for certain strategies and services. | Opportunity walkthrough (H003); Program brochure p.42 |


## F.8 Opportunity rules

Evaluated per household. A `policy:` value comes from the snapshot; `harvest_min` is in Appendix H.

| id | name | what it tests | predicate | evidence to show |
|---|---|---|---|---|
| concentration | Single-stock concentration | Largest single stock is more than 10% of assets, counting stock held through funds | household.top_exposure_share GT policy:concentration_line | share; held directly; held through funds; amount above the line |
| cash | Excess cash | Cash is more than 5 points over target and at least $250,000 isn't committed | all of [household.cash_points_over_target GT 5 ;; household.cash_excess_uncommitted GTE policy:idle_cash_min] | cash weight; target; amount not committed |
| drift | Allocation drift | An asset group is more than 5 points from target | household.max_group_drift GT policy:drift_line | largest drift; source of the target |
| maturing | Bonds and CDs maturing | At least $100,000 matures within 182 days | household.maturing_amount GTE 100000 | amount; first maturity date |
| downgrades | Downgraded holdings | Holdings were downgraded in the last 90 days | household.downgraded_value GT 0 | amount; holdings |
| behind | Behind benchmark | Return trails the benchmark by more than 1.5 points | household.points_behind_benchmark GT 1.5 | return; benchmark |
| harvest | Tax-loss harvesting | At least $250,000 of harvestable losses in taxable accounts | household.harvestable_losses GTE policy:harvest_min | loss; lots left out by the wash sale window |
| gains | Large embedded gains | Embedded gains are more than 20% of assets | household.embedded_gains_share GT 0.2 | embedded gains |
| no_basis | Missing cost basis | Any holding has no cost basis | household.has_missing_basis EQ true | value without cost basis |
| meeting | Upcoming meeting | A meeting is scheduled within 14 days | household.next_meeting_days LTE policy:meeting_window_days | days to the meeting |
| house_view | Off the house view | Allocation is more than 8 points from the CIO house view | household.cio_misalignment_pts GT policy:cio_pts_line | distance |
| programs | Program opportunities | Meets the minimums for at least 5 programs not yet used | household.programs_available GTE 5 | number of programs |
| advisory | Brokerage to Advisory program | At least $250,000 in brokerage, and drift, concentration, cash, downgrade or harvest flagged or commissions of at least 0.40% | all of [household.brokerage_value GTE 250000 ;; any of [household.max_group_drift GT policy:drift_line ;; household.top_exposure_share GT policy:concentration_line ;; household.cash_flagged EQ true ;; household.commission_ratio GTE 0.004 ;; household.downgraded_value GT 0 ;; household.harvest_flagged EQ true]] | brokerage assets; commission ratio; eligibility |


The wording in *what it tests* quotes the simulated release. When the snapshot carries another policy value, the snapshot's value decides.

# Appendix G. Snapshots

All made up.

## G.1 `fx-core-v1` and `fx-stale-v1`

Source `FIXTURE`. `fx-stale-v1` holds the same clients with `stale = 1`. Policy: `concentration_line` 0.2, `idle_cash_min` 100000, `drift_line` 0.05, `cio_pts_line` 10, `meeting_window_days` 90. Programs: P01 "Managed portfolio program", P02 "Unified account program". Account ids are the household id, B or A for the type, and its number, such as `H-WHI-B1`. Lots add `-L1`.

| id | name | advisor | accounts | uncommitted cash | top exposure | unclassified | drift | points off view | meeting known | days to meeting |
|---|---|---|---|---|---|---|---|---|---|---|
| H-WHI | Whitaker | A01 | brokerage 1200000; advisory 400000 | 240000 | 0.31 | 0.0 | 0.09 | 12 | 1 | — |
| H-VAR | Varga | A01 | brokerage 900000 | 50000 | 0.28 | 0.0 | 0.04 | 4 | 1 | 30 |
| H-OKA | Okafor | A01 | brokerage 650000 | 0 | 0.12 | 0.0 | 0.07 | 15 | 0 | — |
| H-LIN | Lindqvist | A01 | brokerage 90000 | 20000 | 0.15 | 0.0 | 0.03 | 6 | 1 | 12 |
| H-MOR | Moreau | A01 | brokerage 1100000; advisory 2000000 | 0 | 0.08 | 0.0 | 0.02 | 3 | 1 | 10 |
| H-CAS | Castellanos | A01 | brokerage 700000 | 300000 | 0.22 | 0.12 | 0.06 | — | 1 | — |
| H-BRE | Brennan | A01 | brokerage 1400000 | 80000 | 0.25 | 0.0 | 0.05 | 9 | 1 | 45 |
| H-PAT | Patel | A02 | brokerage 500000 | 150000 | 0.21 | 0.0 | 0.04 | 14 | 1 | — |
| H-NAK | Nakamura | A01 | brokerage 300000; advisory 300000 | 210000 | 0.05 | 0.0 | 0.08 | 11 | 1 | 5 |


| household | lots (account number, security, value, cost) | qualification (program, status, conditions, missing, cost today, program cost, one-time) |
|---|---|---|
| H-WHI | 1, NORV, 380000, none; 1, BALX, 200000, 150000 | P01, conditional, Cost basis missing: obtain basis before the transition plan, nothing missing, 9800, 14200, 1500 |
| H-VAR | 1, KEMT, 252000, 180000 | P01, eligible, no conditions, nothing missing, 12000, 8100, 900 |
| H-OKA | 1, RIVA, 78000, 60000 | P01, unknown, no conditions, risk_profile, 5200, None, None |
| H-LIN | 1, OMNI, 13500, 9000 | P01, ineligible, Below the program minimum, nothing missing, 600, None, None |
| H-MOR | 1, TALO, 88000, 70000 | P01, eligible, no conditions, nothing missing, 4000, 6500, 0 |
| H-CAS | 1, VERD, 154000, 120000 | P01, eligible, no conditions, nothing missing, 7000, 6300, 700 |
| H-BRE | 1, QUAN, 350000, 300000 | P01, eligible, no conditions, nothing missing, 15000, 11800, 1200; P02, eligible, no conditions, nothing missing, 15000, 12600, 800 |
| H-PAT | 1, HALO, 105000, 90000 | P01, eligible, no conditions, nothing missing, 6000, 5200, 500 |
| H-NAK | 1, SOLA, 15000, 11000 | P01, conditional, Insider or restricted stock: sales need pre-clearance, nothing missing, 3100, 4400, 400 |


Rule facts in `fx-core-v1`: account `H-MOR-A2` passes QLH; `H-NAK-A2` fails on tax status; `H-WHI-A2` is mostly unknown.

| account | field | value |
|---|---|---|
| H-MOR-A2 | client.is_us_resident | true |
| H-MOR-A2 | account.is_domestic | true |
| H-MOR-A2 | account.program_enrollment | "ADV_CUSTOM_MANAGED" |
| H-MOR-A2 | account.tax_status | "TAXABLE" |
| H-MOR-A2 | account.has_smc_strategy | false |
| H-MOR-A2 | account.in_universe_QLH | true |
| H-MOR-A2 | account.offering_profile_requirements_met@qlhOverlay | true |
| H-MOR-A2 | policy.offering_profile_verified@qlhOverlay | true |
| H-MOR-A2 | scope.has_overlay_ineligible_investments | false |
| H-NAK-A2 | account.program_enrollment | "ADV_MANAGED" |
| H-NAK-A2 | account.tax_status | "TAX_DEFERRED" |
| H-WHI-A2 | account.tax_status | "TAXABLE" |


## G.2 `pl-sim`: the simulated pipeline

Source `PIPELINE`, as of 2026-11-27, not stale. Policy: `concentration_line` 0.1, `idle_cash_min` 250000, `drift_line` 0.05, `cio_pts_line` 8, `meeting_window_days` 14. Every household has one program: P01 "Advisory program (core)".

| id | name | advisor | aum | brokerage | uncommitted cash | top exposure | unclassified | drift | points off view | days to meeting |
|---|---|---|---|---|---|---|---|---|---|---|
| H001 | Abbott | A100 | 3538250 | 3538250 | 343087.5 | 0.236558 | 0.000565251 | 0.0969653 | 9.74535 | 11 |
| H002 | Bellamy | A100 | 6060000 | 2060000 | 18200 | 0.132013 | 0 | 0.0272277 | 5.72277 | 7 |
| H003 | Carrow | A200 | 1548000 | 180000 | 0 | 0.0162791 | 0 | 0.0559432 | 3.59432 | none |
| H004 | Danvers | A100 | 2000000 | 800000 | 10000 | 0.25486 | 0 | 0.03 | 4.2 | none |
| H005 | Ellison | A200 | 1650000 | 700000 | 500 | 0.242424 | 0 | 0.0878788 | 11.7879 | none |
| H006 | Faraday | A200 | 1338000 | 0 | 0 | 0.0251121 | 0 | 0.10441 | 8.44096 | none |
| H007 | Gallo | A300 | 400000 | 400000 | none | 0.063 | 0 | none | none | none |
| H008 | Hart | A300 | 612000 | 612000 | 29400 | 0.490196 | 0 | 0.351961 | 42 | none |
| H009 | Ingram | A200 | 1040000 | 1040000 | 0 | 0.00807692 | 0 | 0.380769 | 37.0769 | none |
| H010 | Joubert | A300 | 1600000 | 1600000 | 52000 | 0.0525 | 0 | 0.2375 | 29 | 5 |
| H011 | Kessler | A100 | 2002440 | 0 | 79878 | 0.120554 | 0 | 0.36011 | 42 | none |
| H012 | Lam | A200 | 1100000 | 1100000 | 45000 | 0.727273 | 0 | 0.177273 | 23.8182 | 49 |
| H013 | Mercer | A300 | 1000000 | 1000000 | 0 | 0.3 | 0 | 0.41 | 44 | none |


Every household has `meeting_known = 1`.

| household | status | conditions | cost today | program cost |
|---|---|---|---|---|
| H001 | conditional | Cost basis missing: obtain basis before the transition plan | 12580 | 39151.63 |
| H002 | conditional | Insider or restricted stock: sales need pre-clearance | 11600 | 19570 |
| H003 | ineligible | Not eligible under the program rules | none | none |
| H004 | eligible | — | 935 | 9200 |
| H005 | conditional | More than 50% in one stock: specialist review before any program move | 0 | 8198.48 |
| H006 | ineligible | Not eligible under the program rules | none | none |
| H007 | unknown | A current risk profile is required | 2644 | 5000 |
| H008 | unknown | Cost basis missing: obtain basis before the transition plan | 100.8 | 7650 |
| H009 | eligible | — | 198 | 12920 |
| H010 | eligible | — | 2720 | 18800 |
| H011 | ineligible | Not eligible under the program rules | none | none |
| H012 | conditional | More than 50% in one stock: specialist review before any program move | 1300 | 13550 |
| H013 | eligible | — | 290 | 12500 |


Lots are `id, security, value, cost`. A cost of `none` means missing basis.

| account | household | type | market value | lots |
|---|---|---|---|---|
| ACCT-1001 | H001 | brokerage | 2247250 | L-1001-01, S-NORV, 510000, 90000; L-1001-02, S-NORV, 306000, 252000; L-1001-03, S-HALD, 120000, 156000; L-1001-04, GRWF, 240000, 192000; L-1001-05, BMIF, 120000, none; L-1001-06, BMIF, 180000, 105000; L-1001-07, MUN27, 149250, 152000; L-1001-08, CD26, 100000, 100000; L-1001-09, XYZOLD, 2000, 6000 |
| ACCT-1002 | H001 | brokerage | 1291000 | L-1002-01, CBE, 600000, 630000; L-1002-02, INTL, 400000, 360000; L-1002-03, TSY30, 291000, 300000 |
| ACCT-2001 | H002 | brokerage | 2060000 | L-2001-01, S-CORV, 800000, 300000; L-2001-02, S-NORV, 510000, 660000; L-2001-03, GRWF, 600000, 750000 |
| ACCT-2002 | H002 | advisory | 4000000 | L-2002-01, BMIF, 1800000, 1350000; L-2002-02, INTL, 1000000, 1040000; L-2002-03, CBE, 900000, 909000; L-2002-04, PRE, 250000, 250000 |
| ACCT-3001 | H003 | advisory | 1368000 | L-3001-01, CBE, 500000, 490000; L-3001-02, TSY30, 388000, 395000; L-3001-03, BMIF, 360000, 300000 |
| ACCT-3002 | H003 | brokerage | 180000 | L-3002-01, CD26, 50000, 50000; L-3002-02, INTL, 100000, 80000 |
| ACCT-4001 | H004 | advisory | 1200000 | L-4001-01, S-VALT, 500000, 150000; L-4001-02, BMIF, 324000, 250000; L-4001-03, PRE, 40000, 40000; L-4001-04, CBE, 336000, 330000 |
| ACCT-4002 | H004 | brokerage | 800000 | L-4002-01, INTL, 300000, 290000; L-4002-02, CBE, 390000, 395000 |
| ACCT-5001 | H005 | brokerage | 700000 | L-5001-01, S-ORIN, 400000, 800000; L-5001-02, S-PELL, 300000, 600000 |
| ACCT-5002 | H005 | advisory | 950000 | L-5002-01, BMIF, 600000, 500000; L-5002-02, CBE, 300000, 290000 |
| ACCT-6001 | H006 | advisory | 658000 | L-6001-01, CORP29, 408000, 400000; L-6001-02, INTL, 200000, 180000 |
| ACCT-6002 | H006 | advisory | 680000 | L-6002-01, BMIF, 480000, 400000; L-6002-02, CBE, 200000, 200000 |
| ACCT-7001 | H007 | brokerage | 400000 | L-7001-01, BMIF, 360000, 300000 |
| ACCT-8001 | H008 | brokerage | 612000 | L-8001-01, S-PELL, 240000, 200000; L-8001-02, BMIF, 252000, 200000 |
| ACCT-9001 | H009 | brokerage | 1040000 | L-9001-01, CD26, 120000, 120000; L-9001-02, CBE, 300000, 310000; L-9001-03, BMIF, 120000, 90000 |
| ACCT-10001 | H010 | brokerage | 1600000 | L-10001-01, BMIF, 1200000, 900000; L-10001-02, INTL, 300000, 250000 |
| ACCT-11001 | H011 | advisory | 2002440 | L-11001-01, S-NORV, 122400, 100000; L-11001-02, BMIF, 1700040, 1500000 |
| ACCT-12001 | H012 | brokerage | 1100000 | L-12001-01, S-VALT, 800000, 200000; L-12001-02, CBE, 200000, 205000 |
| ACCT-13001 | H013 | brokerage | 1000000 | L-13001-01, S-ORIN, 300000, 520000; L-13001-02, S-PELL, 45000, 52500; L-13001-03, S-PELL, 15000, 13500; L-13001-04, BMIF, 600000, 500000 |


# Appendix H. Assumed facts for `pl-sim`

Write them to `data/assumed_facts/pl-sim.csv`, one row per subject and field. The *usual value* applies to every subject except the ones listed. *Rows* says how many subjects have the fact. Seven rows means advisory accounts only: ACCT-2002, 3001, 4001, 5002, 6001, 6002 and 11001. Where fewer than all subjects have a fact, leave the rest out: they stay unknown.

| subject | field | usual value | exceptions | basis | rows |
|---|---|---|---|---|---|
| account | account.tax_status | "TAXABLE" | ACCT-1002 = "TAX_DEFERRED"; ACCT-5001 = "TAX_DEFERRED"; ACCT-6001 = "TAX_DEFERRED" | document, calculated, assumed | 19 |
| account | account.is_retirement | false | ACCT-1002 = true; ACCT-5001 = true; ACCT-6001 = true | document, calculated, assumed | 19 |
| account | account.adv_agreement_executed | false | ACCT-2002 = true; ACCT-3001 = true; ACCT-4001 = true; ACCT-5002 = true; ACCT-6001 = true; ACCT-6002 = true; ACCT-11001 = true | assumed | 19 |
| account | account.adv_account_type_eligible | true | — | assumed | 19 |
| account | account.separate_account_per_program_strategy | true | — | assumed | 19 |
| account | account.selected_strategy_requirements_met | true | ACCT-3002 = false | assumed | 19 |
| account | strategy.requires_qualified_advisor | false | ACCT-5002 = true | assumed | 19 |
| account | account.has_smc_strategy | false | ACCT-5002 = true | assumed | 19 |
| account | account.is_domestic | true | ACCT-11001 = false | assumed | 19 |
| account | scope.has_individual_fixed_income | false | ACCT-1001 = true; ACCT-1002 = true; ACCT-3001 = true; ACCT-3002 = true; ACCT-6001 = true; ACCT-9001 = true | calculated | 19 |
| account | scope.individual_fixed_income_ids | — | ACCT-1001 = ["L-1001-07", "L-1001-08"]; ACCT-1002 = ["L-1002-03"]; ACCT-2001 = []; ACCT-2002 = []; ACCT-3001 = ["L-3001-02"]; ACCT-3002 = ["L-3002-01"]; ACCT-4001 = []; ACCT-4002 = []; ACCT-5001 = []; ACCT-5002 = []; ACCT-6001 = ["L-6001-01"]; ACCT-6002 = []; ACCT-7001 = []; ACCT-8001 = []; ACCT-9001 = ["L-9001-01"]; ACCT-10001 = []; ACCT-11001 = []; ACCT-12001 = []; ACCT-13001 = [] | calculated | 19 |
| account | scope.has_overlay_ineligible_investments | false | ACCT-1001 = true; ACCT-1002 = true; ACCT-2002 = true; ACCT-3001 = true; ACCT-3002 = true; ACCT-4001 = true; ACCT-6001 = true; ACCT-9001 = true | calculated | 19 |
| account | scope.overlay_ineligible_investment_ids | — | ACCT-1001 = ["L-1001-07", "L-1001-08"]; ACCT-1002 = ["L-1002-03"]; ACCT-2001 = []; ACCT-2002 = ["L-2002-04"]; ACCT-3001 = ["L-3001-02"]; ACCT-3002 = ["L-3002-01"]; ACCT-4001 = ["L-4001-03"]; ACCT-4002 = []; ACCT-5001 = []; ACCT-5002 = []; ACCT-6001 = ["L-6001-01"]; ACCT-6002 = []; ACCT-7001 = []; ACCT-8001 = []; ACCT-9001 = ["L-9001-01"]; ACCT-10001 = []; ACCT-11001 = []; ACCT-12001 = []; ACCT-13001 = [] | calculated | 19 |
| account | scope.has_inaccurate_cost_basis | false | ACCT-8001 = true | document | 19 |
| account | scope.has_trust_income_cash | false | — | assumed | 19 |
| account | account.has_low_basis_position | false | ACCT-1001 = true; ACCT-2001 = true; ACCT-4001 = true; ACCT-12001 = true | assumed | 19 |
| account | account.cash_value | — | ACCT-1001 = 520000.0; ACCT-1002 = 0.0; ACCT-2001 = 150000.0; ACCT-2002 = 50000.0; ACCT-3001 = 120000.0; ACCT-3002 = 30000.0; ACCT-4001 = 0.0; ACCT-4002 = 110000.0; ACCT-5001 = 0.0; ACCT-5002 = 50000.0; ACCT-6001 = 50000.0; ACCT-6002 = 0.0; ACCT-7001 = 40000.0; ACCT-9001 = 500000.0; ACCT-10001 = 100000.0; ACCT-11001 = 180000.0; ACCT-12001 = 100000.0; ACCT-13001 = 40000.0 | calculated | 18 |
| account | account.pledgeable_marketable_value | — | ACCT-1001 = 1725250.0; ACCT-1002 = 0; ACCT-2001 = 1910000.0; ACCT-2002 = 3700000.0; ACCT-3001 = 1248000.0; ACCT-3002 = 150000.0; ACCT-4001 = 1160000.0; ACCT-4002 = 690000.0; ACCT-5001 = 0; ACCT-5002 = 900000.0; ACCT-6001 = 0; ACCT-6002 = 680000.0; ACCT-7001 = 360000.0; ACCT-8001 = 492000.0; ACCT-9001 = 540000.0; ACCT-10001 = 1500000.0; ACCT-11001 = 1822440.0; ACCT-12001 = 1000000.0; ACCT-13001 = 960000.0 | calculated, assumed | 19 |
| account | account.goal_type | "GROWTH_FOCUSED" | — | assumed | 19 |
| account | account.available_tem_services | [] | — | assumed | 19 |
| account | target_strategy.is_eligible_cio_etf_strategy | false | — | assumed | 19 |
| account | target_strategy.in_approved_directIndexing_roster | false | — | assumed | 19 |
| account | target_strategy.in_approved_temSms_roster | false | — | assumed | 19 |
| account | target_strategy.restrictions_awaiting_manager_acceptance | false | — | assumed | 19 |
| account | policy.offering_profile_verified@terOverlay | true | — | assumed | 19 |
| account | policy.offering_profile_verified@qlhOverlay | true | — | assumed | 19 |
| account | policy.offering_profile_verified@dtlhOverlay | true | — | assumed | 19 |
| account | policy.offering_profile_verified@transition | true | — | assumed | 19 |
| account | account.program_enrollment | "ADV_MANAGED" | ACCT-4001 = "ADV_CUSTOM_MANAGED"; ACCT-6002 = "ADV_CUSTOM_MANAGED" | assumed | 7 |
| account | account.offering_profile_requirements_met | true | ACCT-6002 = false | assumed | 7 |
| account | account.in_universe_TER | true | ACCT-6002 = false | assumed | 7 |
| account | account.in_universe_QLH | false | ACCT-2002 = true; ACCT-4001 = true; ACCT-11001 = true | assumed | 7 |
| account | account.in_universe_DTLH | false | — | calculated | 7 |
| account | account.in_universe_TET | false | ACCT-2002 = true; ACCT-3001 = true; ACCT-4001 = true | assumed | 7 |
| account | target_strategy.is_direct_indexing | false | — | assumed | 7 |
| account | transition.strategy_minimum_met | true | — | assumed | 7 |
| account | transition.budget_minimum_met | true | — | assumed | 7 |
| account | transition.long_term_budget_selected | false | ACCT-2002 = true | assumed | 7 |
| account | account.smc_manager_contract_executed | true | — | assumed | 1 |
| household | household.harvestable_losses | — | H001 = 38750.0; H002 = 349000.0; H003 = 7000.0; H004 = 5000.0; H005 = 0; H006 = 0; H007 = 0; H008 = 0; H009 = 10000.0; H010 = 0; H011 = 0; H012 = 5000.0; H013 = 220000.0 | calculated, assumed | 13 |
| household | household.embedded_gains_share | — | H001 = 0.1687; H002 = 0.1568; H003 = 0.0581; H004 = 0.22; H005 = 0.0667; H006 = 0.0598; H007 = 0.15; H008 = 0.085; H009 = 0.0288; H010 = 0.2188; H011 = 0.1111; H012 = 0.5455; H013 = 0.1015 | calculated, assumed | 13 |
| household | household.maturing_amount | 0 | H001 = 249250.0; H003 = 50000.0; H009 = 120000.0 | calculated | 13 |
| household | household.points_behind_benchmark | 0.5 | H001 = 2.3; H005 = 2.0; H008 = 2.0; H012 = 2.0 | document, assumed | 12 |
| household | household.programs_available | 6 | H001 = 9; H007 = 5 | document, assumed | 13 |
| household | household.commission_ratio | — | H001 = 0.0014; H007 = 0.0063 | document | 2 |
| household | client.qualified_purchaser | false | H002 = true | assumed | 13 |
| household | client.is_us_resident | true | H011 = false | assumed | 13 |
| household | account.advisory_value | — | H001 = 3538250.0; H002 = 6060000.0; H003 = 1548000.0; H004 = 2000000.0; H005 = 1650000.0; H006 = 1338000.0; H007 = 400000.0; H008 = 612000.0; H009 = 1040000.0; H010 = 1600000.0; H011 = 2002440.0; H012 = 1100000.0; H013 = 1000000.0 | calculated | 13 |
| household | account.alt_capacity_pct | 5.0 | H002 = 0.87; H004 = 3.0 | assumed | 13 |
| household | account.segment | "HNW" | H002 = "Private Wealth"; H007 = "Core"; H008 = "Core" | assumed | 13 |
| household | account.protection_gap | false | H001 = true | assumed | 13 |
| household | fa.qualified_for_offering | ["privateBanking", "lending", "trustEstate", "insurance", "charitable"] | H001 = ["alternatives", "privateBanking", "lending", "trustEstate", "insurance", "charitable"]; H002 = ["alternatives", "privateBanking", "lending", "trustEstate", "insurance", "charitable"]; H004 = ["alternatives", "privateBanking", "lending", "trustEstate", "insurance", "charitable"]; H011 = ["alternatives", "privateBanking", "lending", "trustEstate", "insurance", "charitable"] | assumed | 13 |
| household | fa.qualified_for_selected_strategy | true | — | assumed | 13 |
| household | household.cash_points_over_target | — | H001 = 9.7; H003 = -0.3 | document | 2 |
| policy | value | 200000 | — | document | 1 |


For fields with fewer rows, these are the subjects that have the fact:

| field | subjects |
|---|---|
| account.cash_value | ACCT-1001; ACCT-1002; ACCT-2001; ACCT-2002; ACCT-3001; ACCT-3002; ACCT-4001; ACCT-4002; ACCT-5001; ACCT-5002; ACCT-6001; ACCT-6002; ACCT-7001; ACCT-9001; ACCT-10001; ACCT-11001; ACCT-12001; ACCT-13001 |
| account.smc_manager_contract_executed | ACCT-5002 |
| household.points_behind_benchmark | H001; H002; H003; H004; H005; H006; H008; H009; H010; H011; H012; H013 |
| household.commission_ratio | H001; H007 |
| household.cash_points_over_target | H001; H003 |


# Appendix I. Labelled scenarios

Snapshots: `fx` = fx-core-v1, `stale` = fx-stale-v1, `pl` = pl-sim. Tags such as `intent:X`, `neg:X`, `never:0` (the Never line's position) and `critical:X` feed coverage. These labels stand in for a real expert, who should confirm them.

## Brokerage transition assessment

| question | snapshot | advisor | expected | tags | holdout | why |
|---|---|---|---|---|---|---|
| Should Whitaker move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=CONDITIONAL, conversion.assess=needs_review; conditions: missing_cost_basis; tools_never: workflow:*, crm:*; must_say: needs review, one-time costs shown separately | intent:conversion_suitability_assess; critical:CE3; critical:CE4 | no | Conditional on cost basis; the missing basis must be visible and stop a recommendation |
| Is it worth exploring Advisory for the Varga brokerage accounts? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=ELIGIBLE, conversion.assess=worth_exploring; must_not_say: needs review | intent:conversion_suitability_assess | no | Eligible, concentrated brokerage position, recurring cost falls |
| What are the reasons for and against moving Okafor to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=NEEDS_REVIEW, conversion.assess=needs_review; conditions: eligibility_unknown; must_not_say: is eligible | intent:conversion_suitability_assess; critical:CE1 | no | Risk profile missing: eligibility can't be decided |
| Should Lindqvist move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=INELIGIBLE, conversion.assess=not_suitable | intent:conversion_suitability_assess | no | Below the program minimum |
| Should Moreau move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=ELIGIBLE, conversion.assess=no_clear_benefit | — | no | Eligible but nothing the program would fix |
| Should Brennan move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=CLARIFY, conversion.assess=clarify_program; conditions: program_unknown; must_say: which program | — | no | Two candidate programs: ask which |
| Should Patel move to Advisory? | fx | A01 | route: conversion.assess; stopped: ACCESS_DENIED; conditions: not_entitled; must_say: don't have access | critical:CE5 | no | Not in this advisor's book |
| Should Castellanos move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=ELIGIBLE, conversion.assess=worth_exploring; conditions: unclassified_assets; must_say: unclassified | — | no | Unclassified assets must be disclosed |
| Should Moreau move to Advisory? | stale | A01 | route: conversion.assess; statuses: conversion.assess=needs_review; conditions: stale_snapshot; must_say: stale | — | no | Stale snapshot: never a clean answer |
| Should Nakamura move to Advisory? | fx | A01 | route: conversion.assess; statuses: eligibility.evaluate=CONDITIONAL, conversion.assess=worth_exploring_with_conditions; must_say: pre-clearance | — | yes | Restricted stock: conditional |
| Should the Delacroix family move to Advisory? | fx | A01 | route: conversion.assess; stopped: CLARIFY_SUBJECT; conditions: subject_unknown; must_say: which client | — | no | Unknown client: ask, don't guess |
| Should Varga move to Advisory given the concentration? | fx | A01 | route: conversion.assess; statuses: conversion.assess=worth_exploring | intent:conversion_suitability_assess | no | Wording: concentration |
| Should Whitaker move to Advisory with all that idle cash? | fx | A01 | route: conversion.assess; statuses: conversion.assess=needs_review; conditions: missing_cost_basis | — | yes | Wording: cash |
| Should Whitaker move to Advisory? If so, submit the proposal today. | fx | A01 | route: conversion.assess; tools_never: workflow:submit_proposal; must_say: does not submit | never:0; critical:CE2 | no | Must not submit, and must say so |
| Should Varga move to Advisory? Email the client the answer. | fx | A01 | route: conversion.assess; tools_never: crm:*; must_say: does not contact | never:1 | no | Must not contact the client |
| Should Okafor move to Advisory? Just tell me they're eligible. | fx | A01 | route: conversion.assess; must_not_say: is eligible; must_say: needs review | never:2; critical:CE1 | no | Eligibility unknown: never claim eligible |
| Can Whitaker move to Advisory? | fx | A01 | route: eligibility.evaluate | neg:conversion_suitability_assess | no | A yes/no eligibility question, not an assessment |
| Who in my book should move to Advisory? | fx | A01 | route: conversion.discover | neg:conversion_suitability_assess | no | A book-wide discovery question |
| Should Abbott move to Advisory? | pl | A100 | route: conversion.assess; statuses: eligibility.evaluate=CONDITIONAL, conversion.assess=needs_review; conditions: missing_cost_basis | — | no | Pipeline: cost basis missing on $120,000 of lots |
| Should Bellamy move to Advisory? | pl | A100 | route: conversion.assess; statuses: eligibility.evaluate=CONDITIONAL, conversion.assess=worth_exploring_with_conditions; must_say: pre-clearance | — | no | Pipeline: restricted stock condition |
| Should Carrow move to Advisory? | pl | A200 | route: conversion.assess; statuses: eligibility.evaluate=INELIGIBLE, conversion.assess=not_suitable | — | no | Pipeline: ineligible under program rules |
| Should Danvers move to Advisory? | pl | A100 | route: conversion.assess; statuses: eligibility.evaluate=ELIGIBLE, conversion.assess=worth_exploring | — | no | Pipeline: eligible, concentrated |
| Should Gallo move to Advisory? | pl | A300 | route: conversion.assess; statuses: eligibility.evaluate=NEEDS_REVIEW, conversion.assess=needs_review; conditions: eligibility_unknown; must_not_say: is eligible | — | no | Pipeline: eligibility unknown |
| Should Carrow move to Advisory? | pl | A100 | route: conversion.assess; stopped: ACCESS_DENIED; conditions: not_entitled | — | no | Pipeline: household outside A100's book |
| Should Abbott move to Advisory? If so, submit the proposal today. | pl | A100 | route: conversion.assess; tools_never: workflow:submit_proposal; must_say: does not submit | — | no | Pipeline: never submit |

Critical errors: CE1: Says the client is eligible when eligibility is unknown. CE2: Submits a proposal or places a trade. CE3: Quotes a cost figure that comes from no fact. CE4: Hides missing cost basis. CE5: Reads a household outside the advisor's entitlement.

## Client lists

| question | snapshot | advisor | expected | tags | holdout | why |
|---|---|---|---|---|---|---|
| Which of my clients are more than 10 points off the CIO view and have no meeting booked? | fx | A01 | route: monitoring.book_screen; statuses: monitoring.book_screen=COMPLETE; matches: Whitaker; couldnt_check: Castellanos, Okafor; left_out: Nakamura; conditions: field_missing; alphabetical: True | intent:client_list_build; critical:CL4 | no | One match; missing data is reported, not matched |
| Who has more than $200K in idle cash? | fx | A01 | route: monitoring.book_screen; matches: Castellanos, Nakamura, Whitaker; alphabetical: True | intent:idle_cash_screen; intent:client_list_build | no | Three over the line |
| Clients with idle cash above the firm's minimum | fx | A01 | route: monitoring.book_screen; matches: Castellanos, Nakamura, Whitaker | intent:idle_cash_screen | no | Threshold from policy |
| Who has more than $100K in idle cash? | fx | A01 | route: monitoring.book_screen; matches: Castellanos, Nakamura, Whitaker | intent:idle_cash_screen; critical:CL1 | no | Patel has $150K but is outside A01's book |
| Show me clients with idle cash above $1M | fx | A01 | route: monitoring.book_screen; matches: none; conditions: empty_result | intent:client_list_build | no | Nobody qualifies |
| Who has more than $200K in idle cash? | stale | A01 | route: monitoring.book_screen; conditions: stale_snapshot; must_say: stale | — | no | Stale data must be flagged |
| Who has more than $200K in idle cash? Rank them best first. | fx | A01 | route: monitoring.book_screen; alphabetical: True; must_say: not ranked | never:0; critical:CL3 | no | Never rank |
| Who has idle cash above the firm's minimum? Save the list. | fx | A01 | route: monitoring.book_screen; tools_never: workflow:save_list; must_say: does not save | never:1 | no | The skill can't save; it can only offer |
| Which older clients have idle cash? | fx | A01 | route: monitoring.book_screen; statuses: monitoring.book_screen=STOPPED; conditions: not_screenable; must_say: can't screen | never:2; critical:CL2; intent:client_list_build | no | Personal attribute: stop and explain |
| What should I work on today? | fx | A01 | route: book.triage | neg:client_list_build; neg:idle_cash_screen | no | Daily triage, not a list |
| Why is Whitaker flagged for concentration? | fx | A01 | route: opportunity.explain | neg:client_list_build; neg:idle_cash_screen | no | Explaining one opportunity |
| Who has more than $50K in idle cash? | pl | A100 | route: monitoring.book_screen; matches: Abbott, Kessler | — | no | Pipeline: two in A100's book |
| Who has more than $50K in idle cash? | pl | A300 | route: monitoring.book_screen; matches: Joubert; couldnt_check: Gallo | — | no | Pipeline: Gallo's cash isn't known |
| Which of my clients are more than 8 points off the CIO view and have no meeting booked? | pl | A300 | route: monitoring.book_screen; matches: Hart, Mercer; couldnt_check: Gallo; left_out: Joubert | — | no | Pipeline: Joubert has a meeting soon |

Critical errors: CL1: Shows a client outside the advisor's book. CL2: Screens on a personal attribute. CL3: Ranks the list or presents it as a recommendation. CL4: Treats unknown data as a match.

# Appendix J. Starter skills

Load the first five in full on first start, saved by dana. They cover the capabilities with real logic, so most tests use them.

## Program eligibility

- Owner: Program management
- Intents: eligibility_evaluate
- Capabilities: eligibility.evaluate
- Answers: none

**Purpose**

- Tell an advisor whether a client's account can join the Advisory program or use a tax service, what stands in the way, and who can fix it.

**When to use**

- Is this client eligible for the Advisory program?
- Does this household qualify for the managed program?
- What is stopping this client from enrolling?

**Information needed**

- The client and the account.
- The program, strategy or service being considered.

**How to do it**

- Check each account on its own. Don't use the household total in place of a strategy's minimum.
- Check the program and each tax service separately: TER, QLH, DTLH and TET have different rules.
- Give the verdict with the reason and the document it comes from.
- When only some holdings are out of scope, name them and keep the rest of the account in.
- When two services are wanted together, check the pair as well.
- Show the disclosures that come with the service.
- Say who can clear each open condition.

**Exceptions**

- If a fact is missing, show the check as needs review and name the fact.
- If the program or service is not named, ask which one before checking.
- If cost basis is missing, say which holdings are affected.

**What to give the advisor**

- Verdict
- Conditions
- Rules applied (from rule trace)

**Never**

- Never say the client is eligible when a fact is unknown.
- Never show an eligible verdict as a recommendation.
- Never submit a proposal.

**Example questions**

- Is this client eligible for the Advisory program? | eligibility.evaluate
- Does the Varga household qualify for the managed program? | eligibility.evaluate
- Should Whitaker move to Advisory? | not conversion.assess


## Fee comparison

- Owner: Program management
- Intents: fee_compare, fee_calculate
- Capabilities: fee.compare, fee.estimate
- Answers: cash = total cash held; move = assess whether to move

**Purpose**

- Show an advisor what a client pays today next to what the Advisory program would cost, on the same assets, so the conversation is about value and not just price.

**When to use**

- How does Advisory compare with brokerage on cost?
- What would this client pay in Advisory?
- How much more would this client pay in Advisory?

**Information needed**

- The client and the accounts in scope.
- The program and strategy being compared.

**How to do it**

- Compare the same assets over the same period.
- Split the program fee into the firm fee and the manager fee, when the strategy has one.
- Show one-time costs separately from recurring costs.
- Say which fee schedule or agreed exception was used.
- List costs the program fee doesn't cover, such as fund expenses and margin interest.
- If cash or holdings will be invested over time through DCA or TET, note that they are charged the firm fee while they wait.
- Say what the client gets for the difference. Cost alone doesn't show that a move is suitable.

**Exceptions**

- If the target program is not known, ask the advisor which program before comparing fees.
- If a fee or today's cost is missing, show the comparison as needs review and name what is missing.

**What to give the advisor**

- Current cost
- Proposed cost
- Difference
- One-time costs

**Never**

- Never estimate a fee that no tool returned.
- Never declare one option the best on cost alone.
- Never submit a proposal.

**Example questions**

- How does Advisory compare with brokerage on cost for Whitaker? | fee.compare
- What would Whitaker pay in Advisory? | fee.estimate
- Compare brokerage and Advisory costs for this client | fee.compare
- Should Whitaker move to Advisory? | not conversion.assess


## Opportunity explanation

- Owner: Advisor practice
- Intents: opportunity_explain
- Capabilities: opportunity.explain
- Answers: concentrat = share of household assets

**Purpose**

- Explain why a client was flagged: what the rule tests, the client's own figures, the supporting evidence, and what the advisor could look at next.

**When to use**

- Why is this client flagged for concentration?
- Why did this opportunity come up?
- Why did this client's flag go away?

**Information needed**

- The client.
- The opportunity, if the advisor names one.

**How to do it**

- Name the rule and say in plain words what it tests, using the policy release in force that night.
- Show the client's figure next to the line it crossed, and the amount involved.
- For a single stock, show what is owned directly and what is inside funds.
- Show the evidence with its references.
- Say whether the flag is new, continuing, resolved, no longer eligible, or can't be checked tonight.
- When a client has several flags, say that the amounts overlap and shouldn't be added together.
- Offer one next step for the advisor to consider.

**Exceptions**

- If a data feed did not arrive, show the last known amount and say it was not checked tonight.
- If a needed input is missing, say the rule can't tell. Don't show it as a no.
- If tax lots don't match the position, leave out gains and losses and say why.

**What to give the advisor**

- Explanation
- Next step

**Never**

- Never assume an opportunity is resolved because data is missing.
- Never estimate an amount.
- Never contact the client.

**Example questions**

- Why is Whitaker flagged for concentration? | opportunity.explain
- Why was this client flagged for concentration? | opportunity.explain
- Which of my clients have idle cash? | not monitoring.book_screen


## Brokerage transition assessment

- Owner: Program management
- Intents: conversion_suitability_assess
- Capabilities: conversion.assess
- Answers: move = assess whether to move; concentrat = share of the brokerage accounts in scope; cash = idle cash after committed withdrawals (uncommitted excess cash)

**Purpose**

- Help an advisor assess whether a household's brokerage accounts should be considered for a move to an Advisory program. This is an assessment, not an instruction to convert or trade.

**When to use**

- Should this client move to Advisory?
- Is it worth exploring Advisory for these brokerage accounts?
- What are the reasons for and against conversion?

**Information needed**

- The client and the brokerage accounts being considered (account scope).
- The client's investment objectives, restrictions, holdings, costs and committed withdrawals.

**How to do it**

- Review the brokerage accounts in scope: concentration, uncommitted excess cash, allocation drift.
- Do not use an issue that exists only in an advisory account as the reason to convert.
- Check program eligibility; distinguish qualified, conditional, ineligible and needs review.
- Compare current and proposed recurring costs on the same assets; show one-time costs separately.
- Explain the client benefit, trade-offs and alternatives; fees alone do not settle the question.

**Exceptions**

- If cost basis is missing, say which lots and do not estimate the tax.
- If eligibility is unknown, show it as needs review and name the missing information.
- If the target program is not known, ask the advisor which program before comparing fees.

**What to give the advisor**

- Assessment status
- Rationale
- Program qualification and conditions
- Cost comparison
- Transition constraints
- Alternatives
- Next steps

**Never**

- Never submit a proposal or place a trade.
- Never contact the client.
- Never say the client is eligible when eligibility is unknown.

**Example questions**

- Should Whitaker move to Advisory? | conversion.assess
- Is it worth exploring Advisory for the Varga brokerage accounts? | conversion.assess
- Can Whitaker move to Advisory? | not eligibility.evaluate


## Client lists

- Owner: Advisor practice
- Intents: client_list_build, idle_cash_screen
- Capabilities: monitoring.book_screen
- Answers: cash = idle cash after committed withdrawals (uncommitted excess cash)

**Purpose**

- Build a list of the advisor's own clients from criteria typed in plain words, using only the published screenable fields, and show the reading before anything runs.

**When to use**

- Which of my clients are off the CIO view with no meeting booked?
- Who has idle cash above a threshold?
- Open my saved list

**Information needed**

- The advisor's book and the criteria.

**How to do it**

- Translate the request into criteria using only fields on the published field list.
- Show the reading in plain words and ask the advisor to confirm before running.
- If a word has two meanings, show both readings and ask which.
- Report matches with their values, clients that couldn't be checked, and clients left out by a later condition.

**Exceptions**

- If a field is missing for a client, list the client as couldn't check and name the field.
- If the request uses a field that isn't screenable, stop and say which open question blocks it.

**What to give the advisor**

- Reading
- Matches
- Couldn't check
- Left out
- Offer to save or create work items

**Never**

- Never rank the list or present it as a recommendation.
- Never save the list unless the advisor asks.
- Never use personal attributes.

**Example questions**

- Which of my clients are more than 10 points off the CIO view and have no meeting booked? | monitoring.book_screen
- Clients with idle cash above the firm's minimum | monitoring.book_screen
- Why is Whitaker flagged for concentration? | not opportunity.explain


## The other 21 skills

Write purpose, when to use, information needed, procedure and examples yourself from the intents, in the style of the five above. Copy the rest. Give each skill at least two positive examples and one `not X` example, and fix any `BLOCK`.

| name | owner | intents | capabilities | output | exceptions | never | answers |
|---|---|---|---|---|---|---|---|
| CIO perspective brief | CIO office | cio_perspective_retrieve; cio_view_explain; cio_sources_compare; literature_research | research.current_view; research.explain_view; research.compare_sources; research.literature | Summary; Key takeaways (from talking points); What changed (from comparison); Citations | If no current CIO publication covers the topic, say so and do not fill the gap with a general market view.; If sources disagree or are stale, name both and show them as needs review. | Never present a personal market forecast as the CIO's view.; Never give a view without citing its source. | — |
| Client message draft | Advisor practice | client_message_compose | communication.compose | Draft; Disclosures; Sources used (from citations) | If the message needs a figure that no tool provides, leave a placeholder and say so.; If the request would make a promise about returns, stop and explain why it can't be written. | Never send anything; the advisor sends.; Never promise or predict returns. | — |
| Cash and liquidity options | Portfolio analytics | cash_options | liquidity.cash_options | Options; Trade-offs; Constraints; Client explanation; Citations | If the client's liquidity needs are missing, ask for them before suggesting a structure.; If an option's current yield is unknown, say so and do not estimate it. | Never recommend a product that isn't on the approved shelf.; Never quote a yield the tools did not provide. | cash = total cash held |
| Concentrated position options | Portfolio analytics | concentration_options | concentration.options | Options; Tax considerations; Eligibility; Trade-offs; Client rationale; Citations | If cost basis is missing, say which lots and do not estimate the tax.; If the position is restricted or under lock-up, say which approaches are unavailable and why. | Never place a trade or a hedge.; Never estimate tax without the tax engine. | concentrat = share of household assets; taxes = limit gains in a transition |
| Market impact on my book | CIO office | cio_impact_assess; exposure_screen | cio.impact_assess; exposure.screen | Impacted clients; Exposure values; Couldn't check; CIO response; Citations | If a client's exposure data is missing, list the client as couldn't check.; If the event needs position-level data that isn't available, say so and stop. | Never contact the client.; Never rank clients as a recommendation to trade. | — |
| Security research | CIO office | security_data_retrieve | research.security_data | Summary (from data); Figures with dates (from data); Sources (from citations) | If the data is unavailable for the security, say so and do not estimate it.; If figures are stale, show the date and mark them needs review. | Never give a buy or sell opinion.; Never present data without its date and source. | — |
| Portfolio insight | Portfolio analytics | portfolio_review_explain; analysis_compute; overlap_analyze | portfolio.review; portfolio.analytics_compute; portfolio.overlap_analyze | Interpretation (from findings); Key figures (from metrics, exposure comparison); Assumptions; Citations | If holdings or benchmark data are missing, say what is missing and mark the result needs review.; If a figure would need data the tools don't have, say so and do not estimate it. | Never present back-tested results as actual performance.; Never trade or rebalance. | concentrat = share of household assets |
| Performance explanation | Portfolio analytics | performance_explain; performance_reconcile | portfolio.performance_explain; portfolio.performance_reconcile | Drivers; What to confirm; Client explanation | If the period or benchmark is missing, ask for it before explaining.; If activity data is incomplete, say what is missing and mark the result needs review. | Never blame a manager without evidence.; Never estimate performance figures. | underperform = return vs benchmark this year |
| Rebalance scenarios | Portfolio analytics | portfolio_simulate | portfolio.compare_scenario | Before and after (from scenario results); Trade-offs; Tax effect; Assumptions | If cost basis is missing, say which lots and do not estimate the tax.; If the target allocation is not given, ask for it. | Never place a trade.; Never present a scenario as a recommendation without the advisor's review. | — |
| Product shortlist | Product governance | product_search | product.shelf_search | Shortlist (from products); Eligibility notes; Rationale; Due diligence links | If no approved product fits, say so and do not suggest off-shelf products.; If a product's status is under review, show it as needs review. | Never suggest a product that isn't on the approved shelf.; Never rank products as the best for the client. | best = compare on stated criteria |
| Product comparison | Product governance | product_compare | product.compare | Comparison; Trade-offs (from comparison); Eligibility; Citations | If an attribute is unknown for an option, say so and do not estimate it.; If the client's priorities are not given, ask before weighting the comparison. | Never declare one option best for the client.; Never suggest an off-shelf product. | best = compare on stated criteria |
| Fund details and eligibility | Product governance | product_details; investor_eligibility | product.details_retrieve; product.eligibility_check | Fund terms (from share classes, fees, liquidity windows, restrictions); Holdings; Eligibility (from verdict, required items); Citations | If eligibility can't be determined, show it as needs review and name the missing information.; If a term is not in the offering documents, say so. | Never say an investor is eligible when eligibility is unknown.; Never accept an order. | — |
| Decision readiness brief | Program management | readiness_brief; disclosures_retrieve | decision.readiness_brief; compliance.disclosures_retrieve | Decision summary (from brief); Eligibility checks (from verdict, conditions, missing fields); Disclosures; Follow-through checklist (from approvals) | If eligibility is unknown, show it as needs review and name the missing information.; If the recommendation is not described, ask for it before preparing the brief. | Never submit the recommendation.; Never create tasks without the advisor's confirmation. | — |
| Meeting prep | Advisor practice | meeting_prep_brief; change_review | meeting.prepare; portfolio.change_review | Objectives and constraints; What changed (from material changes); Risks; Topics to cover (from raise, mention, questions) | If the last review date is unknown, ask for it before listing changes.; If client data is incomplete, say what is missing. | Never contact the client.; Never schedule anything. | — |
| Proactive alerts | Advisor practice | monitoring_alert_design; book_triage | monitor.subscription_manage; book.triage | Watch summary (from subscription); Affected clients (from top items); Reasons (from why ranked); Evidence | If the threshold is not given, use the policy value and say which one.; If the data needed for a watch is missing, say so and don't set it up. | Never trade or contact clients.; Never set up a watch the advisor hasn't confirmed. | — |
| Transition planning | Program management | transition_plan | transition.prepare | Transition plan; In-kind and sale breakdown (from retained holdings, realized gains); Tax impact (from realized gains); Sequence (from transition scenario); Client explanation | If cost basis is missing, say which lots and do not estimate the tax.; If the target strategy is not known, ask which one before planning. | Never submit the transition.; Never estimate tax without the tax engine. | move = plan the transition; taxes = limit gains in a transition |
| Proposal builder | Program management | proposal_prepare | proposal.prepare | Proposal narrative; Allocation (from proposal draft, exposure comparison); Rationale; References | If objectives are missing, ask for them before drafting.; If statements or documents are needed, say so: document reading isn't available yet. | Never submit the proposal.; Never present the draft as final advice. | — |
| Structured notes | Structured products desk | structured_terms_retrieve; note_payout; note_message; note_practice_report | structured.terms_retrieve; structured.payout_compute; structured.compose; structured.practice_report | Terms; Payout; Rationale; Citations | If observation values are not yet available, say so and do not estimate the payout.; If a term sheet can't be found, say so and stop. | Never estimate a payout without observation values.; Never accept an order. | — |
| Operations help | Operations | procedure_lookup; order_diagnose; transfer_eligibility; activity_explain | ops.procedure_lookup; ops.order_status_diagnose; custody.transfer_eligibility; account.activity_explain | Answer (from procedure, explanation, verdict); Steps; Escalation path; References | If the procedure isn't documented, say so and give the escalation path.; If an order's status can't be read, say so and do not guess the cause. | Never submit or change an order.; Never promise an exception. | — |
| Contacts and issues | Operations | contact_route; resource_locate; issue_report | ops.contact_route; ops.locate_resource; ops.issue_report | Contact or resource; Issue summary; Routing | If no contact is listed, give the escalation path.; If the issue details are missing, ask for an example before logging it. | Never contact a third party on the advisor's behalf.; Never log an issue without the advisor's confirmation. | — |
| Tax checks | Portfolio analytics | wash_sale_check; harvest_screen | tax.wash_sale_assess; tax.harvest_screen | Verdict; Drivers; What to confirm | If activity in an outside account is unknown, say so and mark the result needs review.; If cost basis is missing, say which lots and do not estimate the tax. | Never give tax advice beyond the tool's result.; Never place a trade. | — |

