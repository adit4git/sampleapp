# Atlas and Ask Atlas: consolidated design (version 2)

**Status:** revised after the critical architecture assessment of 1 December 2026. For review.
**Date:** 2 December 2026.

**This version replaces** the design rationale (version 1) as the single design reference. It folds in every finding we accepted from the assessment. The detailed documents (production sequence, MCP servers, opportunity engine stages) stay as supporting material and will be brought in line in the next pass.

**Positioning.** Atlas is a **governed financial decision-support platform with an agentic interaction layer**. Deterministic code, versioned business rules and recorded approvals decide what is true and what is allowed. The agent helps the advisor find, understand and act on it.

**Open items:**
- **Business decisions** are not made in this document. They're listed in section 15 as open questions for the business owners.
- **Platform decisions** are listed in section 16.
- **Pending items** are marked **(Qn)** or **(PLn)** where they affect the design.

All households, names and figures in examples are made up.

---

## Contents

1. Product requirements recap
2. What changed from version 1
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
19. Decision register (version 2)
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
| NFR8 | **Quality gates:** nothing activates unless data and serving validation pass; nothing is half-published |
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

## 2. What changed from version 1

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
- **Dimensions:** materiality, urgency, actionability, evidence confidence and client relevance, kept as separate deterministic fields (weights: Q7).
- **Categories:** signals are grouped as investment, risk and compliance, tax planning, program, or advisor task (Q6, Q15).
- **The model never decides priority.**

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
| Detail store (new) | Indexed store or authoritative portfolio API for full lot inventories, restrictions and exceptions · Recommended | Calculations need complete data, not display extracts | New; choose by measured latency and payload | V13 |
| Operational store (D23) | Separate MongoDB cluster · Given, separation recommended | Daytime writes isolated from nightly loads | Adds workflow state, confirmations, approvals, supervisory records; **live merge** with serving data | — |

### 5.6 Trust and operations

| Component | Decision | Why | Change in v2 | Open |
|---|---|---|---|---|
| Transparency (D25) | Under the hood for advisors · Recommended | Trust and debugging | **Separate immutable supervisory record** for reconstruction | — |
| Quality (D26) | Evals in the release path; switches per path and mode · Recommended | Prompts, rules and tools all change behavior | **Quantified targets** (section 14) | Q13 |
| Nightly drafting (D24) | Selective drafting after activation · Recommended | Bounded cost; never delays go-live | **Templates by default**, model for meeting prep; semantic invalidation; drafts carry context and validity | Q12 |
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
| **Lakehouse — raw** | Lakehouse | `raw_*` exactly as delivered + load metadata; quarantine | Nightly load (≈02:00) | Conformed layer; replay | Per recordkeeping policy (V12) | ~125 GB of positions per night, plus other feeds |
| **Lakehouse — conformed, facts, features, gold** | Lakehouse | Dimensions; account positions, lots, household positions, activity; account and household features; program checks; opportunities, evidence, qualification, book summary | Nightly build, after raw | Publish step; replay; backtests; analytics | Lots: 35 days, then month-ends. Gold: ≥ 1 year | Lots ~500 GB per night; gold ~60 GB per night |
| **Serving store** | MongoDB cluster 1 | household, book, evidence, drafts, citation cache, serving manifest | Publish step (staged, validated, activated nightly); drafting and CIO prefetch after activation | Deterministic path; agent tools | Current set + previous set | ~160 GB per set, compressed; ~960 GB physical during activation (3 replicas × 2 sets) |
| **Detail store** | To choose by measurement (V13): an indexed store or the firm's portfolio API | Complete lots, restrictions and fee exceptions per account, for the current snapshot | Publish step (or the source system, if an API) | Advice engine calculations only | Current snapshot | Up to ~500 GB compressed at 40M households; scales with V1 |
| **Operational store** | MongoDB cluster 2 | Work items, workflows and events, proposals, confirmations, approvals, supervisory records, sessions, traces | Daytime services (workflow service only, for business writes); the agent for traces | Client data service (live merge); nightly lifecycle; workflow; supervision | Traces 30–90 days hot, then archived to the lakehouse; supervisory records per recordkeeping policy | Traces ~10 GB a day; the rest small |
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
| 1. Load | Systems of record → lakehouse raw | Copied as delivered, with load ID, timestamp, source file and row hash. Unmapped records go to quarantine |
| 2. Conform | Raw → conformed | Codes mapped to names; advisor by effective date; mandate attached; latest rating change with its direction; the program rules release in force is pinned |
| 3. Facts | Conformed → facts | Account positions are the value of record. Lots reconcile to them per asset type. Household positions sum exposure with one definition. 12-month activity with average balances |
| 4. Features and checks | Facts → features | One row per account and per household. Program guidelines are evaluated into four outcomes; missing inputs become **unknown**. Completeness is recorded per input feed |
| 5. Discover | Features → opportunity | Registry rules in one pass with applicability filters. Evidence from approved templates as typed facts. Lifecycle compared with yesterday and with the work items from the operational store |
| 6. Qualify | Opportunity + checks → qualification | Advisory candidates evaluated on brokerage scope, eligibility, restrictions and economics, with reasons |
| 7. Gate | Gold → gate results | Totals, coverage, fee tiers, eligibility coverage, rule counts, completeness, sample households |
| 8. Publish | Gold → serving store (staged) | A new collection set is written, then indexed, then validated against the lakehouse; the manifest is marked ready |
| 9. Activate | Serving store | The alias moves to the new set in one step; the previous set is kept. Detail store refreshed for the same snapshot |
| 10. After activation | CIO service → citation cache; serving + model → drafts | Prefetch once per topic; meeting-prep drafts with typed facts and checks |

#### Daytime data flow, store by store

![Daytime data flow](images/df-2-daytime.png)

**Day:**

| Flow | Data movement |
|---|---|
| Screen load | Serving store (active set) + operational store (live work items), merged by the client data service; entitlements read live |
| What-if or workflow calculation | Detail store + program rules (version in force) → advice engine → result with calculation context; trace to the operational store |
| Chat | Same reads as the screen and calculations → typed facts → PII guard → model → validator → screen; trace to the operational store |
| Advisor action (dismiss, snooze, progress) | Operational store, immediately visible through the live merge |
| Proposal | Workflow service writes workflow events, proposal, confirmation, approvals and the supervisory record to the operational store; the proposal is submitted downstream |
| Supervisory review | Supervisory record (operational store or archive) → lakehouse snapshot + program rules release + document versions it references |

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
| Policy or program release | — | W | R (backtest) | — | — | — | — | — |
| Supervisory review | — | R (versions) | R (snapshot) | — | — | R | — | — |
| Analytics and backtests | — | R | R | — | — | R (archived traces) | — | — |

### 6.4 One record traced end to end

The sample household from the opportunity engine stages document (Whitaker, made up), single-stock concentration:

| Step | Store | Record |
|---|---|---|
| Source | Systems of record | ACCT-1001 holds 3,200 shares of S-NORV at $250 = $800,000. Tax lots: L-1001-01, 2,000 shares, cost $90,000, bought 2014-03-10; L-1001-02, 1,200 shares, cost $252,000, bought 2026-06-02 |
| Raw | Lakehouse | The same rows, with load ID LD-20261127-0215 and a row hash |
| Facts | Lakehouse | `fact_account_position` ACCT-1001 / S-NORV = $800,000 (value of record). `fact_lot`: L-1001-01 long-term, unrealized $410,000; L-1001-02 short-term, unrealized $48,000; the lots sum to the position |
| Household position | Lakehouse | H001 / S-NORV exposure $800,000 (no look-through in this sample) |
| Features | Lakehouse | H001 household value $3,520,250; top exposure share 22.7% |
| Opportunity | Lakehouse | concentration: amount at stake $447,975 (above 10%); impact step 5; continuing since 2026-09-02; rule version and policy release recorded |
| Evidence | Lakehouse | Two typed facts, one per lot, with value, term and unrealized gain |
| Serving | Serving store | The H001 household document embeds the opportunity and its top evidence; full evidence in `evidence` |
| Live state | Operational store | Work item WI-81 "in progress" is merged in at read time |
| Detail | Detail store | ACCT-1001's complete lot inventory, which the transition plan reads if the advisor starts the Advisory workflow |
| On screen | — | "S-NORV is 22.7% of the household, $447,975 above the 10% guideline · in progress", with "as of 2026-11-27" and the calculation context available in Under the hood |

### 6.5 Data model overview

![Data model](images/v2-3-data-model.png)

### 6.6 Grains

| Grain | Table | Used for |
|---|---|---|
| Account × security | `fact_account_position` (**authoritative value**) | Eligibility, conversion scope, fees, restrictions |
| Account × security × lot | `fact_lot` (reconciled to account positions per asset type) | Tax: harvest, gains, basis, transition |
| Household × security | `fact_household_position` (MV) | Concentration with one exposure definition |
| Account | `account_features` | Convertible value, cost today, eligibility inputs |
| Household | `household_features` (MV) | Rules, ranking, screens |

### 6.7 Rule-level corrections

| Rule | Correction | Open business input |
|---|---|---|
| Downgraded holdings | Flag only transitions **down** each rating type's scale | — |
| Bonds and CDs maturing | — | Planned withdrawals and liquidity needs (Q3) |
| Concentration | One exposure definition for predicate, amount and evidence | Threshold (Q2) |
| Excess cash | — | Committed or intentional cash (Q3) |
| Allocation drift | Targets from `dim_mandate` when available | Mandate source (Q4) |
| Behind benchmark | — | Benchmark, period, attribution, purpose (Q5) |
| Tax-loss harvesting | `unrealized_loss_amount` (positive magnitude), taxable accounts only, restricted securities, 30-day repurchase window, minimum lot size | Minimums (Q2) |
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

**Live state** (dismissed, snoozed, in progress, notes) lives in the operational store. The client data service merges it at read time, so the book and client views agree immediately.

### 6.9 Serving store collections

| Collection | Dominant access | Shard key to validate |
|---|---|---|
| `household` | household ID | household ID (hashed) |
| `book` | advisor or team | advisor or team ID |
| ranked work | advisor or team, rule, priority | advisor or team ID + rule |
| `evidence` | household, rule | household ID |
| `household_draft` | household, snapshot, type | household ID |
| `cio_citation_cache` | topic, document version | unsharded (small) |
| `serving_manifest` | snapshot | unsharded |

### 6.10 Database diagrams

**The overview in 6.5** shows where each table sits. **The five diagrams below** are the database designs: columns, types, keys (PK, FK) and relationships, with the cardinality on each line.

Conventions:
- **Lakehouse tables** are keyed by snapshot, so every night is kept and can be replayed.
- **Program rules tables** are keyed by release version.
- **Serving store collections** are MongoDB documents; "embeds" means a sub-document inside the parent, not a separate collection.

#### 6.10.1 Lakehouse: accounts, positions, lots and features

![Core entities](images/er-1-core.png)

- **Valuation:** `fact_account_position` holds the value; `fact_lot` reconciles to it.
- **Household view:** `fact_household_position` adds account positions and look-through exposure up to the household, using one exposure definition for detection, sizing and evidence.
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

- **Opportunity rows** record:
  - the rule version and policy release they used;
  - both the amount at stake and the assets evaluated;
  - the lifecycle state;
  - the ranking dimensions as separate fields.
- **Evidence** rows are typed facts with a `fact_id`, which is what the model and the claim validator use.
- **`qualification`** holds the outcome for each household and program, with the economics as facts and the full calculation context.
- **`serving_manifest`** publishes a complete, validated set or nothing.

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

**Privacy end to end:**
- Tokens in prompts, sessions, traces, drafts and caches.
- Free-text CRM notes scanned by a trained name recognizer.
- Minimum context per task.
- Large single positions generalized where they could identify a client.
- Model telemetry and error logs scrubbed.

---

## 10. CIO research integration

| Content class | Cache behavior (values: Q9) |
|---|---|
| Strategic asset allocation | Cache with version and validity period |
| Long-term outlook | Cache with publication metadata |
| Tactical positioning | Short freshness window |
| Time-sensitive research | Refresh or invalidate on publication |
| Superseded or withdrawn | Blocked from current recommendations immediately |

**What the cache records:** content class, audience, entitlement scope, version, publish date, validity period and withdrawal status.

**How it's used:**
- **Prefetch:** once per topic after activation (about 120 calls a night).
- **Chat:** calls the service live only for questions not tied to a flag.
- **House-view signal:** respects the client's mandate where one applies (Q4).

---

## 11. Flows

### 11.1 Nightly

![Nightly](images/v2-4-nightly.png)

**If anything fails, nothing activates.** Yesterday's complete set stays live and the team is alerted. Drafting and prefetch run after activation and never delay go-live.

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
| Retention | Sessions, traces, proposals and records per recordkeeping policy (V12) |

---

## 13. Scale and sizing

**All figures are estimates to be replaced by measurements** (V1, V3, V4).

| Item | Estimate | Note |
|---|---|---|
| Positions / lots per night | 5B / ~12.5B | 100M accounts × 50; 2.5 lots each |
| Lot throughput needed | 2.3–6.9M rows/s for a 90–30 minute pass | Benchmark in phase 1; add incremental recompute |
| Households / features | ~40M | Upper bound until V1 |
| Rule evaluations | 13 rules: 520M household-rule checks; 200 rules: 8B | Cost grows mainly with features and evidence; use applicability filters and shared results |
| Serving store, uncompressed | ~430 GB per snapshot (~10.8 KB per household) | |
| Serving store, compressed, one copy | ~160 GB | |
| Physical, 3 replicas × 2 snapshots | ~960 GB compressed | During activation |
| Serving reads at peak | ~10–12K point reads/s | Market open |
| Nightly publish | ~1 hour (~11K household documents/s) | Tightest step |
| Nightly drafts | ≤160,000 (cap 10 per advisor), ~19 requests/s with retries, 04:30–07:00 | Fewer if templates take routine explanations (Q12) |
| CIO calls | ~120 a night; ~19,000 a day in chat | |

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
| A historical proposal reconstructs fully | Supervisory record |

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

---

## 15. Open business questions

**These are questions, not decisions.** Each lists what engineering needs from the answer and which parts of the design wait on it. The ones that block design are marked.

| # | Question | Why it matters | Engineering needs | Affects | Blocks |
|---|---|---|---|---|---|
| Q1 | What establishes **client benefit** for a brokerage-to-Advisory conversion? Which cost comparison, services and objectives count? What makes it "not appropriate"? | Detection alone can prioritize conversions that don't help the client | Criteria expressible over computed facts | Qualification (4), workflow (8) | **Yes, phase 3** |
| Q2 | Are the POC thresholds right? (10% single stock, 5-point drift, $250K cash and harvest minimums, 1.5-point gap, 20% gains, 90-day downgrade window) | They're illustrative POC values | Owned, approved values per release | Rules (6.7) | Before each rule goes live |
| Q3 | How do we recognize intentional or committed cash and planned withdrawals? Is the data available? | Cash and maturing flags may be wrong | A data source or an advisor-entered field | Cash, maturing rules | Those rules |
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

**Suggested order for the business meeting:**
1. Q1 and Q11 (they shape what we build first).
2. Q16 and Q10 (they shape the workflow).
3. Q4, Q2 and Q3 (rule semantics).
4. The rest.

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
| V2 | 2.5 accounts per household, 2.5 lots per holding | Profile one region | Data |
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
| V13 | Detail read path: store vs portfolio API | Measure latency and payload for 400-lot accounts | Platform |

---

## 18. Roadmap

**One vertical workflow end to end before breadth.** Performance experiments start in phase 1.

| Phase | Scope | Exit criteria | Waits on |
|---|---|---|---|
| 1 · Financial data foundation | Account and lot facts, reconciliation, calculation context, lifecycle states, four-valued eligibility, population count, first benchmarks | Reproducible, correct figures; V1, V3 measured | — |
| 2 · Discovery | Cash, concentration, drift, basis, harvest with corrected definitions; restricted rule language; evidence templates | Validated definitions; traceable evidence | Q2–Q4, Q11 |
| 3 · Qualification | Brokerage-scope drivers, eligibility, economics as facts | Distinguish candidate from qualified | **Q1** |
| 4 · Advisory workflow | State machine, strategy, transition, fees, proposal, confirmation and approvals | Complete deterministic workflow with approvals | **Q10, Q16** |
| 5 · Ask Atlas | Skills, tools, typed facts, claim and citation validation | Consistent with the workflow; release evals pass | Q9 |
| 6 · Scale and expansion | Remaining rules, ranking, serving at full population, drafting | Load, security, resilience, quality targets met | Q5–Q8, Q12–Q15 |
| 7 · Outside accounts | Statement intake and external holdings | Parsing accuracy and privacy validated | — |

---

## 19. Decision register (version 2)

| # | Component | Status in v2 |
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
| D30 | Detail store (new) | **Added** — complete data for calculations |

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

**Not yet done:**
- The sample pipeline in the stages document still has the three confirmed code defects (downgrade direction, missing inputs passing checks, resolved from absence). They are specified here and will be fixed when the supporting documents are revised.
