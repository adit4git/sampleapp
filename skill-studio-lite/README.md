# Skill Studio Lite — version 1

A small authoring tool for business users. They pick a domain, an action and capabilities from a prefilled registry, write the skill in plain English under eight headings, and the Studio produces a **typed spec**, runs checks and routing tests, and takes the skill through review by role to an exportable release bundle (`SKILL.md` + `spec.json` + `tests.json` + `release.json`).

Built with Python, Streamlit, SQLite and pydantic. No sign-on: the sidebar picks who you are acting as. All data is made up.

```bash
pip install -r requirements.txt
streamlit run app.py          # creates data/studio.db and loads two sample skills on first run
python -m pytest -q tests     # 15 tests: generator, checks, governance, routing, and a UI smoke test
```

## What it does, in one picture

| Step | The author does | The Studio does |
|---|---|---|
| 1 · Pick | Domain, action, intents, capabilities from the registry | Filters each list by the earlier picks; shows each capability's status (🟢 ACTIVE · 🟡 DRAFT · 🔴 GAP) |
| 2 · Write | Purpose, When to use, Information needed, How to do it, If something is missing, What to give the advisor, Never, Example questions | Suggests capabilities from the text |
| 3 · Answer | Picks a meaning for ambiguous words (cash, move, concentration, holding, taxes, best…) | Asks only when the word appears; blocks until answered |
| 4 · Review | Reads the plain-English preview, checks, tests and plan | Generates the spec deterministically: adds dependencies with a reason, builds the tool allowlist minus anything a Never line bans, derives effect posture and autonomy ceiling, pins a snapshot as the first input, records gaps instead of inventing tools |
| 5 · Submit | Submits when there are no blocking checks | Re-generates and refuses if the registry moved since the draft was saved |
| 6 · Approve | Business owner and Compliance approve; Engineering too if the skill has an effect or uses a non-ACTIVE capability | Author can't approve own skill; a rejection needs a reason; editing creates a new draft and approvals never carry over |
| 7 · Export | Downloads the release bundle | `SKILL.md` follows the Agent Skills format (name, description, metadata, allowed-tools) and validates with `agentskills validate` |

## The registry (where the lists came from)

Every row carries its source. Engineering owns the registry; authors only pick from it.

| List | Count | Built from |
|---|---|---|
| Actions | 11 | v9.6 archetypes (retrieve, explain, compute, evaluate, compare, prepare, compose, monitor, act) + `discover` from the intent-to-skill proposal + `troubleshoot_route` from the seed catalog |
| Domains | 12 | The proposal's subject domains (cio_research, portfolio, tax_management, liquidity, brokerage_transition, programs, fees, products, structured_products, client_engagement, opportunities, operations). Each maps to one of the 8 v9.6 domain packs, which stay as owner/release grouping |
| Intents | 37 (35 + 2 sentinels) | Labels pointing to (action, domain, objective): 13 from v9.6 / the proposal, 11 from the seed catalog, Atlas client-lists labels, plus the `capability_gap` and `unknown_intent` sentinels |
| Capabilities | 39 | 11 ACTIVE, 26 DRAFT, 2 GAP (holding screen = open question Q19; document extraction = not integrated in v9.6). Each has action, domain, objective, effect posture, autonomy, dependencies, tools, inputs, outputs |
| MCP tools | 45 | 22 read · 13 compute · 2 draft · 8 write, grouped by server (client-data, advice-engine, rules, tax-engine, analytics, cio-research, program-docs, product-shelf, composer, watch, workflow, crm, ops, extraction, illustration). Only the workflow and crm servers write; `submit_proposal` is L3 |
| Seed questions | 153 | The corpus seed catalog, renamed to neutral names |

## Screens

**Pick from the registry.** Lists narrow as you pick; every capability shows its status.

![Pickers](docs/images/01-create-pickers.png)

**Write it in plain English.** Eight headings with help text. Example questions use `question | expected capability or "not X"`.

![Plain English sections](docs/images/02-create-english.png)

**Questions about your wording.** Raised only when an ambiguous word appears; submission is blocked until answered.

![Clarifications](docs/images/03-clarifications.png)

**What the Studio generated.** The author reads this, not JSON. Dependencies the author didn't pick are added with the reason.

![Plain-English preview](docs/images/04-plain-english.png)

**Routing tests.** Each example question is routed by the matcher; "not X" lines check the skill doesn't steal a neighbour's traffic.

![Tests](docs/images/06-tests.png)

**Plan.** Capabilities in dependency order, with the tools each step may call (red = write).

![Plan](docs/images/07-plan.png)

**Typed spec and SKILL.md** for engineers.

![Spec](docs/images/08-spec.png)

![SKILL.md](docs/images/09-skill-md.png)

**Checks that block.** A skill asking "who holds a stock" hits a registry gap (no tool is invented), an unanswered ambiguity, too few examples and a failed routing test. A protected attribute such as age in the procedure also blocks.

![Blocking checks](docs/images/18-blocking-checks.png)

**Review queue.** Acting as the business owner; the author can't approve their own skill.

![Review queue](docs/images/11-review-queue.png)

**My skills.** Versions, plain-words diff, who has approved, and the release bundle once approved.

![My skills](docs/images/13-my-skills.png)

![Export](docs/images/19-export.png)

**Registry and matcher.** Every list with its source, and a box to try routing a question.

![Registry](docs/images/14-registry-capabilities.png)

![Matcher](docs/images/15-matcher.png)

## The checks

| Code | Severity | Rule |
|---|---|---|
| C01 | Block | No capability picked |
| C02 | Block | A capability is a GAP |
| C03 | Warn | A capability is DRAFT (needs Engineering approval) |
| C04 | Block | The text asks for something the platform doesn't have |
| C05 | Block | A tool isn't in the registry |
| C06 | Block | A Never line bans a write tool the skill needs |
| C07 | Block | A protected attribute appears outside the Never section |
| C08 | Warn | Numbers in the procedure, exceptions or when-to-use (thresholds belong in policy) |
| C09 | Warn | No "if data is missing" exception |
| C10 | Block | Unanswered wording questions |
| C11 | Block | Fewer than two example questions |
| C12 | Block | Purpose shorter than 40 characters |
| C13 | Warn | No When-to-use lines |
| C14 | Note | Effect posture and autonomy ceiling |
| C15 | Warn | No Never lines |
| C16 | Warn | A picked intent's capability isn't included |
| C17 | Block | An example question routes somewhere else |

## Honest limits of version 1

- **The matcher is a stand-in.** It scores keywords, action synonyms, domain words and similarity to example phrasings. On the seed catalog it agrees with the first-pass capability labels for **42 of 105** high/medium-confidence questions (leave-one-out). Those labels are themselves unverified, and several seed families overlap (for example "monitor" vs "find clients"). The routing tests are there to catch a skill that steals or loses traffic; in production they should run against the platform's own capability matcher, which replaces this one.
- **The generator is deterministic, not an LLM.** It maps lines to typed fields with rules. That keeps the spec reproducible (same text + same registry = same hash) but means unusual phrasing produces a thinner spec; the preview makes that visible.
- **No sign-on, no real tools.** Users are four fixed people; tools are registry entries, not live MCP servers.
- **Single SQLite file.** Fine for a pilot; not for concurrent teams.

## Files

| Path | What it is |
|---|---|
| `app.py` | Streamlit UI: Create/edit, My skills, Review queue, Registry, Audit log |
| `studio/registry_seed.py` | The harmonized registry: actions, packs, domains, tools, capabilities, intents, ambiguities, protected attributes, platform policies |
| `studio/spec.py` | pydantic `SkillSpec` and its parts |
| `studio/generator.py` | English sections + picks → `SkillSpec`; clarifications, gaps, plain-English preview |
| `studio/matcher.py` | Stand-in matcher and seed accuracy |
| `studio/checks.py` | Checks C01–C17 and routing tests |
| `studio/governance.py` | Required roles, approval rules, semantic diff, `SKILL.md`, release bundle |
| `studio/service.py` | Save, submit, decide, export (used by the UI and tests) |
| `studio/db.py` | SQLite schema, versioning, approvals, audit |
| `studio/samples.py` | Two sample skills: brokerage transition assessment, client lists |
| `data/seed_questions.json` | 153 seed questions |
| `tests/` | pytest suite and Streamlit AppTest smoke test |
