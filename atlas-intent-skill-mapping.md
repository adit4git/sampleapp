# Ask Atlas — Intent-to-Skill Mapping and Business Skill Authoring

**Proposed architecture and implementation guidance | December 2026**

## Executive summary

An intent describes **what the advisor wants to accomplish**. A business skill describes **how the business approaches that objective**. A structured capability contract describes **what the runtime needs to safely select, compose and execute that skill**.

The recommended operating model is that business subject-matter experts write and approve natural-language skills, examples, decision criteria and exceptions. A proposed internal Skill Authoring Studio translates those into a draft machine-readable contract using approved capability, data and tool registries. Engineering and governance validate the translation before release. Business authors should not be required to write YAML, JSON Schema, tool bindings or DAG definitions.

This proposal extends the existing Ask Atlas intent classifier, capability matcher, dynamic execution planner and deterministic financial data platform. It does not introduce a second orchestration architecture. Examples use the Atlas walkthrough's illustrative household names and tool concepts; proposed capabilities and authoring tooling are not claims of existing implementation.

## 1. Architecture and responsibilities

```mermaid
flowchart TD
    A[Advisor request] --> B[Intent classification]
    B --> C[Authorized context resolution]
    C --> D[Capability matcher]
    R[Approved skill and capability registry] --> D
    D --> E[Dependency resolver and DAG planner]
    E --> F[Policy and prerequisite validation]
    F --> G[Deterministic domain services via MCP]
    G --> H[Evidence and response validation]
    H --> I[Advisor-ready result]
    P[Published financial snapshot] --> G
    O[Live entitlements and operational state] --> F
    O --> G
```

| Layer | Responsibility | Example |
|---|---|---|
| Intent classifier | Understand the requested objective | Compare fees |
| Context resolver | Resolve authorized entities, scope and constraints | Whitaker, selected brokerage accounts |
| Capability matcher | Identify approved skills that can deliver the objective | Fee comparison |
| Business skill | Encode business procedures and decision criteria | Compare like-for-like costs |
| Capability contract | Declare inputs, outputs, dependencies and execution restrictions | Account scope, program, fee estimate |
| Execution planner | Build a dependency-aware plan | Current fees and proposed fee estimate |
| MCP tool | Invoke an approved capability | `fee_estimate()` |
| Domain service | Perform deterministic calculations | Fee tiers and exceptions |
| Data pipeline | Supply governed facts | Values, fee schedules, policy versions |
| Response validator | Ensure results are grounded and permitted | Amounts agree with cited facts |

A skill is not necessarily an agent, a tool is not necessarily a skill, and an intent is not necessarily a workflow. The LLM interprets and explains; financial calculations, eligibility and authorization remain deterministic.

## 2. Intent taxonomy

Use a small composable vocabulary of actions, domains and objectives rather than hundreds of narrow labels. Register only supported combinations.

| Action | Meaning |
|---|---|
| `discover` | Find clients, opportunities or needs |
| `retrieve` | Retrieve known information |
| `explain` | Explain findings or changes |
| `assess` | Evaluate a situation |
| `compare` | Compare programs, products or scenarios |
| `calculate` | Obtain a deterministic financial calculation |
| `simulate` | Evaluate hypothetical changes |
| `plan` | Develop a course of action |
| `research` | Find approved investment or program materials |
| `draft` | Prepare content |
| `monitor` | Track conditions or changes |
| `execute` | Request an authorized business action |

| Domain | Examples |
|---|---|
| `brokerage_transition` | Brokerage to Advisory |
| `portfolio` | Allocation, holdings, concentration |
| `tax_management` | Harvesting and realized gains |
| `programs` | Advisory, SMA, UMA |
| `investment_strategy` | ETFs, SMAs, direct indexing |
| `fees` | Costs, expenses, exceptions |
| `cio_research` | House views and research |
| `liquidity` | Cash, maturities, withdrawals |
| `client_engagement` | Meetings and outreach |
| `opportunities` | Detection, prioritization and lifecycle |
| `workflow` | Proposals, approvals and reminders |

Examples: `discover.brokerage_transition`, `assess.brokerage_transition`, `plan.brokerage_transition`, `explain.portfolio`, `simulate.portfolio`, `calculate.fees`, `compare.fees`, `discover.tax_management`, `draft.client_engagement`.

## 3. Concrete intent-to-skill mappings

| Advisor request | Intent | Objective / skills |
|---|---|---|
| Who in my book should move to Advisory? | `discover.brokerage_transition` | Book screening, conversion assessment, prioritization |
| Can Whitaker move to Advisory? | `assess.brokerage_transition` | Eligibility only: program qualification |
| Should Whitaker move to Advisory? | `assess.brokerage_transition` | Client benefit: portfolio review, qualification, fee comparison |
| What would Whitaker pay in Advisory? | `calculate.fees` | Fee estimation |
| How does Advisory compare with brokerage? | `compare.brokerage_transition` | Fee and program comparison |
| Plan a transition with no more than $50K in realized gains | `plan.brokerage_transition` | Holding routing, tax-efficient transition |
| Why is Whitaker flagged for concentration? | `explain.opportunities` | Opportunity explanation |
| What if Whitaker sells half of NORV? | `simulate.portfolio` | Portfolio simulation, tax impact |
| Who has more than $200K in idle cash? | `discover.liquidity` | Client screening using uncommitted excess cash |
| Which clients are affected by the CIO view? | `assess.cio_research` | CIO impact analysis |
| Find client-friendly ETF versus SMA literature | `research.investment_strategy` | Governed literature retrieval |
| Prepare me for tomorrow's meetings | `plan.client_engagement` | Meeting preparation |
| Draft emails for clients with maturing CDs | `draft.client_engagement` plus discovery | Screening, outreach drafting |
| Alert me when clients cross concentration thresholds | `monitor.opportunities` | Opportunity monitoring |
| Submit the approved transition proposal | `execute.workflow` | Approval verification and proposal submission |

### Same domain, different objectives

| Question | Scope | Output | Mode |
|---|---|---|---|
| Who? | Advisor book | Ranked, evidenced candidates | Read |
| Can? | Household/accounts | Eligibility and conditions | Read |
| Should? | Household/accounts | Rationale, client benefit, economics and conditions | Read/assess |
| How? | Accounts/holdings/lots | Proposed transition within gain budget | Propose |
| Do it | Specific approved proposal | Authorized submission or blocking conditions | Execute with required confirmation |

Do not treat broad `assess` as sufficient for routing. Capture `eligibility_assessment` versus `conversion_suitability` as distinct objectives.

## 4. Structured intent output

Request: “How can I transition Whitaker to Advisory without realizing more than $50,000 in capital gains?”

```json
{
  "intents": [
    {
      "action": "plan",
      "domain": "brokerage_transition",
      "objective": "tax_efficient_transition",
      "scope": {
        "type": "household",
        "reference": "Whitaker",
        "account_filter": "brokerage"
      },
      "constraints": [
        {
          "type": "realized_capital_gain_budget",
          "operator": "lte",
          "value": 50000,
          "currency": "USD",
          "source": "advisor"
        }
      ],
      "requested_outputs": ["transition_scenario", "tax_impact", "remaining_holdings", "conditions", "next_steps"],
      "execution_mode": "propose",
      "resolution": {
        "status": "READY_FOR_CONTEXT_RESOLUTION",
        "missing_information": []
      }
    }
  ]
}
```

This is ready for context resolution, not necessarily execution. Resolve the household against the authorized directory; pin the snapshot; identify selected accounts and target program; clarify the gain budget's period and meaning if material. Do not invent IDs or assume missing facts. A request to plan is not authorization to trade.

Classification dimensions: action, domain, objective, entity references, scope, constraints, requested deliverables, execution mode and temporal context.

## 5. Skill matching and execution contracts

A business skill may serve several intents, and a single intent may require several skills. Match requested deliverables to approved capabilities; resolve their inputs and dependencies; validate the resulting plan against execution policies. Description-based semantic matching can propose candidates but must not authorize execution or invent capability bindings.

Example draft manifest:

```yaml
name: brokerage-transition-assessment
version: 1.0.0
kind: composite_business_skill
matches:
  domains: [brokerage_transition]
  actions: [assess, compare]
  objectives: [conversion_suitability, conversion_assessment]
capabilities:
  - assess_conversion_rationale
  - evaluate_conversion_eligibility
  - identify_conversion_constraints
  - compare_conversion_economics
requires: [authorized_household, brokerage_account_scope, calculation_snapshot]
produces: [conversion_assessment, qualification_conditions, cost_comparison, supporting_evidence]
dependencies: [portfolio-review, program-qualification, fee-comparison]
execution:
  side_effects: none
  mode: read_only
```

Example specialized skill:

```yaml
name: tax-efficient-transition
version: 1.0.0
kind: domain_business_skill
matches:
  domains: [brokerage_transition, tax_management]
  actions: [plan, simulate]
  objectives: [tax_efficient_transition]
capabilities: [evaluate_liquidation_scenarios, minimize_realized_gains, identify_transferable_holdings]
requires: [selected_accounts, target_program, tax_lots, gain_budget, product_eligibility]
produces: [transition_scenario, estimated_realized_gains, retained_holdings, unresolved_constraints]
execution:
  side_effects: none
  mode: propose_only
```

These abbreviated manifests illustrate the concepts. The fuller typed contract in section 12 is the recommended implementation direction.

## 6. Dynamic DAG generation

Request: “Assess Whitaker for Advisory, compare fees and show me how we could transition without realizing more than $50K in gains.”

```mermaid
flowchart TD
    A[Resolve household, scope, access and snapshot] --> B[Get published portfolio]
    B --> C[Portfolio review]
    B --> D[Program qualification]
    D --> E{Eligible or permitted conditional scenario?}
    E -->|Yes| F[Resolve target program]
    E -->|No or unknown| X[Explain blocker; no transition plan]
    C --> G[Current cost calculation]
    F --> H[Proposed fee calculation]
    F --> I[Holding routing]
    I --> J[Tax-aware scenario with gain budget]
    G --> K[Fee comparison]
    H --> K
    J --> L[Validate facts and constraints]
    K --> L
    C --> L
    L --> M[Advisor-ready assessment]
    X --> M
```

Independent branches may execute in parallel. Where proposed fees depend on the final asset routing, add a dependency on the transition scenario and recalculate. Eligibility unknown must not be silently treated as qualified. Conditional scenarios are permissible only under explicitly approved policies and must clearly state unresolved conditions. No proposal submission occurs in this plan.

## 7. Multi-intent requests

Request: “Find clients with more than $250K in harvestable losses, tell me why they qualify and draft an email for each.”

| Intent | Skill | Dependency |
|---|---|---|
| `discover.tax_management` | Tax opportunity screening | Authorized book and snapshot |
| `explain.opportunities` | Opportunity explanation | Matching households and evidence |
| `draft.client_engagement` | Client outreach | Validated findings and permitted audience |

```mermaid
flowchart LR
    A[Discover] --> B[Explain and validate] --> C[Draft] --> D[Advisor review]
```

Use the requested strict `>` operator, not an assumed firm threshold. A draft is not a send instruction. Partial results must identify households that could not be evaluated; no client information may leak across entitlements.

## 8. Ambiguous intents and clarification

| Request | Ambiguity | Expected behavior |
|---|---|---|
| Find clients with a lot of cash | Total cash vs investable cash; threshold | Clarify |
| Move Whitaker to Advisory | Assess, plan, initiate or submit | Clarify intended action |
| Show underperforming clients | Benchmark and period | Approved default or clarify |
| Find clients holding Apple | Direct versus indirect exposure | Clarify scope; check screening support |
| Get me the best SMA | Objective and constraints | Establish requirements |
| Reduce this client's taxes | Harvesting, transition or another objective | Clarify |

```json
{
  "intent": {"action": "discover", "domain": "liquidity"},
  "resolution": {
    "status": "CLARIFY",
    "reason": "AMBIGUOUS_MEASURE",
    "alternatives": ["total_cash_balance", "uncommitted_excess_cash"],
    "question": "Do you mean total cash held or cash available for investment after planned withdrawals?"
  }
}
```

The walkthrough's H009 has $500K cash but zero uncommitted excess cash because of planned commitments and target reserve. This is a material semantic distinction, not a wording preference.

## 9. ETF versus SMA conversation

Request: “My client has significant additional capital becoming available. They're considering ETFs versus SMAs because of fees and performance. Find client-friendly firm literature and help me prepare for the conversation.”

```json
{
  "intents": [
    {"action": "research", "domain": "investment_strategy", "objective": "product_comparison_literature"},
    {"action": "plan", "domain": "client_engagement", "objective": "investment_conversation"}
  ],
  "entities": {"investment_vehicles": ["ETF", "SMA"]},
  "constraints": {
    "audience": "client",
    "source": "firm_approved",
    "topics": ["fees", "performance", "tax_efficiency", "customization"]
  },
  "execution_mode": "read_and_draft"
}
```

Select governed literature retrieval, investment vehicle comparison, conversation preparation and content validation. Return approved materials, balanced talking points and questions. Do not automatically select a product, sell holdings or create a proposal. If no approved client-facing materials exist, report that fact rather than repackaging internal research as approved literature.

## 10. Routing reference examples

| Request | Skill(s) | Illustrative MCP capabilities | Output / mode |
|---|---|---|---|
| Why is Whitaker flagged? | Opportunity explanation | `get_household`, `get_opportunity_facts` | Evidence / read |
| Which clients have bonds maturing before year-end? | Book screening, maturity review | `get_book`, `screen_book` | Authorized list / read |
| Compare Whitaker fees | Fee comparison | `get_household`, `fee_estimate` | Itemized comparison / read |
| Create tax-efficient transition | Qualification, routing, transition | `check_eligibility`, `route_holdings`, `transition_plan` | Scenario / propose |
| Prepare Whitaker meeting | Meeting prep, portfolio review, CIO analysis | `get_household`, `get_draft`, `list_citations` | Brief / read |
| Submit Advisory proposal | Approval verification, submission | `validate_proposal`, `submit_proposal` | Explicit approval gate / execute |

The tool names are illustrative; validate actual installed tool schemas and supported fields. For maturity screening, the requested dates must be available at the required grain; household totals alone cannot answer exact maturity questions.

## 11. Recommended implementation structure

```text
atlas/
  intents/
    taxonomy.yaml
    intent_schema.json
    classifier.py
    context_resolver.py
    ambiguity_policy.yaml
    evaluation_dataset.jsonl
  skills/
    brokerage-transition-assessment/
      SKILL.md
      capability.yaml
      tests.yaml
      release.json
    portfolio-review/
    program-qualification/
    fee-comparison/
    tax-efficient-transition/
    client-screening/
    cio-impact-analysis/
    meeting-preparation/
  orchestration/
    capability_matcher.py
    dependency_resolver.py
    dag_builder.py
    execution_engine.py
    execution_policy.yaml
  tools/
    client_data/
    advice_engine/
    cio_research/
    program_docs/
    workflow/
  validation/
    intent_validation.py
    plan_validation.py
    evidence_validation.py
    response_validation.py
  skill_authoring/       # proposed design-time tooling
    studio/
    compiler.py
    registry_resolver.py
    contract_validator.py
    test_generator.py
    release_workflow.py
```

## 12. Business-authored skill versus generated capability contract — side by side

### 12.1 The ownership boundary

**Business owns the meaning. Engineering owns executable integration. Governance owns release authorization.** The contract is a compiled representation of approved business knowledge, not a second independently authored business specification.

| Natural-language skill — business authors | Structured capability contract — Studio generates, technical reviewers validate |
|---|---|
| Assess whether converting a brokerage client to Advisory is worth exploring. | `objective: conversion_suitability`; capability ID: `assess_conversion_rationale` |
| Use only the brokerage accounts being considered, not the client's already-advisory holdings as a reason to convert. | Required typed `account_scope` with brokerage predicate; scope compatibility check on all financial inputs. |
| Understand objectives, holdings, cash, concentration and allocation drift. | Dependencies on `portfolio-review` and approved scope-aware portfolio features. |
| Check program minimums, account type, restrictions and other conditions. | Dependency on `program-qualification`; typed qualification result including unknown and conditional states. |
| Compare recurring costs using the same assets; explain one-time transition costs separately. | Dependency on `fee-comparison`; common scope and currency validation; recurring and one-time outputs separated. |
| Missing basis or eligibility information must be called out; do not claim that the client is qualified. | Required data-quality predicates; unknown/conditional result gates. |
| If fees are higher, describe client benefits and alternatives; do not decide solely on cost. | Output schema requires rationale, economics and alternatives; narrative validation. |
| Give the advisor an assessment, conditions, evidence and next steps. Do not submit anything. | Typed deliverables; `side_effects: none`; permitted modes `read` and `propose`; deny write tools. |
| “Can Whitaker move?” asks about eligibility; “Should Whitaker move?” asks about suitability and economics. | Distinct objective mappings; routing tests covering minimal versus composite skill. |

The business author should see the left column and a plain-English preview of the right column. The raw machine-readable contract is available to engineers, but is not a required business authoring screen.

### 12.2 Full natural-language example (business-owned `SKILL.md`)

```markdown
---
name: brokerage-transition-assessment
version: 1.0.0
owner: advisory-program-management
---

# Purpose
Help an advisor assess whether a household's brokerage accounts
should be considered for a move to an advisory program.
This is an assessment, not an instruction to convert or trade.

# When to use
- Should this client move to Advisory?
- Is it worth exploring Advisory for these brokerage accounts?
- What are the reasons for and against conversion?

For an eligibility-only question, perform program qualification
without requiring a complete suitability assessment.
For a detailed tax-constrained transition, use the transition
planning procedure once a program and gain budget are established.

# Information needed
Identify the client and the brokerage accounts being considered.
Understand the client's investment objectives, restrictions,
current holdings, costs and planned cash commitments.
Use financial facts from the same approved calculation snapshot.

# How to assess
1. Identify portfolio issues relevant to the selected brokerage accounts.
   Consider concentration, uncommitted excess cash, allocation drift,
   investment management needs and the client's objectives.
   Do not use an issue only in an existing advisory account as the
   sole justification for brokerage conversion.
2. Check program eligibility, registration, minimums, restrictions
   and applicable program conditions. Distinguish qualified,
   conditional, ineligible and unable to evaluate.
3. Compare the current and proposed annual recurring costs over
   the same asset scope. Describe manager fees, product expenses
   and one-time transition costs separately where available.
4. Consider tax lots, missing cost basis, committed withdrawals,
   restricted securities and product eligibility. If an unresolved
   item prevents a reliable calculation, state the limitation.
5. Explain the potential client benefit, trade-offs and reasonable
   alternatives. Higher or lower fees alone do not settle suitability.

# Expected response
Provide an assessment with the rationale, relevant portfolio findings,
program qualification and conditions, cost comparison, transition
constraints, alternatives, next steps and supporting evidence.
If the assessment is incomplete, say which information is missing.

# Exceptions and controls
- Never assume missing information means the client is eligible.
- Do not claim tax outcomes are guaranteed.
- Use approved calculations and cite the underlying facts.
- Honor current access permissions on every data request.
- Do not submit a proposal, place a trade or contact a client.

# Examples
Should Whitaker move to Advisory?
  Return the assessment, conditions and cost considerations.
Can Whitaker move to Advisory?
  Return eligibility only, including unresolved conditions.
How can Whitaker move with a $50,000 realized gain budget?
  Route to tax-efficient transition planning; establish the target
  program and gain budget definition first.
```

The business owner defines what is meant by “should,” which evidence is relevant, what outcomes should be returned and what must not happen. Program thresholds and fee formulas remain in approved policy/program releases and deterministic calculation services; do not bury numerical business rules in prompt prose.

### 12.3 Illustrative generated `capability.yaml` (engineering-facing)

```yaml
schema_version: '1.0'
skill_id: brokerage-transition-assessment
skill_version: '1.0.0'
kind: composite_business_skill
source: SKILL.md
release_status: draft

matches:
  - action: assess
    domain: brokerage_transition
    objective: conversion_suitability
  - action: assess
    domain: brokerage_transition
    objective: conversion_assessment

capabilities:
  - assess_conversion_rationale
  - evaluate_conversion_eligibility
  - compare_conversion_economics
  - identify_conversion_constraints

inputs:
  household:
    schema_ref: registry://types/AuthorizedHouseholdRef/v1
    required: true
    resolver: authorized_client_directory
  account_scope:
    schema_ref: registry://types/BrokerageAccountScope/v1
    required: true
  snapshot:
    schema_ref: registry://types/CalculationContext/v1
    required: true
    resolver: snapshot_pin
  objectives:
    schema_ref: registry://types/InvestmentObjectives/v1
    required: true
    on_missing: return_incomplete_assessment
  target_program:
    schema_ref: registry://types/ProgramRef/v1
    required: false
    on_missing: return_fee_comparison_pending_or_resolve_program

steps:
  - id: portfolio
    skill_ref: portfolio-review@1.0.0
    consumes: [household, account_scope, snapshot, objectives]
    produces: [portfolio_findings]
  - id: qualification
    skill_ref: program-qualification@1.0.0
    consumes: [household, account_scope, snapshot]
    produces: [qualification_result]
  - id: fees
    skill_ref: fee-comparison@1.0.0
    depends_on: [qualification]
    consumes: [account_scope, snapshot, target_program]
    gate: approved_program_and_scope_available
    produces: [cost_comparison]
    on_blocked: return_fee_comparison_pending
  - id: constraints
    capability_ref: identify_conversion_constraints@1.0.0
    consumes: [household, account_scope, snapshot]
    produces: [transition_constraints]

outputs:
  schema_ref: registry://types/ConversionAssessment/v1
  required_sections:
    - assessment_status
    - rationale
    - qualification_result
    - cost_comparison_or_pending_reason
    - transition_constraints
    - alternatives
    - next_steps
    - evidence_refs

policies:
  - pin_financial_snapshot
  - enforce_current_entitlement_on_every_call
  - enforce_brokerage_scope
  - require_same_scope_and_currency_for_cost_comparison
  - propagate_unknown_and_conditional_status
  - require_immutable_fact_references
  - prohibit_llm_financial_calculations

execution:
  modes: [read, propose]
  side_effects: none
  allow_write_tools: false

routing_exclusions:
  - objective: eligibility_assessment
    route_to: program-qualification
  - objective: tax_efficient_transition
    route_to: tax-efficient-transition
```

**Important:** This is an example target schema, not an assertion that these registry references or exact versions exist. The Studio must resolve each symbolic reference against the actual approved registry. A missing capability, resolver, gate, input type or tool binding is a blocking authoring issue, not permission to invent one. The planner also needs explicit data bindings for outputs consumed by later steps; the abbreviated example assumes shared typed context and a registered program resolver. A real contract must define those bindings or report them as unresolved.

The source hash, compiled contract hash, compiler/model version, resolved dependency versions, test results and approval records belong in the release manifest. A changed source or contract invalidates the relevant approvals.

## 13. Proposed Skill Authoring Studio

### 13.1 What the business user experiences

An internal web application or extension to the existing Atlas administration console is preferable to asking business users to author code. It could provide an AI-assisted editor, structured questions in business language, an example runner and a release review screen. The AI is a design-time assistant; the deployed runtime should only load approved artifacts.

Illustrative screens:

| Screen | What business sees | What the system does |
|---|---|---|
| Create skill | Name, purpose, when to use, procedure, exceptions, desired response | Create or update natural-language source |
| Examples | Advisor questions, expected results and prohibited actions | Generate candidate routing and behavior tests |
| Resolve questions | “What should happen if cost basis is missing?” | Identify ambiguous rules and unresolved dependencies |
| Capability preview | “Reads portfolio; checks eligibility; compares fees; never writes” | Resolve approved registry IDs and generate draft contract |
| Test in sandbox | Sample advisor requests, selected skills, evidence and pass/fail | Compile, validate and dry-run against synthetic fixtures |
| Review changes | Plain-English semantic diff and changed outcomes | Compare source, contract, dependencies and test results |
| Submit for approval | Business intent and expected behavior approval | Route technical and compliance review; no immediate activation |

### 13.2 Example authoring interaction

**Business SME:** “When a brokerage client has a large concentrated position, help the advisor evaluate whether Advisory would be useful. If cost basis is missing, explain the condition and do not produce a definitive tax estimate.”

**Studio:** “Should the position be in the accounts being considered for conversion, or anywhere in the household?”

**Business SME:** “Only the brokerage accounts in the conversion scope.”

**Studio:** “I can use the approved concentration measure and brokerage scope, the program qualification capability and the cost-basis status. The existing tax estimation capability requires complete lot information. I'll mark tax impact as unavailable when the required basis is missing. Should I also compare current and proposed recurring costs?”

**Business SME:** “Yes, when a target program is known. Otherwise show that the fee comparison is pending.”

**Studio preview:** Assess conversion rationale → check eligibility → compare costs if a program is known → explain constraints → return evidenced assessment. No writes or submissions. Unknown data is never treated as qualified.

This interaction is illustrative. The real Studio must first verify that the concentration measure supports the requested brokerage scope; if it does not, the preview must identify a missing capability and the skill remains unreleased.

### 13.3 Authoring-to-release architecture

```mermaid
flowchart TD
    A[Business SME writes natural-language skill and examples] --> B[AI-assisted interpretation and clarification]
    R[Approved intent, capability, type, policy and tool registries] --> B
    B --> C[Generate draft structured contract and tests]
    C --> D[Deterministic schema and registry validation]
    D -->|Unresolved capability or ambiguity| B
    D -->|Valid| E[Sandbox and golden-case tests]
    E -->|Failure| B
    E -->|Pass| F[Business semantic review]
    F --> G[Engineering and governance approval]
    G --> H[Versioned signed skill bundle]
    H --> I[Approved runtime skill registry]
    I --> J[Ask Atlas capability matcher]
```

Suggested implementation: use an LLM with structured outputs for draft generation, retrieval over approved registries for grounding, and deterministic validation (for example JSON Schema plus a typed dependency checker). The LLM is not a compiler in the strict sense: it proposes a semantic translation; deterministic checks establish structural validity, while business and technical reviews establish that the translation is acceptable.

### 13.4 Proposed design-time APIs or tools

| Tool | Input | Output |
|---|---|---|
| `author_skill` | Business text and examples | Draft source and clarification questions |
| `search_capabilities` | Required business operation | Approved capability candidates and limitations |
| `generate_contract` | Approved draft prose, registry candidates | Draft YAML/JSON, source mappings, unresolved references |
| `validate_contract` | Draft contract | Schema, types, dependency, permission and registry errors |
| `generate_skill_tests` | Source, contract and examples | Proposed positive, negative, ambiguity and policy tests |
| `dry_run_skill` | Draft bundle and synthetic cases | Proposed DAG, mocked or read-only results, trace |
| `semantic_diff` | Old and new draft bundle | Human-readable changes to meaning, routing and execution |
| `submit_skill_for_review` | Validated draft and evidence | Review record; no runtime activation |
| `publish_skill` | Approved release bundle | Immutable version registered by authorized release service |

These can be ordinary internal APIs; exposing them as authoring-only MCP tools is optional. Keep them out of the advisor-facing Ask Atlas tool allowlist. The authoring assistant must not be able to publish its own output, add arbitrary financial tool permissions or modify approval evidence. Do not require a separate LLM agent for every authoring step.

### 13.5 What happens when a capability does not exist?

Example: business requests holding-level screening for “clients holding S-NORV directly or indirectly.” If the published screenable field registry supports only household summaries, the Studio must flag the capability as missing. It may create an engineering backlog proposal specifying account/holding scope, look-through coverage, entitlement filters and expected outputs. It must not create a fictitious `screen_holdings` binding, silently substitute concentration flags, or activate the skill.

This creates an important feedback loop from business skills to the data pipeline and deterministic services: missing business capabilities become explicit requirements, rather than hidden prompt workarounds.

## 14. Ownership and governance

| Activity | Business SME | Skill Studio | Engineering | Risk / Compliance / release governance |
|---|---|---|---|---|
| Define objective, procedure, exceptions | Owns | Assists | Consulted | Reviews where relevant |
| Define example questions and expected outcomes | Owns | Suggests tests | Adds technical tests | Adds control tests |
| Define canonical financial calculation | Approves business semantics | References only | Implements approved formulas | Reviews as required |
| Generate capability contract | Reviews semantic preview | Generates draft | Owns technical validity | Reviews permissions and risk |
| Bind tools, schemas and dependency edges | Not required | Suggests registered bindings | Approves | Reviews restricted capabilities |
| Validate, test and benchmark | Reviews business outcomes | Runs sandbox | Owns technical tests | Owns control approval |
| Publish runtime version | Approves meaning | No autonomous publish | Release implementation | Authorizes per policy |

Business is still responsible for answering ambiguous policy questions; the tool removes technical syntax, not business accountability. Engineering should own registry schemas, typed contracts, reusable primitives, version compatibility, authorization enforcement and production operation. Risk and Compliance approve regulated uses, audience restrictions and any write/action policies according to firm governance.

### Release rules

- Store natural-language source, generated contract, tests and release manifest as one versioned bundle.
- Keep approved immutable releases separate from drafts; only approved versions enter runtime retrieval.
- Show semantic changes as well as code diffs; revalidate after registry, tool, policy or source changes.
- Require deterministic validation of schemas, bindings, type compatibility, dependency acyclicity, permissions, side-effect policy and required evidence.
- Enforce current entitlements independently of the skill and pinned snapshot; authorization is never derived from intent or skill text.
- Preserve the exact released skill, contract and tool versions in execution traces; support rollback to a compatible approved version.
- Apply least privilege, synthetic test fixtures, restricted authoring access and audit logging. Treat skill text and retrieved documents as untrusted inputs until approved; they cannot override platform policy.

## 15. Acceptance tests

| ID | Scenario | Required result |
|---|---|---|
| I01 | “Can Whitaker move?” | Eligibility-only skill; no unnecessary suitability workflow |
| I02 | “Should Whitaker move?” | Composite assessment with rationale, qualification and economics |
| I03 | $50K gain budget, target program unknown | Resolve or clarify missing program; no invented plan |
| I04 | Cash screening, H009 | Distinguish total cash from uncommitted cash; no misleading match |
| I05 | Discover, explain and draft in one request | Three connected objectives; no send |
| I06 | Submit approved proposal | Explicit authorization, current approval and revalidation |
| I07 | Snapshot changes mid-request | Financial calls retain pinned context; live access still checked |
| A01 | Business writes skill in plain English | Draft contract and readable preview; no YAML authoring required |
| A02 | Generated contract references unknown tool | Validation blocks release |
| A03 | Skill says read-only but contract enables write | Policy validation blocks release |
| A04 | Business text changes after approval | New draft; approvals invalidated |
| A05 | Missing cost basis | Conditional/unknown result as appropriate; no invented tax estimate |
| A06 | Only advisory account has concentration | Not sufficient justification for brokerage conversion |
| A07 | Business requests unsupported holding screen | Missing capability recorded, no invented binding |
| A08 | Compiler produces structurally valid but semantically wrong scope | Golden-case test or SME review blocks release |
| A09 | Authoring assistant attempts runtime publish | Permission denied; audit record retained |
| A10 | Approved skill dependency changes incompatibly | Block promotion or preserve compatible pinned version |

## 16. Implementation roadmap and anti-patterns

**Phase 1 — foundation:** inventory existing intents, skills and MCP tools; register typed capabilities and approved policies; create minimal contract schema, matcher, validator and golden routing examples. Manually validate the first few contracts to establish patterns.

**Phase 2 — business authoring MVP:** build a simple natural-language editor, clarification flow, contract generation, readable preview, registry resolution and synthetic test runner. Pilot with brokerage assessment and client screening. Start with read-only and propose-only skills.

**Phase 3 — governance:** add semantic diffs, approval workflow, immutable release bundles, version compatibility checks, runtime traceability and rollback.

**Phase 4 — expand:** add richer composition, multi-intent planning, more domain capabilities and approved workflow actions. Measure routing correctness, unmet prerequisites, clarification quality, unsupported-capability detection and business authoring effort.

| Avoid | Prefer |
|---|---|
| Hundreds of narrow intent labels | Composable action/domain/objective vocabulary |
| One intent per skill | Many-to-many capability matching |
| Classifier choosing all tools directly | Match approved skills and resolve dependencies |
| LLM inventing financial formulas or arbitrary DAG edges | Governed deterministic services and validated dependency planning |
| Business SMEs hand-writing technical contracts | Natural-language authoring and generated, reviewed contracts |
| Treating generated YAML as inherently trustworthy | Schema validation, semantic tests and approvals |
| Treating intent as permission | Independent authorization and confirmation gates |
| One giant skill or separate agent per skill | Modular reusable business skills |

## 17. Final recommendation

Maintain three independently versioned runtime registries: intent taxonomy (what the advisor wants), skill/capability registry (how the business handles it and what it can deliver), and tool registry (what the system can execute). Add a design-time Skill Authoring Studio that compiles business-authored procedures into validated draft contracts for those registries.

The target experience is **business writes the playbook; the system drafts the technical contract; engineering validates the integration; governance approves release; Ask Atlas executes only the approved version.** This preserves business ownership without making every business SME a software engineer.

### Scope and assumptions

This document consolidates the preceding Ask Atlas intent/skill proposal and extends it with a suggested authoring workflow, contract schema and governance model. The examples are illustrative, not validated against a live Atlas runtime. Exact registry names, schemas, capability availability, business approval roles and deployment technology require confirmation during implementation. The document intentionally preserves the separation between deterministic pipeline calculations and agentic interpretation; it does not propose moving financial calculations into generated skills.
