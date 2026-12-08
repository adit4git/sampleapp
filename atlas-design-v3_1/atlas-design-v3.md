# Atlas and Ask Atlas: consolidated design (version 3)

**Status:** revised after the data pipeline assessment of 8 December 2026. For review.
**Date:** 8 December 2026.

**This version replaces version 2.** It reconciles the design with the opportunity walkthrough (51 slides) and the DuckDB simulation, which now runs 55 release tests. Where the walkthrough had moved ahead of version 2 (feeds, tables, publication order, advisor lists), the design now describes what was built and tested. Where the pipeline assessment found real gaps, they are either fixed and proven in the simulation, specified here for a later phase, or recorded as declined with the reason. Section 2.1 lists every item.

**Golden values.** Figures in this document come from the simulation, so they match the walkthrough and the release tests. One change moved them slightly: a holding whose security is missing from the security master now keeps its $2,000 value (section 6.4), so H001's figures differ from version 2 by about $2,000 in assets and $200 in the concentration amount.

**Positioning.** Atlas is a **governed financial decision-support platform with an agentic interaction layer**. Deterministic code, versioned business rules and recorded approvals decide what is true and what is allowed. The agent helps the advisor find, understand and act on it.

**Open items:**
- **Business decisions** are not made in this document. They're listed in section 15 as open questions for the business owners.
- **Platform decisions** are listed in section 16.
- **Pending items** are marked **(Qn)** or **(PLn)** where they affect the design.

All households, names and figures in examples are made up.

---

## Contents

1. Product requirements recap
2. What changed in version 3 (and in version 2)
3. Architecture at a glance
4. Decision model: discover, qualify, decide, approve
5. Components and the decisions behind them
6. Data architecture (stores, flow, database diagrams)
7. The calculation context and consistency
8. The advisory workflow
9. Ask Atlas: agent, facts and validation
10. CIO research integration
11. Flows: nightly, screen, chat, proposal
12. Security, privacy and supervision
13. Scale and sizing
14. Quality: tests and targets
15. **Open business questions**
16. Open platform questions
17. Assumptions to validate
18. Roadmap
19. Decision register (version 3)
20. Review traceability

---

## 1. Product requirements recap

### 1.1 The problem

Advisors manage books of hundreds to thousands of households. They need to:
- **Find** what needs attention: concentrated stock, excess cash, drift, maturing bonds, downgrades, harvestable losses, missing cost basis, gaps against the CIO's house view, upcoming meetings.
- **Decide** whether acting is in the client's interest. The most valuable action, moving brokerage assets into the Advisory program, involves eligibility rules with owners in several teams, strategy choice, a tax-efficient transition, fee tiers and exceptions, and a proposal.
- **Explain and defend** every recommendation to the client and to supervision: the rule, the figures, the documents, the CIO view.

### 1.2 Users

| User | Needs |
|---|---|
| Advisor (primary) | What to act on today, why, and a guided way to do it correctly |
| Specialists (concentrated stock, tax), Operations, Compliance | Clear handoffs for the conditions they own |
| Supervisors | Reconstruct any recommendation and what was approved |
| Business owners of rules and programs | Change thresholds, guidelines and fees safely, without a code release |

### 1.3 Surfaces

| Surface | Purpose |
|---|---|
| **Book view** | Every opportunity type across the book, as a heat map and as ranked work |
| **Action center** (pending Q8) | Related signals grouped into prioritized advisor actions |
| **Client page** | One household: figures, opportunities with lifecycle state and evidence, CIO view, drafted summary |
| **Opportunity workflows** | Guided, state-driven steps. Advisory move: qualified → eligibility → strategy → plan → proposal → approvals |
| **Ask Atlas** | Assistant on every screen, aware of the screen, household and step. Answers from the same services, with sources |
| **Under the hood** | Shows how each part was produced (calculated, published, drafted) and what the model saw |

### 1.4 Functional requirements

| ID | Requirement |
|---|---|
| FR1 | Detect opportunity signals for every household nightly, with evidence at lot, position, account or record level |
| FR2 | **Qualify** advisory opportunities before recommending them: relevance to convertible assets, eligibility, restrictions, economics, objectives (criteria: Q1) |
| FR3 | Evaluate program eligibility with four outcomes (eligible, ineligible, conditional, unknown), each with an owner and evidence |
| FR4 | Compare strategies by availability first, then fit, with reasons for any that aren't available |
| FR5 | Calculate the tax-efficient transition (budget, losses first, short-term lots waiting, items outside the budget) |
| FR6 | Calculate program fees from the schedule or an approved exception, with precedence (Q10) |
| FR7 | Run the advisory workflow as explicit states, where changes invalidate dependent work |
| FR8 | Prepare proposals; confirmation, approvals and submission are server-controlled, separate events |
| FR9 | Answer questions in context, with figures from services and cited sources |
| FR10 | Prefetch and cite CIO content from the CIO research service, respecting content class, freshness and withdrawal |
| FR11 | Draft text only where it helps (meeting prep); use templates for routine explanations (Q12) |
| FR12 | Track advisor actions (dismiss, snooze, in progress), shown immediately everywhere |
| FR13 | Let business owners release rule and program changes through a governed lifecycle |
| FR14 | Reconstruct any past recommendation: data, versions, documents and approvals |

### 1.5 Non-functional requirements

| ID | Requirement |
|---|---|
| NFR1 | **Scale:** 16,000 advisors; 100M accounts (population served to be confirmed, V1); ~50 holdings per account |
| NFR2 | **Screens work without the model or the agent runtime** (deterministic path) |
| NFR3 | **Consistency:** identical inputs, versions and scenarios give identical figures; differences are explainable |
| NFR4 | **Privacy:** client identity never reaches the model; minimum context per task; enforced across logs, traces, caches and drafts |
| NFR5 | **Authorization** on current entitlements at the domain-service boundary, identical for every adapter |
| NFR6 | **Auditability:** immutable supervisory records with the full calculation context |
| NFR7 | **Freshness:** nightly snapshot with an "as of" date; live operational state merged at read time |
| NFR8 | **Quality gates:** nothing activates unless the blocking gates and serving validation pass; nothing is half-published; degraded results are labeled (11.1) |
| NFR9 | **Measurable targets:** latency, availability, accuracy, leak and claim-validation targets in the release path (section 14) |

### 1.6 Principles

1. **Figures come from code.** The model writes prose around typed facts and is validated against them.
2. **Discovery is not a recommendation.** Signals are screened, then qualified, then decided by the advisor.
3. **The advisor decides; the server records.** Confirmation and approvals are issued and checked by services, never by the browser or the agent.
4. **Every figure carries its context:** snapshot, versions, scenario.
5. **Rules belong to the business**, released through a governed lifecycle. Engineering owns executable logic.
6. **Client identity never reaches the model.**
7. **The console works when the model or runtime doesn't.**

### 1.7 Out of scope

- CIO corpus ingestion, search and summaries (the CIO research team owns them).
- Client-facing channels (Atlas is advisor-facing).
- The downstream proposal system itself (Atlas submits to it).

---

## 2. What changed in version 3 (and in version 2)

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
| 12 Tests T01–T22 | **Mapped.** 11 covered, 7 partly covered, 3 open, 1 declined (T04) | 14.3 | — |

### 2.2 Changes in version 2 (kept for reference)

| Area | Version 1 | Version 2 | Review ref. |
|---|---|---|---|
| Decision model | Rules flag opportunities | **Discover → qualify → decide → approve**; qualification is deterministic, in the advice engine | R1–R3 |
| Execution paths | Every screen through the agent runtime | **Separate deterministic action path** with shared enforcement (pending PL1; fallback conditions defined) | R15 |
| Workflow | Tool preconditions only | **Workflow state machine**; changes invalidate downstream work | R14 |
| Model output checks | Every $ and % must appear in the input | **Typed facts with fact IDs**; claim-to-fact association; citation support; templates for client-facing figures | R13 |
| Confirmation | Token issued by the SPA | **Confirmation service**: single-use, bound to the content hash and revision; approvals separate | R31 |
| Consistency claim | "Can't disagree" | **Calculation context** on every figure; as-published, what-if and current actionable views | R19 |
| Publication | Text said publish after switch | **Stage → validate → manifest → atomic activation of the whole set → keep previous** | R16 |
| Data grain | Household positions summed from lots | **Account positions as valuation source**; account features; lots reconciled | R17 |
| Detail reads | Implicit | **Detail store** for full lot inventories; evidence cap is display-only | R18 |
| Live state | Nightly suppression only | **Live merge** of work items at read time | R20 |
| Lifecycle | Absent flag = resolved | Resolved / no longer eligible / **data unavailable** / **not evaluable** | R21 |
| Eligibility | Missing data could pass | **Four outcomes; missing input = unknown** | R24 |
| Rules | Predicates and evidence as SQL | **Restricted expression language, evidence templates, three change levels** | R22 |
| Policy releases | Versions | **Release lifecycle** with approvals, scheduling, whole-release rollback | R23 |
| Program documents | Current only | **Immutable versions**; replay uses the version in force | R25 |
| CIO cache | 7-day fallback for all | **Content classes** with their own freshness; withdrawal blocks use | R36 |
| Drafts | Nightly model drafts | **Templates by default**; model for meeting prep; semantic invalidation | R37, R38 |
| Ranking | Share of household with floors | **Separate dimensions**; "amount at stake" vs "assets evaluated" | R12 |
| Authorization | At gateways and servers | **At the domain-service boundary**, current entitlements, REST = MCP | R34 |
| Supervision | Traces | **Separate supervisory record** alongside Under the hood | R35 |
| Data stores and flow | Spread across documents | **Store inventory, end-to-end flow, read/write map and a traced record** (6.1–6.4) | — |
| Database design | One data model diagram | **Five entity-relationship diagrams** with columns, keys and relationships (6.10) | — |
| Rule-specific fixes | | Downgrade direction; one exposure definition; loss magnitude naming; exact missing basis; meeting status; commission denominator; misalignment score | R4–R11 |

---

## 3. Architecture at a glance

![Layers](images/v2-1-layers.png)

| Layer | What it does |
|---|---|
| 1 · Advisor experience | React SPA: book view, client page, workflow, Ask Atlas, Under the hood |
| 2 · Identity and edge | PKCE sign-in; a backend-for-frontend or sender-constrained tokens (PL2); gateways for token checks and rate limits |
| 3 · Execution paths | **Deterministic action path** for screens and workflow steps. **Ask Atlas agent** for chat (chat tier) and nightly batch (drafting tier) |
| 4 · Shared enforcement | Current entitlements; calculation context binding; PII guard on model calls; audit and supervisory records. Identical for REST and MCP |
| 5 · Domain services | Client data, advice engine, workflow, program documents (Atlas-owned); CIO research service (other team) |
| 6 · Data | Serving store, detail store, operational store, lakehouse, program rules and documents, systems of record |

---

## 4. Decision model: discover, qualify, decide, approve

![Decision model](images/v2-2-decision-model.png)

| Stage | Who or what | Output |
|---|---|---|
| **Discover** | Nightly opportunity engine, deterministic | Atomic signals with amount at stake, assets evaluated, evidence, completeness and lifecycle state |
| **Qualify** | Advice engine, deterministic, business-owned criteria (Q1) | Candidate / qualified / conditional / not appropriate / unknown, each with reasons and economics as facts |
| **Decide** | Advisor, with the workflow and Ask Atlas | Choices recorded in workflow states |
| **Approve and submit** | Workflow and confirmation services | Confirmation, approvals, submission, client signature, supervisory record |

**Qualification for the advisory move.** The checks are engineering's; the criteria and thresholds are the business's (Q1):

| Check | Computed as |
|---|---|
| Relevance | Drivers measured on **brokerage scope only**: drift, concentration, cash, downgrades or losses in brokerage accounts, not elsewhere in the household |
| Eligibility | Program guidelines, four-valued, per account and household |
| Restrictions | Account restrictions, insider holdings, excluded products |
| Economics | Today's cost of the convertible assets (commissions on an average balance, fund expenses) against the estimated program cost on the same assets, as **facts**, not a verdict |
| Objectives | Client objectives and mandate, where available (Q4) |

**Example the design must handle.** This is the reviewer's test, kept as a release test:
- **The household:** a $2M household with $800K brokerage and $1.2M advisory. Its $500K concentrated stock sits in the **advisory** account. Brokerage commissions are $500 a year.
- **Discovery** flags concentration.
- **Qualification** finds that no brokerage driver relates to the concentration, and records the economics as facts: about $6,800 estimated program fee against $500 of commissions. The outcome is **not qualified**, or **conditional** if the business criteria allow other benefits (Q1).

**Prioritization:**
- **Dimensions:** materiality (impact step), urgency, actionability and evidence confidence, kept as separate deterministic fields with the score and rank. These four are built. Client relevance is added if Q7 asks for it (weights: Q7).
- **Order:** ranking runs after qualification, so an unqualified conversion can't outrank genuine work.
- **Amounts:** each category's amount means something different (exposure above a line, convertible assets, losses, cash). They are never added across categories; the book shows them per category.
- **Categories:** signals are grouped as investment, risk and compliance, tax planning, program, or advisor task (Q6, Q15).
- **The model never decides priority.**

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

---

## 5. Components and the decisions behind them

Each component lists the decision, why, what changed in version 2, and what's still open. **Given** means a constraint from product or platform owners; **Recommended** means our proposal.

### 5.1 Agent and execution

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Agent shape (D1) | One Ask Atlas agent definition: chat and batch. Screens and workflow steps run on a **separate deterministic action path** that calls the same domain services through the same enforcement · Given, modified | One source of truth comes from shared services and context, not one execution path. Screens must survive a runtime incident | Separate path recommended | **PL1.** If the platform requires one path: separate action capacity and queues, circuit breakers, tested fallback |
| Agent structure (D2) | One loop; skills for procedure; tools for facts and enforcement; subagents only for parallel or verification work · Recommended | Shared context, fewer handoffs, testable | **Workflow state machine** owns regulated transitions; the agent navigates them | — |
| Model's role (D3) | Prose only, from **typed facts**; claims cite fact IDs; templates for client-facing figures and disclosures · Recommended | Numbers that exist in the input can still be attached to the wrong metric | Typed facts, claim association, citation support | — |
| Model tiers (D10) | Chat tier; drafting tier; cached prefixes · Recommended | Cost and throughput where quality allows | Drafting limited to meeting prep by default | Q12 |

### 5.2 Front end, identity and edge

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Front end (D5) | React SPA on the container platform · Given | Firm standard; streaming UI | — | — |
| Sign-in (D6) | PKCE with the identity provider; short-lived tokens · Given | Standard for public clients | Evaluate a **backend-for-frontend** and sender-constrained tokens; the client-ID check alone doesn't stop replay | PL2 |
| Edge (D7) | Gateways validate tokens, client ID and rate limits · Given | One place for edge checks | Authorization moves to the services too (5.3) | PL4 (streaming) |

### 5.3 Enforcement and services

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Shared enforcement (D9, D11) | Entitlements, calculation context, PII guard, audit, applied to every path · Recommended | One set of controls whatever the entry point | **Authorization at the domain-service boundary** using current entitlement data; identical for REST and MCP | PL3 (token exchange) |
| MCP gateway (D11) | Token exchange per server; tool allowlist per mode · Given, with per-mode allowlist recommended | Least privilege per hop | Gateways are an extra layer, not the only check | PL3 |
| Domain services (D12, D13) | Client data, advice engine, workflow, program documents; one library each with REST and MCP front doors · Recommended | Separate read, calculate, write and search; screens and chat run identical code | Advice engine gains `qualify_opportunity`; workflow gains the state machine and confirmation service | — |
| Program documents (D14) | Atlas-owned search over term sheets, brochure, conversion rules · Recommended | Must cite exactly; versions tied to program rules | **Immutable versions**; guidelines link to document version and section | — |
| CIO content (D15) | From the CIO research service over A2A or MCP; nightly prefetch per topic · Given, with prefetch recommended | Not our corpus; fewer live calls | **Content classes** with freshness, audience, validity, withdrawal | Q9 |

### 5.4 Rules

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Rule values (D16) | Policy releases and the program rules domain, effective-dated and pinned per calculation · Recommended | Business owns values; replayable | **Release lifecycle:** draft → approved → scheduled → effective → retired; whole-release rollback; impact backtest; in-flight workflows revalidated | Q10 |
| Rule logic (D17) | Rule registry over approved features · Recommended | New signals without code changes | **Restricted expression language and evidence templates**, not arbitrary SQL. Three change levels: parameter (business approval + backtest), composition (approved expression + automated tests), new capability (engineering release) | Q2, Q14 |

### 5.5 Data and stores

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Opportunity engine (D18) | Nightly batch in the lakehouse · Recommended | Book-wide screening at 12.5B lots can't run per request | Benchmark in phase 1; incremental recompute by changed household, security or policy, with periodic full runs | — |
| Data layers (D19) | Raw → conformed → facts → features → gold · Recommended | Each layer one job; replayable | **Account-position fact as valuation source**; account features; one exposure definition | — |
| Layout (D20) | Partition by snapshot; bucket by household · Recommended | Household-local work, rerun per bucket | Validate partitioning, skew and joins on the chosen engine | — |
| Go-live (D21) | Gates, then atomic activation · Recommended | Never show a partial night | **Stage → validate serving → manifest → activate the whole set → keep previous** | — |
| Serving store (D22) | MongoDB serving cluster · Recommended (confirms preference) | Keyed lookups at 10K+/s | **Shard keys per collection by access pattern**; measured sizing; manifest | V1, V4 |
| Detail store (new) | Indexed store or authoritative portfolio API for full lot inventories, restrictions and exceptions · Recommended | Calculations need complete data, not display extracts | **v3:** published with the same snapshot and manifest as the documents; activation requires it | V13 |
| Operational store (D23) | Separate MongoDB cluster · Given, separation recommended | Daytime writes isolated from nightly loads | Adds workflow state, confirmations, approvals, supervisory records; **live merge** with serving data | — |

### 5.6 Trust and operations

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Transparency (D25) | Under the hood for advisors · Recommended | Trust and debugging | **Separate immutable supervisory record** for reconstruction | — |
| Quality (D26) | Evals in the release path; switches per path and mode · Recommended | Prompts, rules and tools all change behavior | **Quantified targets** (section 14) | Q13 |
| Nightly drafting (D24) | Selective drafting, staged with the night's set before activation · Recommended | Bounded cost; drafts carry the same snapshot; a failed draft falls back to a template and never blocks go-live | **Templates by default**, model for meeting prep; semantic invalidation; drafts carry context and validity | Q12 |
| Outside accounts (D27) | Isolated server and upload store (phase 2) · Recommended | Raw statements are the most sensitive data | — | — |

---

## 6. Data architecture

This section covers, in order:
- **Where data lives (6.1):** each data store.
- **How data moves (6.2):** the end-to-end flow.
- **Which flow touches which store (6.3).**
- **One record traced end to end (6.4).**
- **Then the detail:** grains, rule corrections, lifecycle, serving collections, and the database diagrams for each store (6.5–6.10).

### 6.1 Data stores

| Store | Technology | Holds | Written by (when) | Read by | Kept | Size (estimate) |
|---|---|---|---|---|---|---|
| **Systems of record** | Firm systems (not Atlas) | CRM, accounts, positions, lots, transactions, security master, ratings, compliance lists, targets and mandates, performance, **entitlements** | Their owners | Nightly extracts; **entitlements read live** by the enforcement layer | Their policy | — |
| **Program rules and documents** | Lakehouse tables + document store | Program rules releases (programs, guidelines, fees, exceptions, strategies, product eligibility, overlay rules); immutable program document versions | Program management, through the release lifecycle (draft → effective) | Nightly build; advice engine by day; supervision | **Every version, permanently** | Small |
| **Lakehouse — raw** | Lakehouse | `raw_*` exactly as delivered + load metadata; **feed manifest** (arrived, missing, late, rows, critical); quarantine log | Nightly load (≈02:00) | Core (curated) layer; replay | Per recordkeeping policy (V12) | ~21 GB a night with change-only feeds (516 GB in full) |
| **Lakehouse — core, facts, features, gold** | Lakehouse | Core: every feed curated (households, accounts, securities, targets, planned cash flows, meetings, transactions, restrictions, fund look-through, month-end balances, performance, benchmarks, house view). Facts: account positions, lots, owned holdings, exposure, activity. Features and program checks. Gold: rule evaluations, opportunities, evidence with fact versions, qualification, ranked work, book summary | Nightly build, after raw | Publish step; replay; backtests; analytics | 35 nights + month-ends (routine snapshots). Decisions are kept in decision packages instead | ~5.1 TB a year with the sizing improvements (12.5B lots) |
| **Serving store** | MongoDB cluster 1 | household, book (ranked work), evidence, detail lots, screenable fields, drafts, citation cache, serving manifest | Publish step: staged and validated with the night's drafts and citations, then activated as one set | Deterministic path; agent tools; list tool | Current set + previous set | ~208 GB on disk (both sets); ~95M writes a night |
| **Detail store** | To choose by measurement (V13): an indexed store or the firm's portfolio API | Complete lots, restrictions and fee exceptions per account, for the same snapshot as the documents | Publish step, under the same manifest (or the source system, if an API, pinned by snapshot id) | Advice engine calculations only | Current snapshot | ~338 GB raw for brokerage lots stored once (sizing document) |
| **Operational store** | MongoDB cluster 2 | Work items, workflows and events, proposals, confirmations, approvals, supervisory records, **decision packages**, **chat sessions, turns and tool calls**, **saved lists, list runs and members**, traces | Daytime services (workflow service only, for business writes); the agent for traces and chat; the list tool; the nightly list refresh | Client data service (live merge); nightly lifecycle; workflow; supervision | Traces 90 days hot, then archived; decision packages and supervisory records for the records period (V12) | ~254 GB hot (sizing document) |
| **CIO research service** | Other team | CIO publications, citations, summaries | CIO research team | Nightly prefetch (into the serving store's citation cache); chat | Theirs | — |
| **Model endpoint** | Model platform | **Nothing** — tokens in, text out | — | Agent (chat), batch (drafts) | Must not retain (to confirm, V8) | — |

**Rules that hold across stores:**
- **Names and identifiers** never leave the systems of record, lakehouse, serving store and operational store toward the model; everything else uses IDs and tokens.
- **Business writes** by day go only through the workflow service to the operational store. Nothing writes to the serving store by day.
- **Entitlements** are always read live, never from a snapshot.
- **Every record** written by a calculation carries its calculation context (section 7).

### 6.2 Data flow

**Summary:**

![Data stores and flow](images/v2-0-data-flow.png)

#### Nightly data flow, store by store

Cylinders are stores, boxes are processing steps, diamonds are checks. Labels on arrows say what happens to the data in that hop.

![Nightly data flow](images/df-1-nightly.png)

**Night (≈02:00–07:00):**

| Step | From → to | What happens to the data |
|---|---|---|
| 1. Load | Systems of record → lakehouse raw | Copied as delivered, with load ID, timestamp, source file and row hash. The **feed manifest** records each feed as arrived, missing or late, with rows and criticality |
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

#### Daytime data flow, store by store

![Daytime data flow](images/df-2-daytime.png)

**Day:**

| Flow | Data movement |
|---|---|
| Screen load | Serving store (active set) + operational store (live work items), merged by the client data service; entitlements read live |
| What-if or workflow calculation | Detail store + program rules (version in force) → advice engine → result with calculation context; trace to the operational store |
| Chat | The snapshot is resolved once for the turn → same reads as the screen and calculations → typed facts with versions → PII guard → model → validator → screen; turn, tool calls and trace to the operational store |
| Advisor list | Criteria checked against the field list → advisor confirms the reading → run on screenable fields of the pinned snapshot, entitled households only (live) → run and members to the operational store |
| Advisor action (dismiss, snooze, progress) | Operational store, immediately visible through the live merge |
| Proposal | Workflow service writes workflow events, proposal, confirmation, approvals and the supervisory record to the operational store; the proposal is submitted downstream |
| Supervisory review | Supervisory record + decision package (operational store or archive). Routine snapshots are used while kept; after retention, the decision package rebuilds the proposal on its own |

### 6.3 Which flow reads and writes which store

**R** = reads, **W** = writes, **—** = not touched.

| Flow | Systems of record | Program rules and docs | Lakehouse | Serving store | Detail store | Operational store | CIO service | Model |
|---|---|---|---|---|---|---|---|---|
| Nightly build | R | R | W | — | — | R (work items) | — | — |
| Publish and activate | — | — | R | W | W | — | — | — |
| CIO prefetch | — | — | — | W (cache) | — | — | R | — |
| Nightly drafting | — | — | — | R, W (drafts) | — | W (traces) | — | call |
| Screen load | R (entitlements) | — | — | R | — | R | — | — |
| What-if calculation | R (entitlements) | R | — | R | R | W (trace) | — | — |
| Chat turn | R (entitlements) | R | — | R | R | W (trace) | R (if not cached) | call |
| Dismiss or snooze | R (entitlements) | — | — | — | — | W | — | — |
| Workflow step and proposal | R (entitlements) | R | — | R | R | W | — | — |
| Saved-list refresh (nightly) | — | — | — | R (screen fields) | — | R, W (lists, runs, members) | — | — |
| Advisor list run (day) | R (entitlements) | — | — | R (screen fields) | — | W (run, members, turn) | — | call (translation only) |
| Policy or program release | — | W | R (backtest) | — | — | — | — | — |
| Supervisory review | — | R (versions) | R (snapshot) | — | — | R | — | — |
| Analytics and backtests | — | R | R | — | — | R (archived traces) | — | — |

### 6.4 One record traced end to end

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
| Live state | Operational store | Work item WI-81 "in progress" (recorded at $440,000 when the advisor acted) is merged in at read time |
| On screen | — | "S-NORV is 23.7% of household assets (line 10%) · $483,175 above · in progress", with "as of 2026-11-27" and the calculation context in Under the hood |

### 6.5 Data model overview

![Data model](images/v2-3-data-model.png)

### 6.6 Grains

| Grain | Table | Used for |
|---|---|---|
| Account × security | `fact_account_position` (**authoritative value**) | Eligibility, conversion scope, fees, restrictions |
| Account × security × lot | `fact_lot` (reconciled to account positions per asset type) | Tax: harvest, gains, basis, transition |
| Household × security | `fact_household_position` | Owned holdings; sums to household assets |
| Household × underlying security | `fact_household_exposure` | Direct + look-through exposure for concentration; never added to assets |
| Account × transaction | `core.transaction` | Wash-sale window, commissions |
| Account × month-end | `core.balance_month_end` | Average-balance denominator for the commission ratio |
| Household × flow date | `core.planned_cashflow` | Dated liquidity |
| Household × rule × night | `rule_eval` | Every evaluation, flagged or not |
| Account | `account_features` | Convertible value, cost today, eligibility inputs |
| Household | `household_features` (MV) | Rules, ranking, screenable fields; completeness per measure |

### 6.7 Rule-level corrections

| Rule | Correction | Open business input |
|---|---|---|
| Downgraded holdings | Flag only transitions **down** each rating type's scale | — |
| Bonds and CDs maturing | **v3:** reinvestable proceeds net of any funding gap; the gap and its date shown in the reason | Q3a, Q3b, Q21 |
| Concentration | One exposure definition (direct + look-through) for predicate, amount and evidence. **v3:** not evaluable when unclassified holdings pass the completeness line | Threshold (Q2) |
| Excess cash | **v3:** cash above target net of committed withdrawals in the window; withdrawals use current cash first, so no dollar is counted twice | Q3a, Q3b |
| Allocation drift | Targets from `dim_mandate` when available. **v3:** unclassified value counts as off target; not evaluable above the completeness line | Mandate source (Q4) |
| Behind benchmark | — | Benchmark, period, attribution, purpose (Q5) |
| Tax-loss harvesting | `unrealized_loss_amount` (positive magnitude), taxable accounts only, restricted securities, 30-day repurchase window, minimum lot size. **v3:** unclassified lots excluded (no replacement can be chosen); reconciled lots only. The historical wash-sale check is not a promise about a future sale; the transition is checked again when proposed | Minimums (Q2); ownership scope for wash sales (V14) |
| Large embedded gains | — | Investment or tax-planning category (Q15) |
| Missing cost basis | Lot-level value of lots without basis (the code already does this; spec wording fixed) | — |
| Meetings | Exclude cancelled and completed; future only | Opportunity or task (Q6) |
| Off the house view | `cio_misalignment` with a defined scale | Mandate respect (Q4) |
| Program opportunities | — | Count rule vs relevance ranking (Q14) |
| Brokerage → Advisory | Brokerage-scope drivers; commissions over the average balance; then qualification | Benefit criteria (Q1) |

### 6.8 Lifecycle states

| State | Meaning |
|---|---|
| New / continuing | Flagged today; first seen today or earlier |
| Resolved | Evaluated with complete inputs and no longer flagged |
| No longer eligible | Evaluated; the household no longer fits the rule's scope |
| Data unavailable | An input feed was missing or failed a gate. The flag carries forward, labeled |
| Not evaluable | Inputs present but insufficient (e.g. no cost basis for a tax rule) |

**Every evaluation is recorded first** (`rule_eval`); the opportunity is a consequence of it.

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
- **Zero-amount** opportunities (meetings, programs, CIO alignment) rank by urgency and actionability, not amount.

### 6.9 Serving store collections

| Collection | Dominant access | Shard key to validate |
|---|---|---|
| `household` | household ID | household ID (hashed) |
| `book` | advisor or team | advisor or team ID |
| ranked work | advisor or team, rule, priority | advisor or team ID + rule |
| `evidence` | household, rule | household ID |
| `detail_lot` | household, account | household ID |
| `screen_field` | advisor (book projection for lists) | advisor ID |
| `household_draft` | household, snapshot, type | household ID |
| `cio_citation_cache` | topic, document version | unsharded (small) |
| `serving_manifest` | snapshot: every mandatory dataset with counts and checksums | unsharded |

The book view filters live suppressions and **backfills the page** from the ranked list, so a page of ten never comes back with gaps. A household document embeds the top evidence as an optimization; the full evidence collection stays the source.

### 6.10 Database diagrams

**The overview in 6.5** shows where each table sits. **The five diagrams below** are the database designs: columns, types, keys (PK, FK) and relationships, with the cardinality on each line.

Conventions:
- **Lakehouse tables** are keyed by snapshot, so every night is kept and can be replayed.
- **Program rules tables** are keyed by release version.
- **Serving store collections** are MongoDB documents; "embeds" means a sub-document inside the parent, not a separate collection.

#### 6.10.1 Lakehouse: accounts, positions, lots and features

![Core entities](images/er-1-core.png)

- **Valuation:** `fact_account_position` holds the value, including unclassified holdings; `fact_lot` reconciles to it.
- **Owned vs exposure:** `fact_household_position` holds what the household owns and sums to its assets; `fact_household_exposure` holds direct plus look-through exposure and is never added to assets.
- **Curated feeds:** planned cash flows, meetings, transactions, month-end balances and fund look-through are core tables, curated before use.
- **Feed manifest:** which feeds arrived, which rules they gate.
- **Mandate:** `dim_mandate` is nullable until the source of effective targets is agreed (Q4).
- **Downgrades:** `rating_rank` and `prev_rating_rank` on `dim_security` make the direction of a rating change explicit.

#### 6.10.2 Lakehouse: program rules

![Program rules](images/er-2-program-rules.png)

- **Versioning:** every program rules table is part of one release (`program_rules_release`), activated and rolled back as a whole.
- **Guidelines:**
  - each guideline points to the program document version and section it comes from;
  - each produces `program_check` rows per household or account, with four outcomes.
- **Fee exceptions:** carry scope and precedence over the schedule (values: Q10).

#### 6.10.3 Lakehouse: rules, opportunities and qualification

![Opportunities](images/er-3-opportunity.png)

- **Rule evaluations** (`rule_eval`) record every household × rule, with status, measured value, threshold and missing inputs.
- **Opportunity rows** record:
  - the rule version and policy release they used;
  - both the amount at stake and the assets evaluated;
  - the lifecycle state;
  - the ranking dimensions as separate fields.
- **Evidence** rows are typed facts with a `fact_id` (metric and subject) and a `fact_version_id` (that value on that night). Drafts, chat turns and proposals cite versions.
- **`ranked_work`** is built after qualification, with the component scores.
- **`qualification`** holds the outcome for each household and program, with the economics as facts and the full calculation context.
- **`serving_manifest`** publishes a complete, validated set (documents, evidence, detail lots, screenable fields) or nothing.

#### 6.10.4 Serving store (MongoDB cluster 1)

![Serving store](images/er-4-serving.png)

- **Shard keys:**
  - `household` is keyed by household ID, hashed;
  - `book` by advisor or team;
  - `evidence` by household.

  Each is to be validated in the load test (V4).
- **Embedded parts:** opportunities, program status and the top 5 evidence rows sit inside the household document, so a client page is one read.
- **Detail store:** calculations read the complete lot inventory there, never the capped display evidence (V13).
- **Drafts:** carry their fact IDs, citation IDs, calculation context and validity.

#### 6.10.5 Operational store (MongoDB cluster 2)

![Operational store](images/er-5-operational.png)

- **Workflows:** `workflow` holds the current state and revision. `workflow_event` records each transition and what it invalidated.
- **Confirmations:** single-use and bound to a proposal's content hash and revision. Approvals are separate rows by type.
- **Supervisory records:** immutable (hashed) records that reference the facts, document versions, approvals and traces behind a proposal.
- **Work items:** merged into the book and client views at read time.
- **Decision packages:** one per submitted proposal; rebuilds it without the snapshot.
- **Chat history:** sessions, turns (pinned snapshot, fact versions, citations) and tool calls.
- **Advisor lists:** saved lists, runs and members, with why a client left.

### 6.11 Source contracts (specified)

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

## 7. The calculation context and consistency

Every calculation result, fact and draft carries:

```yaml
calculation_context:
  household_id: HH-001
  snapshot_id: S-20261127
  policy_release: PP-2026.11-r2
  program_rules_version: PR-2026.11
  rule_registry_version: RR-18
  calculation_engine_version: CE-4.2
  workflow_revision: 7
  scenario_id: SC-002        # absent for the published view
  source_manifest_id: SM-123
```

**Three legitimate views:**

| View | When | Label shown |
|---|---|---|
| As published | Book view, client page | "As of [snapshot date]" |
| What-if scenario | Advisor or Ask Atlas changes an assumption | "Scenario: [change]" |
| Current actionable | Before confirmation and submission: refreshed inputs, current entitlements and versions in force | "Revalidated [time]" |

**The promise:** identical inputs, versions and scenarios produce identical figures, and any difference between two figures can be explained from their contexts.

**Fact versions.** A `fact_id` names a metric and subject (H001's direct S-NORV holding) and stays the same across nights. A `fact_version_id` names that value on that night. A chat answer, draft or proposal stores versions, so a 26 November citation still resolves to $800,000 after the 27 November value becomes $816,000.

**One snapshot per request.** A chat turn, a paged book view, an evidence drawer or a list run resolves the active snapshot once and passes it to every tool and service it calls. Entitlements are still checked live on every call. A publish in the middle of a turn can't mix two nights in one answer.

**Composite figures.** Each component of a composite figure is its own fact (direct holding, look-through, assets, line), so the figure can be recomputed from its evidence. For production, a `derived_fact` record (calculation id, formula version, input fact versions, source manifest) is specified for advisor-visible figures and approved workflows; we don't store billions of lineage edges for every aggregate.

---

## 8. The advisory workflow

![Workflow](images/v2-5-workflow.png)

**Who controls what:**
- **The workflow service** owns the states and their allowed transitions.
- **The agent** can move forward only through allowed transitions, and can prepare a proposal.
- **Confirmation, approvals and submission** are server-controlled, separate events.

| Event | Issued by | Bound to |
|---|---|---|
| Advisor confirmation | Confirmation service, on the advisor's session | Advisor, household, proposal content hash, revision, action, expiry; single use |
| Specialist approval | Specialist, through the workflow | Condition, proposal revision |
| Supervisor approval | Supervisor, through the workflow (Q16) | Proposal revision |
| Submission | Workflow service, after revalidation | Current entitlements, versions in force, unchanged content |
| Client signature | Downstream proposal system | Submitted proposal |

**Policy changes mid-workflow.** When a policy or program rules release takes effect, open workflows return to "eligibility reviewed" for revalidation by default. The business may refine this (Q10).

---

## 9. Ask Atlas: agent, facts and validation

**Skills and tools.** Skills hold procedure (how to run a step, how to explain a condition) and never hold values. Tools return typed facts.

**Typed facts.** Every figure given to the model is a fact:

```json
{"fact_id": "F102", "metric": "unrealized_loss_amount", "value": 80000, "currency": "USD",
 "scope": "taxable_brokerage", "snapshot_id": "S-20261127", "source": "advice_engine"}
```

**Validation before anything is shown or stored:**

| Check | Fails when |
|---|---|
| Claim association | A figure is attached to a different metric or scope than its fact |
| Unsupported figure | A figure has no fact |
| Citation support | The cited passage doesn't support the sentence (verifier on the passage text) |
| Citation validity | The citation is withdrawn, superseded or outside the advisor's entitlement |
| PII | Any identifier or restored name appears in model input or stored text |
| Length and format | Over limits |

On failure: retry once naming the failure, then fall back to a **deterministic template**. Client-facing figures and disclosures always come from templates.

**Two chat records.** The walkthrough keeps the advisor's words and the answer shown; version 2 said only tokens are stored. Both are needed, for different readers:
- **Protected conversation record** (operational store): the advisor's words, the answer shown, the pinned snapshot, fact versions, citations and tool calls. Access-controlled, for supervision; retention by records policy (V12).
- **Model-safe history**: tokens only, used to carry a conversation to the model.

**Privacy end to end:**
- Tokens in prompts, sessions, traces, drafts and caches.
- Free-text CRM notes scanned by a trained name recognizer.
- Minimum context per task.
- Large single positions generalized where they could identify a client.
- Model telemetry and error logs scrubbed.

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

---

## 10. CIO research integration

| Content class | Cache behavior (values: Q9) |
|---|---|
| Strategic asset allocation | Cache with version and validity period |
| Long-term outlook | Cache with publication metadata |
| Tactical positioning | Short freshness window |
| Time-sensitive research | Refresh or invalidate on publication |
| Superseded or withdrawn | Blocked from current recommendations immediately: **v3:** a live withdrawal check at the moment of use (or withdrawal events), not only the nightly cache; the historical record of what was cited is kept |

**What the cache records:** content class, audience, entitlement scope, version, publish date, validity period and withdrawal status. **Entitlement is checked per citation:** advisor-facing doesn't mean every advisor. Quantitative house-view tilts (used by the CIO alignment rule) and research citations are separate, versioned datasets.

**How it's used:**
- **Prefetch:** once per topic while the night's set is staged, before activation (about 120 calls a night); if the service is down, valid cached citations or none, and go-live is not held.
- **Chat:** calls the service live only for questions not tied to a flag.
- **House-view signal:** respects the client's mandate where one applies (Q4).

---

## 11. Flows

### 11.1 Nightly

![Nightly](images/v2-4-nightly.png)

**Failure policy by dataset and dependency.** Version 2 said "if anything fails, nothing activates", which contradicted the walkthrough (night 2 publishes without the rating feed). Version 3:

| Failure | Behavior |
|---|---|
| Account valuation doesn't reconcile, totals don't match, prices stale, fee tiers broken | **Block** (G1, G5, G6); yesterday's set stays live |
| Too much unclassified value across the firm (> 1%) | **Block** (G2): the security master feed is likely broken |
| Unclassified value in one household | **Degrade:** that household's classification rules are not evaluable |
| A critical feed missing | **Block** (G10) |
| A non-critical feed missing (ratings) | **Degrade:** publish; only the rules that need it are "data unavailable" |
| Fund look-through stale or missing | **Degrade:** concentration (which needs the feed) is "data unavailable"; other rules publish |
| A rule fails to run | **Block** (G11); recorded as error, never "not flagged" |
| A mandatory serving dataset incomplete (documents, evidence, detail lots, screenable fields) | **Block:** don't activate |
| Meeting-prep draft fails validation | **Degrade:** deterministic template text |
| CIO service unavailable | **Degrade:** valid cached citation, or none |

Degraded results are always labeled; nothing degraded is shown as complete.

### 11.2 Opening a client page (deterministic path)

![Screen load](images/v2-6-screen.png)

### 11.3 A chat turn with typed facts and validation

![Chat](images/v2-7-chat.png)

### 11.4 Proposal: confirmation, approvals, submission

![Proposal](images/v2-8-proposal.png)

---

## 12. Security, privacy and supervision

| Control | Design |
|---|---|
| Browser tokens | PKCE; evaluate a backend-for-frontend and sender-constrained tokens (PL2) |
| Authorization | At the domain-service boundary, on current entitlements (own book, team, coverage, temporary), for every adapter |
| Least privilege | Token exchange per service (PL3); tool allowlist per path and mode |
| Writes | Only the workflow service writes; confirmation is server-issued and single-use; batch can never submit |
| Privacy | Section 9; tokenization isn't anonymization, so we minimize context and generalize identifying amounts |
| Retrieved text | Program documents and CIO content are untrusted; checked for hidden instructions; never trigger tool actions on their own |
| Supervisory record | Immutable: calculation context, facts, evidence references, documents in force, approvals, submission. Separate from Under the hood |
| Retention | Two classes: **routine snapshots** (35 nights + month-ends, for replay and backtests) and **decision packages** (every submitted proposal, for the records period). A hash proves a record is unchanged; only the package can rebuild it after routine deletion. Sessions, traces, chat and records per recordkeeping policy (V12) |
| Submission | Idempotency key per proposal revision; retries can't create duplicates downstream; submission is reconciled with the downstream system |

---

## 13. Scale and sizing

**All figures are estimates to be replaced by measurements** (V1, V3, V4).

Figures from the capacity sizing document (assumption: **2.5 lots per holding**), with the storage improvements applied:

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

**Population first.** Serving 5M households instead of 40M changes the serving store eightfold. V1 is milestone 1.

---

## 14. Quality: tests and targets

### 14.1 Release tests

Every test below must pass before the affected capability ships.

| Test | Covers |
|---|---|
| Concentration only in an advisory account doesn't qualify a brokerage conversion | Qualification |
| Losses only in retirement accounts aren't harvestable | Harvest rule |
| Partial missing basis reports the exact lot amount | Basis rule |
| An upgrade doesn't flag as a downgrade | Downgrade rule |
| Missing guideline input gives unknown, not a pass | Eligibility |
| A missing feed gives "data unavailable", not resolved | Lifecycle |
| Lost household access denies every read and write, by REST and MCP | Authorization |
| A dismissal updates book and client views immediately | Live merge |
| A policy release mid-workflow forces revalidation | Workflow, releases |
| A strategy change after preparation invalidates confirmation | Workflow, confirmation |
| The right number on the wrong metric fails validation | Claim validation |
| A citation that doesn't support its sentence fails | Citation validation |
| Malicious instructions in a document cause no tool action | Retrieved text |
| A withdrawn CIO publication is removed from cache and recommendations | CIO cache |
| A publish that fails halfway leaves the previous set active | Activation |
| The model unavailable: the console works | Deterministic path |
| The agent runtime unavailable: screens work | Deterministic path |
| A historical proposal reconstructs fully, also after routine data deletion | Decision package |
| An unknown security keeps its value; classification rules not evaluable above the line | Completeness per measure |
| A withdrawal due before a maturity is a funding gap on its date | Dated liquidity |
| Every household × rule is recorded; a rule error holds the night | Rule evaluation |
| A cited value resolves to the night it was shown | Fact versions |
| A publish during a chat turn doesn't mix nights | Snapshot pinning |
| A list runs only after its reading is confirmed; leave reasons are recorded | Advisor lists |

### 14.2 Targets (proposed; business-facing ones under Q13)

| Target | Proposal |
|---|---|
| Client page | p95 ≤ 800 ms |
| Book view | p95 ≤ 1.5 s |
| Chat | First token p95 ≤ 3 s; full answer p95 ≤ 20 s |
| Deterministic console availability | ≥ 99.9% in business hours, independent of the model and runtime |
| Calculation accuracy | 100% match to golden values at every release |
| Leaks | 0 identifiers in the planted-identifier suite; trained recognizer recall ≥ 98% |
| Claim validation | 0 unsupported figures or citations in the drafting eval set; citation support ≥ 95% |
| Publication | A complete snapshot active every morning, or the previous one kept; no partial state visible |

### 14.3 The assessment's tests (T01–T22) against the simulation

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

## 15. Open business questions

**These are questions, not decisions.** Each lists what engineering needs from the answer and which parts of the design wait on it. The ones that block design are marked.

| # | Question | Why it matters | Engineering needs | Affects | Blocks |
|---|---|---|---|---|---|
| Q1 | What establishes **client benefit** for a brokerage-to-Advisory conversion? Which cost comparison, services and objectives count? What makes it "not appropriate"? | Detection alone can prioritize conversions that don't help the client | Criteria expressible over computed facts | Qualification (4), workflow (8) | **Yes, phase 3** |
| Q2 | Are the POC thresholds right? (10% single stock, 5-point drift, $250K cash and harvest minimums, 1.5-point gap, 20% gains, 90-day downgrade window) | They're illustrative POC values | Owned, approved values per release | Rules (6.7) | Before each rule goes live |
| Q3a | **Source:** who owns planned withdrawals and deposits, and is a committed or tentative flag delivered? | Without it, earmarked cash looks idle (H009) | A feed with a committed flag, or an advisor-entered field | Cash, maturing rules | Those rules |
| Q3b | **Semantics:** which flows count (committed only?), over what window, and in what order do cash and maturities fund them? | The simulation's choices are placeholders | Approved conventions | Liquidity calculation (6.7) | Those rules |
| Q4 | Which targets apply: risk-profile models or client mandates? Should the house-view signal respect the mandate? | Drift and house-view flags may conflict with approved mandates | Source of effective targets per account and household | `dim_mandate`, drift, house view | Those rules |
| Q5 | Behind benchmark: which benchmark, period and attribution? Action or information? | Underperformance alone doesn't call for change | Benchmark mapping and purpose | Behind rule | That rule |
| Q6 | Are meetings an opportunity or an advisor task? | Different kinds of signal | Category and UI placement | Ranking, book view | No |
| Q7 | How should materiality, urgency, actionability, confidence and relevance combine? Which categories? | Amounts across rules aren't comparable | Owned weights; formula stays deterministic | Ranking (4) | Ranked work view |
| Q8 | Do we build an **action center** above the heat map? | Advisors may be overwhelmed by many flags | Product scope | Experience layer | No |
| Q9 | Freshness by CIO content class (with the CIO research team) | One fallback window doesn't fit all content | Values per class | CIO cache (10) | Before CIO in drafts |
| Q10 | Fee exception precedence, scope and approvers. Who drafts and approves rule and program releases? How are in-flight workflows treated? | Governance of releases and fees | Roles and precedence | Releases (5.4), fees, workflow | **Yes, phase 4** |
| Q11 | Which workflow is the first vertical slice? (The review implies brokerage-to-Advisory) | Sets phases 2–4 | Scope | Roadmap (18) | **Yes, phase 2** |
| Q12 | Which drafts should the model write, and which should be templates? | Cost and risk vs usefulness | Product split | Drafting (D24) | Drafting go-live |
| Q13 | Business targets: data freshness, acceptable downtime, recovery time | Release gates need numbers | Values | Targets (14.2) | Production approval |
| Q14 | Program opportunities: is "five or more eligible programs" right, or rank by relevance? | An arbitrary count can miss one valuable program | Rule purpose | Programs rule | That rule |
| Q15 | Large embedded gains: investment opportunity or tax-planning review? | Category and handling | Category | Gains rule, ranking | No |
| Q16 | Which proposals need specialist or supervisor approval before submission? | Defines workflow states 6–8 | Approval matrix | Workflow (8) | **Yes, phase 4** |
| Q17 | May advisors screen lists on age, and on which other personal attributes? | Required withdrawals need age; targeting seniors is sensitive | An allowed and blocked field list | Advisor lists (9.1) | Age-based lists |
| Q18 | Does a saved list used for outreach need supervisory review? | Outreach campaigns may be supervised | A review rule | Advisor lists, workflow | Outreach from lists |
| Q19 | Should lists screen on individual holdings? | Useful, but heavier and more sensitive | Yes or no; scope | Screenable fields | Holding-level lists |
| Q20 | Who decides when a popular list becomes a firm rule? | Lists must never become opportunities by accident | An owner and the release path | Rules (5.4) | No |
| Q21 | Is a funding gap (a committed withdrawal not covered on its date) its own opportunity or advisor task? | The simulation shows it as evidence and in the maturing reason only | Category and owner | Rules, ranking | No |

**Suggested order for the business meeting:**
1. Q1 and Q11 (they shape what we build first).
2. Q16 and Q10 (they shape the workflow).
3. Q4, Q2, Q3a and Q3b (rule semantics).
4. Q17 and Q18 (advisor lists).
5. The rest.

---

## 16. Open platform questions

| # | Question | Our recommendation | Fallback |
|---|---|---|---|
| PL1 | Can screens and workflow steps run on a deterministic action path separate from the agent runtime, sharing services and enforcement? | Yes | The runtime gives action mode separate capacity and queues, circuit breakers, and a tested fallback |
| PL2 | Backend-for-frontend, or sender-constrained tokens, for the SPA | Prefer a backend-for-frontend | Sender-constrained tokens; failing both, short-lived tokens with strict content security policy |
| PL3 | Token exchange for runtime → MCP gateway → services | Needed for least privilege per hop | Signed service calls carrying a verified advisor claim |
| PL4 | Streaming through gateways (server-sent events) | Needed for chat | Polling with partial results |

---

## 17. Assumptions to validate

| # | Assumption | Confirm by | Owner |
|---|---|---|---|
| V1 | Population served (households with an advisor) — **milestone 1** | Count by assignment | Data |
| V2 | 2.5 accounts per household, 2.5 lots per holding (used in every sizing figure) | Profile one region | Data |
| V3 | Nightly build within the window, with the household layout | Benchmark 1%, then 10% | Data platform |
| V4 | Serving publish ~1 hour; 10–12K reads/s; per-collection shard keys | Load test with realistic documents | Platform |
| V5 | Deterministic path meets latency without the runtime | Build and test (PL1) | Platform |
| V6 | Token exchange available | Identity team (PL3) | Identity |
| V7 | Streaming through gateways | Test (PL4) | Platform |
| V8 | Drafting window and rate limits | Model platform | Model platform |
| V9 | CIO service: stable IDs, classes, withdrawal notices, entitlements, latency | Interface agreement | CIO research team |
| V10 | Program rules delivered effective-dated with owners and document links | Agreement | Program management |
| V11 | The guideline set covers the actual program rules | Review against current guidelines | Program management, Compliance |
| V12 | Retention for sessions, traces, proposals, supervisory records | Recordkeeping review | Compliance |
| V13 | Detail read path: store vs portfolio API (either way, pinned to the snapshot) | Measure latency and payload for 400-lot accounts | Platform |
| V14 | Ownership scope for wash-sale checks (taxpayer, household, accounts) | Tax review | Tax, Compliance |
| V15 | Unclassified-value line for classification rules (2% placeholder) | Backtest | Risk office |

---

## 18. Roadmap

**One vertical workflow end to end before breadth.** Performance experiments start in phase 1.

| Phase | Scope | Exit criteria | Waits on |
|---|---|---|---|
| 1 · Financial data foundation | Source contracts and feed manifest; account and lot facts with unclassified value kept; owned holdings vs exposure; dated liquidity; completeness per measure; every rule evaluation recorded; fact versions; decision packages; snapshot-consistent publication; population count; first benchmarks | Reproducible, correct figures; T01–T22 green or explicitly deferred; V1, V3 measured | Q3a, Q3b |
| 2 · Discovery | Cash, concentration, drift, basis, harvest with corrected definitions; restricted rule language; evidence templates | Validated definitions; traceable evidence | Q2–Q4, Q11 |
| 3 · Qualification | Scope-aware features; account-level candidates; qualification per candidate and program; eligibility, suitability and economics separate | Distinguish candidate from qualified per account (T11) | **Q1** |
| 4 · Advisory workflow | State machine, strategy, transition, fees, proposal, confirmation and approvals | Complete deterministic workflow with approvals | **Q10, Q16** |
| 5 · Ask Atlas | Skills, tools, typed facts with versions, claim and citation validation, snapshot pinning, advisor-built lists | Consistent with the workflow; release evals pass | Q9, Q17–Q19 |
| 6 · Scale and expansion | Remaining rules, ranking, serving at full population, drafting | Load, security, resilience, quality targets met | Q5–Q8, Q12–Q15 |
| 7 · Outside accounts | Statement intake and external holdings | Parsing accuracy and privacy validated | — |

---

## 19. Decision register (version 3)

| # | Component | Status |
|---|---|---|
| D1 | Agent shape and execution paths | **Modified** — separate deterministic path (PL1) |
| D2 | Single loop with skills | Retained; **extended** with the workflow state machine |
| D3 | Model drafts only | **Extended** — typed facts, claim and citation validation, templates |
| D4 | Two-step writes | **Modified** — server-issued, proposal-bound confirmation; approvals separate |
| D5 | React SPA | Retained |
| D6 | PKCE sign-in | **Extended** — backend-for-frontend or sender-constrained tokens (PL2) |
| D7 | Gateways | Retained; authorization also at services |
| D8 | Central runtime and registry | Retained for chat and batch |
| D9 | PII guard | **Extended** — end-to-end privacy; trained recognizer; minimum context |
| D10 | Model tiers | Retained |
| D11 | MCP gateway | **Extended** — current, resource-level authorization at services |
| D12 | Domain services split | Retained; advice engine adds qualification |
| D13 | One library, two front doors | Retained; identical authorization and context for both |
| D14 | Program documents | **Modified** — immutable versions |
| D15 | CIO from the other team | **Modified** — content classes and freshness |
| D16 | Versioned rule values | **Extended** — release lifecycle |
| D17 | Rules as data | **Modified** — restricted language, templates, change levels, ranking dimensions |
| D18 | Nightly opportunity engine | Retained; benchmark and incremental recompute |
| D19 | Data layers | **Extended** — account-position facts, exact tax semantics |
| D20 | Household layout | Retained; validate on engine |
| D21 | Gates and switch | **Modified** — staged, validated, manifest, whole-set activation |
| D22 | MongoDB serving store | Retained; **validate** per-collection shard keys and sizing |
| D23 | Separate operational store | **Extended** — live merge; workflow, confirmations, approvals, records |
| D24 | Nightly drafting | **Modified** — templates by default; semantic invalidation |
| D25 | Under the hood | **Extended** — separate supervisory record |
| D26 | Evals and switches | **Extended** — quantified targets |
| D27 | Outside accounts isolated | Retained |
| D28 | Qualification stage (new) | **Added** — deterministic, in the advice engine |
| D29 | Calculation context (new) | **Added** — on every figure |
| D30 | Detail store (new) | **Added** in v2 — complete data for calculations; **v3:** under the snapshot manifest |
| D31 | Opportunity identity | **v3: kept** at household × rule; per-stock or per-lot identity declined |
| D32 | Unclassified holdings | **v3: added** — value kept; completeness per measure |
| D33 | Dated liquidity | **v3: added** — funding gap by date; each dollar allocated once |
| D34 | Rule evaluation record | **v3: extended** — every evaluation with status, measure, threshold, missing inputs; G11 |
| D35 | Fact versions | **v3: added** — immutable citations |
| D36 | Snapshot per request | **v3: added** — chat turns, paged views, list runs |
| D37 | Decision packages | **v3: added** — second retention class |
| D38 | Failure policy | **v3: modified** — by dataset and dependency, not all-or-nothing |
| D39 | Advisor-built client lists | **v3: added** — restricted criteria, confirmation, nightly refresh |
| D40 | Chat records | **v3: modified** — protected conversation record plus model-safe history |

---

## 20. Review traceability

| Review finding (response ref.) | Section here |
|---|---|
| Identification vs recommendation (R1–R3) | 4, 5.3, 6.7 |
| Rule corrections (R4–R11) | 6.7 |
| Ranking (R12) | 4 |
| Typed facts and validation (R13) | 9 |
| Workflow state (R14) | 8 |
| Execution paths (R15) | 3, 5.1, 16 |
| Publication sequence (R16) | 11.1 |
| Account facts (R17) | 6.6 |
| Detail read path (R18) | 5.5 |
| Calculation context (R19) | 7 |
| Live state, lifecycle (R20, R21) | 6.8 |
| Rule language, releases (R22, R23) | 5.4 |
| Eligibility outcomes (R24) | 4, 8 |
| Historical documents (R25) | 5.3 |
| Benchmarks, rule cost, shard keys, storage, population (R26–R30) | 13, 6.1, 6.9, 17 |
| Confirmation (R31) | 8 |
| Browser tokens (R32) | 12, 16 |
| Privacy (R33) | 9, 12 |
| Authorization (R34) | 5.3, 12 |
| Supervisory record (R35) | 12 |
| CIO classes (R36) | 10 |
| Drafts (R37, R38) | 5.6, 13 |
| Action center (R39) | 15 (Q8) |
| Roadmap, tests, targets (R40–R42) | 18, 14 |

**Data pipeline assessment (8 December 2026):** every item is listed in section 2.1 with its response, the section here and the simulation test.

**Not yet done:**
- Specified but not built: source contracts (6.11), account-level qualification and the fee contract (4.1), `derived_fact` lineage (7), live CIO withdrawal check (10), submission idempotency (12).
- Open in the test map: T09, T11, T15 (14.3).
- The supporting documents (production sequence, MCP servers, opportunity engine stages) still describe version 2 and will be brought in line.
