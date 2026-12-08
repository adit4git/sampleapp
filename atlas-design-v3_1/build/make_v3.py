import re
src = open('/home/claude/v3/atlas-design-v2.md').read()
s = src
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a))
    s = s.replace(a, b)

# ---------------------------------------------------------------- header
rep("# Atlas and Ask Atlas: consolidated design (version 2)", "# Atlas and Ask Atlas: consolidated design (version 3)")
rep("""**Status:** revised after the critical architecture assessment of 1 December 2026. For review.
**Date:** 2 December 2026.

**This version replaces** the design rationale (version 1) as the single design reference. It folds in every finding we accepted from the assessment. The detailed documents (production sequence, MCP servers, opportunity engine stages) stay as supporting material and will be brought in line in the next pass.""",
"""**Status:** revised after the data pipeline assessment of 8 December 2026. For review.
**Date:** 8 December 2026.

**This version replaces version 2.** It reconciles the design with the opportunity walkthrough (51 slides) and the DuckDB simulation, which now runs 55 release tests. Where the walkthrough had moved ahead of version 2 (feeds, tables, publication order, advisor lists), the design now describes what was built and tested. Where the pipeline assessment found real gaps, they are either fixed and proven in the simulation, specified here for a later phase, or recorded as declined with the reason. Section 2.1 lists every item.

**Golden values.** Figures in this document come from the simulation, so they match the walkthrough and the release tests. One change moved them slightly: a holding whose security is missing from the security master now keeps its $2,000 value (section 6.4), so H001's figures differ from version 2 by about $2,000 in assets and $200 in the concentration amount.""")
rep("\n2. What changed from version 1\n", "\n2. What changed in version 3 (and in version 2)\n")
rep("\n19. Decision register (version 2)\n", "\n19. Decision register (version 3)\n")

# ---------------------------------------------------------------- section 2
rep("""## 2. What changed from version 1

| Area | Version 1 | Version 2 | Review ref. |""",
"""## 2. What changed in version 3 (and in version 2)

### 2.1 Response to the data pipeline assessment (8 December 2026)

**Fixed and proven** means built in the simulation with a release test. **Specified** means designed here, to build in the phase shown. **Declined** means we don't plan to do it, with the reason.

| Review item | Response | Where | Proof in the simulation |
|---|---|---|---|
| 3.1 Source contracts and feed manifest | **Fixed and proven (manifest); specified (contracts).** A feed manifest records each feed as arrived, missing or late, with rows delivered and whether it is critical. Each rule names the feeds it needs. A source contract per feed (owner, delivery time, criticality, dependent rules, what a missing or empty file means) is specified | 6.2, 6.11 | A missing rating feed marks only the downgrade rule "data unavailable" |
| 3.2 Owned holdings vs economic exposure | **Already built; diagrams fixed.** `fact_household_position` holds owned holdings and sums to household assets. `fact_household_exposure` holds direct plus look-through exposure and is never added to assets | 6.6, 6.10.1 | `test_one_exposure_definition` |
| 3.3 Quarantine can manufacture opportunities | **Fixed and proven.** A holding whose security is unknown keeps its market value as "unclassified". Rules that need classification become not evaluable when the unclassified share of the household passes a line (2%, placeholder) | 6.4, 6.7 | `test_unclassified_value_kept_in_assets` |
| 3.4 Planned cash flows need a dated liquidity calculation | **Fixed and proven.** A dated schedule of committed withdrawals, deposits and maturities gives the funding gap on the date a withdrawal falls due. Each dollar is allocated once. Q3 is split into source (Q3a) and semantics (Q3b); whether a gap is its own opportunity is Q21 | 6.7 | `test_dated_liquidity_shortfall` |
| 3.5 Lots and transactions at atomic grain | **Already built; diagrams fixed.** Transactions, month-end balances and lots are kept at atomic grain; activity is a summary beside them. Lot coverage is checked per rule: an unreconciled position still counts for concentration and drift, but not for tax rules | 6.6 | `test_lot_reconciliation_break` |
| 4.1 Opportunity per stock or lot | **Declined.** Not a business requirement: the advisor acts on one opportunity per household and rule. The individual stocks, bonds and lots are shown as evidence rows. Dismissal covers the household and rule and resurfaces on a 25% change. We will revisit if the business asks for item-level actions | 6.8 | — |
| 4.2 Record every rule evaluation | **Fixed and proven.** `rule_eval` keeps every household × rule each night with rule version, status, measured value, threshold and missing inputs. A rule that fails to run is recorded as an error and holds the night | 6.8, 11.1 | `test_every_rule_evaluation_recorded`, `test_rule_execution_failure_holds_the_night` |
| 4.3 Separate lifecycle, work status and qualification | **Already built.** These are separate fields. Resurfacing compares to the amount recorded when the advisor acted, not to last night | 6.8 | `test_work_item_suppression_and_resurfacing` |
| 4.4 Rank after qualification | **Already built.** Qualify runs before rank. Four ranking dimensions are built; client relevance waits on Q7. Amounts are never added across categories | 4 | `test_all_expectations_and_gates` |
| 5 Brokerage-to-Advisory data model | **Specified (phases 3–4).** Account-level candidates, qualification per candidate and program, separate eligibility, suitability and economics, and a fee calculation contract | 4.1 | H004 negative case (`test_all_expectations_and_gates`) |
| 6.1 Lineage for composite figures | **Specified.** Each component of a composite figure is its own fact (direct holding, look-through, line, assets), so the figure can be recomputed. A `derived_fact` lineage record is specified for production | 6.4, 7 | Evidence rows on slide 16 of the walkthrough |
| 6.2 Stable fact id vs fact version | **Fixed and proven.** `fact_version_id` per fact per night; drafts and chat turns cite versions | 7 | `test_fact_versions_are_immutable` |
| 6.3 Outdated H001 trace | **Fixed.** Replaced with the simulation's 27 November values, including look-through | 6.4 | — |
| 6.4 Replay vs retention | **Fixed and proven.** Each submitted proposal writes an immutable decision package with every material input, output, rule, fact and approval. It rebuilds the proposal after the snapshot is deleted | 6.1, 12 | `test_decision_package_survives_data_deletion` |
| 7.1 Atomic publication across stores | **Already built; text fixed.** Detail lots and screenable fields are published with the same snapshot and manifest; CIO citations and drafts are staged before activation and are optional | 6.2, 11.1 | `test_gate_blocks_activation_and_rollback` |
| 7.2 Pin the snapshot per request | **Fixed and proven.** A chat turn, list run or paged view resolves the snapshot once; entitlements stay live | 7 | `test_chat_turn_pins_one_snapshot` |
| 7.3 Blocking vs degraded failure | **Already built; text fixed.** Failure policy by dataset and dependency | 11.1 | Night 2 publishes without the rating feed |
| 7.4 Serving collections | **Accepted.** Screenable fields, detail lots and the manifest are listed; the book view backfills a page after live suppression | 6.9 | `test_day_script_outcomes` |
| 8 Advisor-built client lists | **Built and proven.** Restricted criteria over a published field list, confirmation before running, saved lists refreshed nightly, reasons for leaving. Q17–Q20 added | 9.1 | 9 list tests |
| 9 Scalability | **Accepted.** 2.5 lots per holding everywhere (12.5B lots). Sizing from the capacity sizing document. Rule dependencies (feeds and features) are declared per rule as the start of a dependency registry. Saved lists run in batch over a projection | 13 | — |
| 11 CIO withdrawal, chat privacy, idempotency | **Specified.** Live withdrawal check at use; citation-level entitlement; two chat records (protected and model-safe); idempotency key on submission | 9, 10, 12 | — |
| 12 Tests T01–T22 | **Mapped.** 11 covered, 7 partly, 4 open | 14.3 | — |

### 2.2 Changes in version 2 (kept for reference)

| Area | Version 1 | Version 2 | Review ref. |""")

# ---------------------------------------------------------------- section 4: ranking and conversion data model
rep("""- **Dimensions:** materiality, urgency, actionability, evidence confidence and client relevance, kept as separate deterministic fields (weights: Q7).""",
"""- **Dimensions:** materiality (impact step), urgency, actionability and evidence confidence, kept as separate deterministic fields with the score and rank. These four are built. Client relevance is added if Q7 asks for it (weights: Q7).
- **Order:** ranking runs after qualification, so an unqualified conversion can't outrank genuine work.
- **Amounts:** each category's amount means something different (exposure above a line, convertible assets, losses, cash). They are never added across categories; the book shows them per category.""")
rep("""- **The model never decides priority.**
""", """- **The model never decides priority.**

### 4.1 Brokerage-to-Advisory: target data model (phases 3–4, specified)

Today the simulation qualifies at household level with brokerage-scope drivers (enough for the H004 negative case). Production needs the account-level model below. It is specified here and built in phases 3–4; it waits on Q1.

| Entity | Responsibility |
|---|---|
| `conversion_candidate` | An account or group of brokerage accounts identified for conversion |
| `qualification_assessment` | Candidate × program: outcome and reasons |
| `qualification_condition` | One guideline result with its owner and evidence |
| `conversion_scope` | The accounts and assets the advisor selects |
| `strategy_assessment` | Availability, then fit |
| `transition_scenario` | Holding- and lot-level actions (the transition plan) |
| `fee_estimate` | Itemized: recurring annual cost and one-time transition cost, current vs proposed on the same assets |

**Three separate questions**, never merged into one verdict:
1. **Can the client move?** Minimums, registration, product restrictions, compliance and operational conditions.
2. **Should the move be considered?** Objectives, needs, benefits and alternatives (Q1).
3. **What would it cost?** Current fees, proposed fees, fund expenses, tax of the transition, exceptions.

**Scope-aware features.** The same feature definitions are calculated per scope: household, brokerage, advisory, taxable brokerage, retirement brokerage, account, and an advisor-selected group. Each feature row names its scope and denominator. Brokerage concentration relative to brokerage assets and relative to household assets are different features, never one.

**Fee calculation contract** (values: Q10). Marginal tiers or a single breakpoint rate; household aggregation; billable and non-billable assets; fund and manager expenses; exclusions; exception scope and precedence; effective dates; whether an exception replaces or combines with the schedule. The output is an itemized, reproducible estimate.
""")

# ---------------------------------------------------------------- 5.5
rep("""| Detail store (new) | Indexed store or authoritative portfolio API for full lot inventories, restrictions and exceptions · Recommended | Calculations need complete data, not display extracts | New; choose by measured latency and payload | V13 |""",
"""| Detail store (new) | Indexed store or authoritative portfolio API for full lot inventories, restrictions and exceptions · Recommended | Calculations need complete data, not display extracts | **v3:** published with the same snapshot and manifest as the documents; activation requires it | V13 |""")

# ---------------------------------------------------------------- 6.1 stores
rep("""| **Lakehouse — raw** | Lakehouse | `raw_*` exactly as delivered + load metadata; quarantine | Nightly load (≈02:00) | Conformed layer; replay | Per recordkeeping policy (V12) | ~125 GB of positions per night, plus other feeds |""",
"""| **Lakehouse — raw** | Lakehouse | `raw_*` exactly as delivered + load metadata; **feed manifest** (arrived, missing, late, rows, critical); quarantine log | Nightly load (≈02:00) | Core (curated) layer; replay | Per recordkeeping policy (V12) | ~21 GB a night with change-only feeds (516 GB in full) |""")
rep("""| **Lakehouse — conformed, facts, features, gold** | Lakehouse | Dimensions; account positions, lots, household positions, activity; account and household features; program checks; opportunities, evidence, qualification, book summary | Nightly build, after raw | Publish step; replay; backtests; analytics | Lots: 35 days, then month-ends. Gold: ≥ 1 year | Lots ~500 GB per night; gold ~60 GB per night |""",
"""| **Lakehouse — core, facts, features, gold** | Lakehouse | Core: every feed curated (households, accounts, securities, targets, planned cash flows, meetings, transactions, restrictions, fund look-through, month-end balances, performance, benchmarks, house view). Facts: account positions, lots, owned holdings, exposure, activity. Features and program checks. Gold: rule evaluations, opportunities, evidence with fact versions, qualification, ranked work, book summary | Nightly build, after raw | Publish step; replay; backtests; analytics | 35 nights + month-ends (routine snapshots). Decisions are kept in decision packages instead | ~5.1 TB a year with the sizing improvements (12.5B lots) |""")
rep("""| **Serving store** | MongoDB cluster 1 | household, book, evidence, drafts, citation cache, serving manifest | Publish step (staged, validated, activated nightly); drafting and CIO prefetch after activation | Deterministic path; agent tools | Current set + previous set | ~160 GB per set, compressed; ~960 GB physical during activation (3 replicas × 2 sets) |""",
"""| **Serving store** | MongoDB cluster 1 | household, book (ranked work), evidence, detail lots, screenable fields, drafts, citation cache, serving manifest | Publish step: staged and validated with the night's drafts and citations, then activated as one set | Deterministic path; agent tools; list tool | Current set + previous set | ~208 GB on disk (both sets); ~95M writes a night |""")
rep("""| **Detail store** | To choose by measurement (V13): an indexed store or the firm's portfolio API | Complete lots, restrictions and fee exceptions per account, for the current snapshot | Publish step (or the source system, if an API) | Advice engine calculations only | Current snapshot | Up to ~500 GB compressed at 40M households; scales with V1 |""",
"""| **Detail store** | To choose by measurement (V13): an indexed store or the firm's portfolio API | Complete lots, restrictions and fee exceptions per account, for the same snapshot as the documents | Publish step, under the same manifest (or the source system, if an API, pinned by snapshot id) | Advice engine calculations only | Current snapshot | ~338 GB raw for brokerage lots stored once (sizing document) |""")
rep("""| **Operational store** | MongoDB cluster 2 | Work items, workflows and events, proposals, confirmations, approvals, supervisory records, sessions, traces | Daytime services (workflow service only, for business writes); the agent for traces | Client data service (live merge); nightly lifecycle; workflow; supervision | Traces 30–90 days hot, then archived to the lakehouse; supervisory records per recordkeeping policy | Traces ~10 GB a day; the rest small |""",
"""| **Operational store** | MongoDB cluster 2 | Work items, workflows and events, proposals, confirmations, approvals, supervisory records, **decision packages**, **chat sessions, turns and tool calls**, **saved lists, list runs and members**, traces | Daytime services (workflow service only, for business writes); the agent for traces and chat; the list tool; the nightly list refresh | Client data service (live merge); nightly lifecycle; workflow; supervision | Traces 90 days hot, then archived; decision packages and supervisory records for the records period (V12) | ~254 GB hot (sizing document) |""")

# ---------------------------------------------------------------- 6.2 nightly table
old_tbl = s[s.index("| 1. Load | Systems of record → lakehouse raw |"):s.index("#### Daytime data flow, store by store")]
new_tbl = """| 1. Load | Systems of record → lakehouse raw | Copied as delivered, with load ID, timestamp, source file and row hash. The **feed manifest** records each feed as arrived, missing or late, with rows and criticality |
| 2. Curate | Raw → core | Every feed is curated before anything uses it: codes to names, advisor by effective date, mandate attached, rating direction, future planned cash flows with a committed flag, meeting status, 13 months of transactions, month-end balances, restrictions, fund look-through. The program rules release in force is pinned. Problems are logged in quarantine with a reason; values are not silently dropped |
| 3. Facts | Core → facts | Account positions are the value of record; an unknown security keeps its value as **unclassified**. Lots reconcile per position. Owned holdings (sum to assets) and exposure (direct + look-through, never added to assets) are separate tables. 12-month activity with average balances |
| 4. Features and checks | Facts → features | One row per account and household, with **completeness per measure** (unclassified share) and **dated liquidity** (funding gap). Program guidelines in four outcomes; missing inputs are **unknown** |
| 5. Evaluate | Features → `rule_eval` | Every rule on every household: status, measured value, threshold, missing inputs, rule version. An execution error is recorded, never read as "not flagged" |
| 6. Lifecycle and evidence | `rule_eval` → opportunity, evidence | Lifecycle against yesterday and the work items from the operational store. Evidence from approved templates as typed facts with **fact versions** |
| 7. Qualify, then rank | Opportunity + checks → qualification, ranked work | Advisory candidates on brokerage scope, eligibility, restrictions and economics; ranking after qualification |
| 8. Gate | Gold → gate results | G1–G11 (totals, unclassified share, lots, ownership, prices, fee tiers, product coverage, opportunity count band, sample households, critical feeds, rule execution) |
| 9. Stage | Gold → serving store | The night's set: household, book, evidence, **detail lots**, **screenable fields** (mandatory); CIO citations and meeting-prep drafts (optional; on failure, template text or no citation) |
| 10. Validate and activate | Serving store | Every mandatory dataset validated against the lakehouse; the manifest binds them to the snapshot; the alias moves for the whole set; the previous set is kept |
| 11. Refresh saved lists | Serving → operational store | Saved advisor lists re-run on the snapshot just published; joins and leaves recorded with the reason |

"""
s = s.replace(old_tbl, new_tbl)
rep("""| Chat | Same reads as the screen and calculations → typed facts → PII guard → model → validator → screen; trace to the operational store |""",
"""| Chat | The snapshot is resolved once for the turn → same reads as the screen and calculations → typed facts with versions → PII guard → model → validator → screen; turn, tool calls and trace to the operational store |
| Advisor list | Criteria checked against the field list → advisor confirms the reading → run on screenable fields of the pinned snapshot, entitled households only (live) → run and members to the operational store |""")
rep("""| Supervisory review | Supervisory record (operational store or archive) → lakehouse snapshot + program rules release + document versions it references |""",
"""| Supervisory review | Supervisory record + decision package (operational store or archive). Routine snapshots are used while kept; after retention, the decision package rebuilds the proposal on its own |""")
rep("""| Policy or program release | — | W | R (backtest) | — | — | — | — | — |""",
"""| Saved-list refresh (nightly) | — | — | — | R (screen fields) | — | R, W (lists, runs, members) | — | — |
| Advisor list run (day) | R (entitlements) | — | — | R (screen fields) | — | W (run, members, turn) | — | call (translation only) |
| Policy or program release | — | W | R (backtest) | — | — | — | — | — |""")

# ---------------------------------------------------------------- 6.4 trace
old = s[s.index("### 6.4 One record traced end to end"):s.index("### 6.5 Data model overview")]
new = """### 6.4 One record traced end to end

H001 Whitaker (made up), single-stock concentration on 27 November. These are the simulation's golden values, the same as the walkthrough.

| Step | Store | Record |
|---|---|---|
| Source | Systems of record | ACCT-1001 holds 3,200 shares of S-NORV at $255 = $816,000. Tax lots: L-1001-01, 2,000 shares, cost $90,000, bought 2014-03-10; L-1001-02, 1,200 shares, cost $252,000, bought 2026-06-02. ACCT-1001 also holds $2,000 of XYZOLD, which is not in the security master |
| Raw | Lakehouse | The same rows, with load ID LD-20261127-0215 and a row hash; the feed manifest shows positions, lots and look-through arrived |
| Facts | Lakehouse | `fact_account_position` ACCT-1001 / S-NORV = $816,000 (value of record); XYZOLD = $2,000, kind unclassified (logged in quarantine). `fact_lot`: L-1001-01 long-term, unrealized $420,000; L-1001-02 short-term, unrealized $54,000; the lots sum to the position |
| Exposure | Lakehouse | `fact_household_exposure` H001 / S-NORV: direct $816,000 + through the index fund $21,000 = **$837,000** (not added to assets) |
| Features | Lakehouse | Household assets **$3,538,250** (including the $2,000 unclassified, 0.06%); top exposure share 23.66% |
| Evaluation | Lakehouse | `rule_eval` concentration: flagged; measured 0.2366, threshold 0.10; no missing inputs; rule version 2 |
| Opportunity | Lakehouse | Amount at stake: $837,000 − 10% × $3,538,250 = **$483,175**; continuing since 2026-11-26; impact step 4, score 3.9, rank 4 in A100's book; policy release P-2026.11-r2 |
| Evidence | Lakehouse | Six typed facts: direct value $816,000, look-through $21,000, share 23.66%, line 10%, amount above the line $483,175, account holding $816,000. Each has a fact id (metric and subject) and a fact version (that value on that night) |
| Serving | Serving store | The H001 household document embeds the opportunity and its top evidence; full evidence in `evidence`; the complete lots in `detail_lot`, all under the S-20261127 manifest |
| Live state | Operational store | Work item WI-81 "in progress" is merged in at read time (recorded at $440,000; it resurfaces only if the amount moves more than 25%) |
| On screen | — | "S-NORV is 23.7% of household assets (line 10%) · $483,175 above · in progress", with "as of 2026-11-27" and the calculation context in Under the hood |

"""
s = s.replace(old, new)

# ---------------------------------------------------------------- 6.6 grains
rep("""| Household × security | `fact_household_position` (MV) | Concentration with one exposure definition |""",
"""| Household × security | `fact_household_position` | Owned holdings; sums to household assets |
| Household × underlying security | `fact_household_exposure` | Direct + look-through exposure for concentration; never added to assets |
| Account × transaction | `core.transaction` | Wash-sale window, commissions |
| Account × month-end | `core.balance_month_end` | Average-balance denominator for the commission ratio |
| Household × flow date | `core.planned_cashflow` | Dated liquidity |
| Household × rule × night | `rule_eval` | Every evaluation, flagged or not |""")
rep("""| Household | `household_features` (MV) | Rules, ranking, screens |""",
"""| Household | `household_features` (MV) | Rules, ranking, screenable fields; completeness per measure |""")

# ---------------------------------------------------------------- 6.7 rule corrections
rep("""| Bonds and CDs maturing | — | Planned withdrawals and liquidity needs (Q3) |""",
"""| Bonds and CDs maturing | **v3:** reinvestable proceeds net of any funding gap; the gap and its date shown in the reason | Q3a, Q3b, Q21 |""")
rep("""| Concentration | One exposure definition for predicate, amount and evidence | Threshold (Q2) |""",
"""| Concentration | One exposure definition (direct + look-through) for predicate, amount and evidence. **v3:** not evaluable when unclassified holdings pass the completeness line | Threshold (Q2) |""")
rep("""| Excess cash | — | Committed or intentional cash (Q3) |""",
"""| Excess cash | **v3:** cash above target net of committed withdrawals in the window; withdrawals use current cash first, so no dollar is counted twice | Q3a, Q3b |""")
rep("""| Allocation drift | Targets from `dim_mandate` when available | Mandate source (Q4) |""",
"""| Allocation drift | Targets from `dim_mandate` when available. **v3:** unclassified value counts as off target; not evaluable above the completeness line | Mandate source (Q4) |""")
rep("""| Tax-loss harvesting | `unrealized_loss_amount` (positive magnitude), taxable accounts only, restricted securities, 30-day repurchase window, minimum lot size | Minimums (Q2) |""",
"""| Tax-loss harvesting | `unrealized_loss_amount` (positive magnitude), taxable accounts only, restricted securities, 30-day repurchase window, minimum lot size. **v3:** unclassified lots excluded (no replacement can be chosen); reconciled lots only. The historical wash-sale check is not a promise about a future sale; the transition is checked again when proposed | Minimums (Q2); ownership scope for wash sales (V14) |""")

# ---------------------------------------------------------------- 6.8 lifecycle
rep("""**Live state** (dismissed, snoozed, in progress, notes) lives in the operational store. The client data service merges it at read time, so the book and client views agree immediately.""",
"""**Every evaluation is recorded first** (`rule_eval`); the opportunity is a consequence of it.

| Evaluation status | Opportunity |
|---|---|
| flagged | New or continuing |
| not_flagged (evaluated with complete inputs) | Resolved, if it was open |
| not_applicable | No longer eligible, if it was open |
| feed_unavailable | Data unavailable: the last known amount is carried, labeled, not re-evaluated |
| not_evaluable (inputs present but insufficient, including too much unclassified value) | Not evaluable; never resolved |
| error (the rule failed to run) | Carried as data unavailable; gate G11 holds the night |

Each record also has the measured value, the threshold, the missing inputs and the rule version, so "why was this flagged" and "why was this not checked" are both answerable.

**Live state** (dismissed, snoozed, in progress, notes) lives in the operational store. The client data service merges it at read time, so the book and client views agree immediately.

**One opportunity per household and rule (decided).** Individual stocks, bonds and lots are evidence rows inside it. Behaviors:
- **Dismissed or snoozed** items resurface when the amount moves more than 25% from the **amount recorded when the advisor acted**, or when the snooze ends.
- **Threshold changes** (a new policy release) re-evaluate everything; the opportunity's calculation context names the release, so the reason distinguishes a policy change from a client change.
- **Reassignment** to another advisor moves the opportunity with the household; work items stay with their history; the new advisor sees it from the next read (entitlement is live).
- **Zero-amount** opportunities (meetings, programs, CIO alignment) rank by urgency and actionability, not amount.""")

# ---------------------------------------------------------------- 6.9 serving collections
rep("""| `evidence` | household, rule | household ID |""",
"""| `evidence` | household, rule | household ID |
| `detail_lot` | household, account | household ID |
| `screen_field` | advisor (book projection for lists) | advisor ID |""")
rep("""| `serving_manifest` | snapshot | unsharded |""",
"""| `serving_manifest` | snapshot: every mandatory dataset with counts and checksums | unsharded |

The book view filters live suppressions and **backfills the page** from the ranked list, so a page of ten never comes back with gaps. A household document embeds the top evidence as an optimization; the full evidence collection stays the source.""")

# ---------------------------------------------------------------- 6.10 bullets
rep("""- **Valuation:** `fact_account_position` holds the value; `fact_lot` reconciles to it.
- **Household view:** `fact_household_position` adds account positions and look-through exposure up to the household, using one exposure definition for detection, sizing and evidence.""",
"""- **Valuation:** `fact_account_position` holds the value, including unclassified holdings; `fact_lot` reconciles to it.
- **Owned vs exposure:** `fact_household_position` holds what the household owns and sums to its assets; `fact_household_exposure` holds direct plus look-through exposure and is never added to assets.
- **Curated feeds:** planned cash flows, meetings, transactions, month-end balances and fund look-through are core tables, curated before use.
- **Feed manifest:** which feeds arrived, which rules they gate.""")
rep("""- **Opportunity rows** record:""", """- **Rule evaluations** (`rule_eval`) record every household × rule, with status, measured value, threshold and missing inputs.
- **Opportunity rows** record:""")
rep("""- **Evidence** rows are typed facts with a `fact_id`, which is what the model and the claim validator use.""",
"""- **Evidence** rows are typed facts with a `fact_id` (metric and subject) and a `fact_version_id` (that value on that night). Drafts, chat turns and proposals cite versions.
- **`ranked_work`** is built after qualification, with the component scores.""")
rep("""- **`serving_manifest`** publishes a complete, validated set or nothing.""",
"""- **`serving_manifest`** publishes a complete, validated set (documents, evidence, detail lots, screenable fields) or nothing.""")
rep("""- **Work items:** merged into the book and client views at read time.""",
"""- **Work items:** merged into the book and client views at read time.
- **Decision packages:** one per submitted proposal; rebuilds it without the snapshot.
- **Chat history:** sessions, turns (pinned snapshot, fact versions, citations) and tool calls.
- **Advisor lists:** saved lists, runs and members, with why a client left.""")

# ---------------------------------------------------------------- 6.11 source contracts (new subsection before section 7)
rep("""---

## 7. The calculation context and consistency""","""### 6.11 Source contracts (specified)

Each feed gets a contract; the feed manifest is its nightly record.

```yaml
feed: planned_cashflow
source_owner: financial_planning          # to confirm (Q3a)
delivery_mode: incremental
expected_delivery: "02:15 ET"
criticality: rule_specific                 # critical feeds hold the night; others degrade their rules
dependent_rules: [cash, maturing, advisory]
empty_file_means: no_planned_flows         # vs. "not delivered" — must be stated per feed
missing_feed_behavior: data_unavailable
schema_version: 1
```

The manifest distinguishes delivered-empty, missing, late, incomplete and schema-failed. A delivered empty file is a valid result only where the contract says so.

---

## 7. The calculation context and consistency""")

# ---------------------------------------------------------------- 7
rep("""**The promise:** identical inputs, versions and scenarios produce identical figures, and any difference between two figures can be explained from their contexts.""",
"""**The promise:** identical inputs, versions and scenarios produce identical figures, and any difference between two figures can be explained from their contexts.

**Fact versions.** A `fact_id` names a metric and subject (H001's direct S-NORV holding) and stays the same across nights. A `fact_version_id` names that value on that night. A chat answer, draft or proposal stores versions, so a 26 November citation still resolves to $800,000 after the 27 November value becomes $816,000.

**One snapshot per request.** A chat turn, a paged book view, an evidence drawer or a list run resolves the active snapshot once and passes it to every tool and service it calls. Entitlements are still checked live on every call. A publish in the middle of a turn can't mix two nights in one answer.

**Composite figures.** Each component of a composite figure is its own fact (direct holding, look-through, assets, line), so the figure can be recomputed from its evidence. For production, a `derived_fact` record (calculation id, formula version, input fact versions, source manifest) is specified for advisor-visible figures and approved workflows; we don't store billions of lineage edges for every aggregate.""")

# ---------------------------------------------------------------- 9 privacy + lists
rep("""**Privacy end to end:**""", """**Two chat records.** The walkthrough keeps the advisor's words and the answer shown; version 2 said only tokens are stored. Both are needed, for different readers:
- **Protected conversation record** (operational store): the advisor's words, the answer shown, the pinned snapshot, fact versions, citations and tool calls. Access-controlled, for supervision; retention by records policy (V12).
- **Model-safe history**: tokens only, used to carry a conversation to the model.

**Privacy end to end:**""")
rep("""- Model telemetry and error logs scrubbed.
""","""- Model telemetry and error logs scrubbed.

### 9.1 Advisor-built client lists

Advisors can type criteria ("clients more than 10 points off the CIO view with no meeting booked") and get a list of their own clients. This is not a firm opportunity: it is the advisor's own list, never ranked, never cited and never promoted automatically.

| Step | What happens |
|---|---|
| Translate | The model turns the words into the restricted rule language over the **published field list** (11 fields in the simulation). No SQL, no functions, no policy parameters, no personal attributes |
| Confirm | Atlas shows the reading in plain words; the run is refused if the advisor has not seen and confirmed it in the same conversation. Ambiguous requests get two readings to choose from (cash share vs idle cash after commitments) |
| Run | Deterministic, on the screenable fields of the pinned snapshot, for households the advisor covers today (read live). Results: matches, clients that couldn't be checked (with the missing field), and clients that meet the main condition but not the rest |
| Save and refresh | Saved lists re-run nightly after activation. Joins and leaves are recorded with the reason: no longer matches, data missing, or coverage ended (no financial values kept for that one) |
| Act | Work items, meeting prep or outreach drafts through the normal checks; never a trade |

**Tables:** `serving.screen_field`, `ops.saved_screen`, `ops.screen_run`, `ops.screen_member`. **One feature registry:** screenable fields are a controlled subset of the firm's features, with the same definitions. **At scale:** about 200M checks a night for 80,000 saved lists, evaluated in batch over each book's projection, not as point reads. **Open:** Q17–Q20.
""")

# ---------------------------------------------------------------- 10 CIO
rep("""| Superseded or withdrawn | Blocked from current recommendations immediately |""",
"""| Superseded or withdrawn | Blocked from current recommendations immediately: **v3:** a live withdrawal check at the moment of use (or withdrawal events), not only the nightly cache; the historical record of what was cited is kept |""")
rep("""**What the cache records:** content class, audience, entitlement scope, version, publish date, validity period and withdrawal status.""",
"""**What the cache records:** content class, audience, entitlement scope, version, publish date, validity period and withdrawal status. **Entitlement is checked per citation:** advisor-facing doesn't mean every advisor. Quantitative house-view tilts (used by the CIO alignment rule) and research citations are separate, versioned datasets.""")

# ---------------------------------------------------------------- 11.1 failure policy
rep("""**If anything fails, nothing activates.** Yesterday's complete set stays live and the team is alerted. Drafting and prefetch run after activation and never delay go-live.""",
"""**Failure policy by dataset and dependency.** Version 2 said "if anything fails, nothing activates", which contradicted the walkthrough (night 2 publishes without the rating feed). Version 3:

| Failure | Behavior |
|---|---|
| Account valuation doesn't reconcile, totals don't match, prices stale, fee tiers broken | **Block** (G1, G5, G6); yesterday's set stays live |
| Too much unclassified value across the firm (> 1%) | **Block** (G2): the security master feed is likely broken |
| Unclassified value in one household | **Degrade:** that household's classification rules are not evaluable |
| A critical feed missing | **Block** (G10) |
| A non-critical feed missing (ratings) | **Degrade:** publish; only the rules that need it are "data unavailable" |
| Fund look-through stale or missing | **Degrade:** concentration is "data unavailable" for affected households |
| A rule fails to run | **Block** (G11); recorded as error, never "not flagged" |
| A mandatory serving dataset incomplete (documents, evidence, detail lots, screenable fields) | **Block:** don't activate |
| Meeting-prep draft fails validation | **Degrade:** deterministic template text |
| CIO service unavailable | **Degrade:** valid cached citation, or none |

Degraded results are always labeled; nothing degraded is shown as complete.""")

# ---------------------------------------------------------------- 12
rep("""| Retention | Sessions, traces, proposals and records per recordkeeping policy (V12) |""",
"""| Retention | Two classes: **routine snapshots** (35 nights + month-ends, for replay and backtests) and **decision packages** (every submitted proposal, for the records period). A hash proves a record is unchanged; only the package can rebuild it after routine deletion. Sessions, traces, chat and records per recordkeeping policy (V12) |
| Submission | Idempotency key per proposal revision; retries can't create duplicates downstream; submission is reconciled with the downstream system |""")

# ---------------------------------------------------------------- 13 sizing
old = s[s.index("| Item | Estimate | Note |"):s.index("**Population first.**")]
new = """Figures from the capacity sizing document (assumption: **2.5 lots per holding**), with the storage improvements applied:

| Item | Estimate | Note |
|---|---|---|
| Positions / lots per night | 5B / 12.5B | 100M accounts × 50 holdings; 2.5 lots each |
| Lot throughput needed | 2.3–6.9M rows/s for a 90–30 minute pass | Benchmark in phase 1; change-only lots and positions |
| Households / features | ~40M | Upper bound until V1 |
| Rule evaluations | 13 rules: 520M `rule_eval` rows a night | All kept by value; 200 rules: 8B |
| Raw landing | ~21 GB a night (516 GB if every feed is full) | Change-only feeds |
| Lakehouse kept a year | ~5.1 TB (398 TB if every night is kept in full) | 35 nights + month-ends |
| Evidence | 400M rows a night, ~10 GB | Narrow rows |
| Serving store on disk | ~208 GB (both sets) | Detail lots stored once; screenable fields in household documents |
| Nightly serving writes | ~95M documents, ~17,600/s in 90 minutes | Bulk loads into staging collections |
| Serving reads | ~400 screen requests/s at steady peak; load-test to 10–12K point reads/s at market open | V4 |
| Operational store | ~254 GB hot; ~365 GB a year | Includes chat history and advisor lists |
| Saved-list checks | ~200M a night (80,000 lists × 2,500 clients) | Batch over each book's projection |
| Nightly drafts | ≤160,000 (cap 10 per advisor) | Fewer if templates take routine explanations (Q12) |
| CIO calls | ~120 a night; ~19,000 a day in chat | |

**Not all work is incremental.** Prices, the passage of time, maturity horizons and rolling transaction windows change results even when holdings don't. Plan for incremental input processing, efficient daily revaluation and periodic full reconciliation. Each rule already declares the feeds and features it needs: that is the start of the dependency registry that tells the engine what to recompute.

"""
s = s.replace(old, new)

# ---------------------------------------------------------------- 14 tests
rep("""| A historical proposal reconstructs fully | Supervisory record |""",
"""| A historical proposal reconstructs fully, also after routine data deletion | Decision package |
| An unknown security keeps its value; classification rules not evaluable above the line | Completeness per measure |
| A withdrawal due before a maturity is a funding gap on its date | Dated liquidity |
| Every household × rule is recorded; a rule error holds the night | Rule evaluation |
| A cited value resolves to the night it was shown | Fact versions |
| A publish during a chat turn doesn't mix nights | Snapshot pinning |
| A list runs only after its reading is confirmed; leave reasons are recorded | Advisor lists |""")
rep("""---

## 15. Open business questions""","""### 14.3 The assessment's tests (T01–T22) against the simulation

| Test | Status | Simulation test or gap |
|---|---|---|
| T01 Missing security classification | Covered | `test_unclassified_value_kept_in_assets` |
| T02 Direct and indirect exposure, no double count | Covered | `test_one_exposure_definition` |
| T03 Fund constituents unavailable | Partly | Feed-level only (look-through feed missing → data unavailable); per-fund staleness specified |
| T04 Multiple concentrated stocks | Declined | One opportunity per household and rule (4.1 response); each stock is an evidence row |
| T05 Lot quantity mismatch | Covered | `test_lot_reconciliation_break` |
| T06 Missing rating feed | Covered | `test_never_resolved_from_absence` |
| T07 Delivered empty vs missing | Partly | Manifest records rows; contract field specified (6.11) |
| T08 Withdrawal before maturity | Covered | `test_dated_liquidity_shortfall` |
| T09 Accounts with different mandates | Open | Household targets only (Q4) |
| T10 Concentration only in advisory | Covered | H004 in `test_all_expectations_and_gates` |
| T11 Mixed account eligibility | Open | Account-level qualification, phase 3 (4.1) |
| T12 Fee exception expires | Partly | Precedence tested; expiry mid-workflow not yet |
| T13 Snapshot changes during chat | Covered | `test_chat_turn_pins_one_snapshot` |
| T14 Detail-store publication fails | Partly | Lots validated in the manifest; no failure injection yet |
| T15 Late-arriving source correction | Open | Revision process to specify with source contracts |
| T16 Dismissal during the nightly build | Partly | Live merge at read time wins; no concurrency test |
| T17 Advisor assignment changes | Covered | `test_submit_revalidates_entitlement`, `test_list_entitlement_live` |
| T18 Proposal after routine deletion | Covered | `test_decision_package_survives_data_deletion` |
| T19 Saved list with missing inputs | Covered | `test_list_example_runs` |
| T20 CIO citation withdrawn intraday | Partly | Nightly withdrawal filtered; live check specified |
| T21 Replayed batch | Covered | `test_reproducible_documents` |
| T22 Threshold change vs client change | Partly | Policy release recorded in the context; reason wording not yet tested |

**Quality measures to track** besides run time: share of market value reconciled, share of exposure covered, rule evaluability, stale-data rate, false resolutions, duplicate opportunities, qualification false positives, evidence coverage, saved-list failures and replay success. A night can finish on time and still be financially wrong.

---

## 15. Open business questions""")

# ---------------------------------------------------------------- 15 questions
rep("""| Q3 | How do we recognize intentional or committed cash and planned withdrawals? Is the data available? | Cash and maturing flags may be wrong | A data source or an advisor-entered field | Cash, maturing rules | Those rules |""",
"""| Q3a | **Source:** who owns planned withdrawals and deposits, and is a committed or tentative flag delivered? | Without it, earmarked cash looks idle (H009) | A feed with a committed flag, or an advisor-entered field | Cash, maturing rules | Those rules |
| Q3b | **Semantics:** which flows count (committed only?), over what window, and in what order do cash and maturities fund them? | The simulation's choices are placeholders | Approved conventions | Liquidity calculation (6.7) | Those rules |""")
rep("""| Q16 | Which proposals need specialist or supervisor approval before submission? | Defines workflow states 6–8 | Approval matrix | Workflow (8) | **Yes, phase 4** |""",
"""| Q16 | Which proposals need specialist or supervisor approval before submission? | Defines workflow states 6–8 | Approval matrix | Workflow (8) | **Yes, phase 4** |
| Q17 | May advisors screen lists on age, and on which other personal attributes? | Required withdrawals need age; targeting seniors is sensitive | An allowed and blocked field list | Advisor lists (9.1) | Age-based lists |
| Q18 | Does a saved list used for outreach need supervisory review? | Outreach campaigns may be supervised | A review rule | Advisor lists, workflow | Outreach from lists |
| Q19 | Should lists screen on individual holdings? | Useful, but heavier and more sensitive | Yes or no; scope | Screenable fields | Holding-level lists |
| Q20 | Who decides when a popular list becomes a firm rule? | Lists must never become opportunities by accident | An owner and the release path | Rules (5.4) | No |
| Q21 | Is a funding gap (a committed withdrawal not covered on its date) its own opportunity or advisor task? | The simulation shows it as evidence and in the maturing reason only | Category and owner | Rules, ranking | No |""")
rep("""3. Q4, Q2 and Q3 (rule semantics).""", """3. Q4, Q2, Q3a and Q3b (rule semantics).
4. Q17 and Q18 (advisor lists).""")
rep("""4. The rest.""", """5. The rest.""")

# ---------------------------------------------------------------- 17 assumptions
rep("""| V2 | 2.5 accounts per household, 2.5 lots per holding | Profile one region | Data |""",
"""| V2 | 2.5 accounts per household, 2.5 lots per holding (used in every sizing figure) | Profile one region | Data |""")
rep("""| V13 | Detail read path: store vs portfolio API | Measure latency and payload for 400-lot accounts | Platform |""",
"""| V13 | Detail read path: store vs portfolio API (either way, pinned to the snapshot) | Measure latency and payload for 400-lot accounts | Platform |
| V14 | Ownership scope for wash-sale checks (taxpayer, household, accounts) | Tax review | Tax, Compliance |
| V15 | Unclassified-value line for classification rules (2% placeholder) | Backtest | Risk office |""")

# ---------------------------------------------------------------- 18 roadmap
rep("""| 1 · Financial data foundation | Account and lot facts, reconciliation, calculation context, lifecycle states, four-valued eligibility, population count, first benchmarks | Reproducible, correct figures; V1, V3 measured | — |""",
"""| 1 · Financial data foundation | Source contracts and feed manifest; account and lot facts with unclassified value kept; owned holdings vs exposure; dated liquidity; completeness per measure; every rule evaluation recorded; fact versions; decision packages; snapshot-consistent publication; population count; first benchmarks | Reproducible, correct figures; T01–T22 green or explicitly deferred; V1, V3 measured | Q3a, Q3b |""")
rep("""| 3 · Qualification | Brokerage-scope drivers, eligibility, economics as facts | Distinguish candidate from qualified | **Q1** |""",
"""| 3 · Qualification | Scope-aware features; account-level candidates; qualification per candidate and program; eligibility, suitability and economics separate | Distinguish candidate from qualified per account (T11) | **Q1** |""")
rep("""| 5 · Ask Atlas | Skills, tools, typed facts, claim and citation validation | Consistent with the workflow; release evals pass | Q9 |""",
"""| 5 · Ask Atlas | Skills, tools, typed facts with versions, claim and citation validation, snapshot pinning, advisor-built lists | Consistent with the workflow; release evals pass | Q9, Q17–Q19 |""")

# ---------------------------------------------------------------- 19 register
rep("""| # | Component | Status in v2 |
|---|---|---|""", """| # | Component | Status |
|---|---|---|""")
rep("""| D30 | Detail store (new) | **Added** — complete data for calculations |""",
"""| D30 | Detail store (new) | **Added** in v2 — complete data for calculations; **v3:** under the snapshot manifest |
| D31 | Opportunity identity | **v3: kept** at household × rule; per-stock or per-lot identity declined |
| D32 | Unclassified holdings | **v3: added** — value kept; completeness per measure |
| D33 | Dated liquidity | **v3: added** — funding gap by date; each dollar allocated once |
| D34 | Rule evaluation record | **v3: extended** — every evaluation with status, measure, threshold, missing inputs; G11 |
| D35 | Fact versions | **v3: added** — immutable citations |
| D36 | Snapshot per request | **v3: added** — chat turns, paged views, list runs |
| D37 | Decision packages | **v3: added** — second retention class |
| D38 | Failure policy | **v3: modified** — by dataset and dependency, not all-or-nothing |
| D39 | Advisor-built client lists | **v3: added** — restricted criteria, confirmation, nightly refresh |
| D40 | Chat records | **v3: modified** — protected conversation record plus model-safe history |""")
rep("""## 19. Decision register (version 2)""", """## 19. Decision register (version 3)""")

# ---------------------------------------------------------------- 20 traceability
rep("""**Not yet done:**
- The sample pipeline in the stages document still has the three confirmed code defects (downgrade direction, missing inputs passing checks, resolved from absence). They are specified here and will be fixed when the supporting documents are revised.""",
"""**Data pipeline assessment (8 December 2026):** every item is listed in section 2.1 with its response, the section here and the simulation test.

**Not yet done:**
- Specified but not built: source contracts (6.11), account-level qualification and the fee contract (4.1), `derived_fact` lineage (7), live CIO withdrawal check (10), submission idempotency (12).
- Open in the test map: T09, T11, T15 (14.3).
- The supporting documents (production sequence, MCP servers, opportunity engine stages) still describe version 2 and will be brought in line.""")

# image file names stay the same (diagrams were regenerated)
s = s.replace("](images/v2-", "](images/v2-")
open('/home/claude/v3/atlas-design-v3.md', 'w').write(s)
print(len(s.splitlines()), "lines")
