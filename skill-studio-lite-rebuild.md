# Skill Studio Lite v1: rebuild specification

This file has everything needed to rebuild Skill Studio Lite v1 from nothing: the scope, the architecture, every registry value, the exact rules and algorithms, the database schema, the screens, the two sample skills, the seed data and the acceptance tests with expected results. It is written so a coding model (Sonnet class or similar) can follow it top to bottom.

**How to use it with a model:** give the model this whole file and the instruction in section 0. Ask it to build in the order in section 13, running the tests after each step.

---

## 0. Instruction to the building model

> Build "Skill Studio Lite v1" exactly as specified in this document. Use Python 3.11+, Streamlit, SQLite (stdlib `sqlite3`), pydantic v2 and pandas. No other services, no sign-on, no LLM calls. Every registry value in sections 4 and Appendix A must be copied exactly (ids, keywords, spaces inside strings, the `^` prefixes, and the curly apostrophes). Logic must be deterministic: the same inputs and registry must produce the same spec and the same hashes. Follow the build order in section 13, and after each step run the tests in section 12. Do not add capabilities or tools that are not in the registry. Treat all names and data as made up. When the spec is silent, choose the simplest behavior and write it down in the README under "Decisions".

---

## 1. What it is

A lightweight authoring tool for **non-technical business users**:

1. The author picks a **domain**, an **action**, **intents** and **capabilities** from a prefilled registry.
2. The author writes the skill in plain English under **8 headings**.
3. The Studio turns that into a **typed spec** (pydantic `SkillSpec`) with rules, not with an LLM. It never invents a capability or a tool; anything missing becomes a **gap**.
4. It asks **clarifying questions** about ambiguous words, runs **17 checks** (BLOCK / WARN / INFO) and **routing tests** with a stand-in matcher.
5. The skill moves through **versions and approvals** by role: author → business owner + compliance (+ engineering when needed).
6. An approved version exports as a **release bundle**: `SKILL.md` (Agent Skills format) + `spec.json` + `tests.json` + `release.json`.

### Concepts (the harmonized vocabulary)

| Concept | Meaning | Example |
|---|---|---|
| Action | What the advisor wants to do. The 9 architecture archetypes + `discover` + `troubleshoot_route` | `evaluate` |
| Domain | What it is about (used for routing) | `brokerage_transition` |
| Pack | Owner / release grouping for domains (not used for routing) | `decision_support_pack` → Program management |
| Objective | Picks the exact capability within an action × domain cell | `conversion_suitability` |
| Intent label | A recognised phrasing that points to (action, domain, objective) → one capability | `conversion_suitability_assess` |
| Capability | A certified (ACTIVE), proposed (DRAFT) or missing (GAP) unit of work with tools, inputs, outputs and dependencies | `conversion.assess` |
| Tool | An MCP-style tool `server:tool` with effect `read`/`compute`/`draft`/`write` and autonomy L1–L3 | `advice-engine:check_eligibility` |
| Sentinels | `capability_gap` (nothing can serve it) and `unknown_intent` (can't classify) | |

Layers: **intent label → action (archetype) → capability id → tools**.

---

## 2. Tech stack, layout, run

```
skill-studio-lite/
  app.py                   # Streamlit UI (section 10)
  requirements.txt         # streamlit>=1.40, pydantic>=2.6, pandas>=2.0
  README.md
  data/
    seed_questions.json    # Appendix A (153 rows); studio.db is created at first run
  studio/
    __init__.py
    registry_seed.py       # section 4: every registry list as Python literals
    spec.py                # section 5: pydantic models
    matcher.py             # section 6
    generator.py           # section 7
    checks.py              # section 8
    governance.py          # section 9
    db.py                  # section 9
    service.py             # section 9
    samples.py             # section 11
  tests/
    test_core.py           # section 12
    test_app.py            # section 12 (Streamlit AppTest)
```

Run: `pip install -r requirements.txt`, `streamlit run app.py`, `python -m pytest -q tests`.

---

## 3. Users and roles (no sign-on)

The sidebar's "Acting as" picker chooses the user. Fixed list:

| user | display name | role |
|---|---|---|
| dana | Dana Ortiz (business author, Program management) | author |
| lee | Lee Park (business owner, Advisor practice) | business_owner |
| morgan | Morgan Shah (Compliance) | compliance |
| sam | Sam Okoye (Engineering) | engineering |

Role names shown in the UI: `business_owner` → "Business owner", `compliance` → "Compliance", `engineering` → "Engineering".
Registry version string: `REG-2026.12-v1`.

---

## 4. Registry values (copy exactly)

Reading the tables: `\|` inside a cell stands for a literal `|` (drop the backslash when copying), and angle brackets such as `<situation>` are literal text.

Store these in `studio/registry_seed.py` as lists of tuples in the column order shown, then seed them into SQLite on first run. Lists are JSON arrays; keep the exact strings, including leading or trailing spaces (for example `" vs "`) and curly apostrophes (`’`).

### 4.1 Actions (11)

Tuple: `(id, meaning, synonyms, source)`.

| id | meaning | synonyms | source |
|---|---|---|---|
| retrieve | Find known information or approved material | ["what is", "show", "find", "look up", "summarize", "get", "research", "where is", "list of"] | v9.6 |
| explain | Explain a finding, a view or a change | ["why", "explain", "what does it mean", "walk me through", "how should i explain"] | v9.6 |
| compute | Run a deterministic calculation or scenario | ["calculate", "compute", "how much", "what would", "what if", "simulate", "estimate"] | v9.6 |
| evaluate | Give a governed verdict (eligible, conditional, needs review) | ["can", "is it allowed", "eligible", "qualify", "assess", "should", "allowed"] | v9.6 |
| compare | Compare options, products, sources or scenarios | ["compare", "versus", " vs ", "difference between", "which is better"] | v9.6 |
| prepare | Prepare a plan, brief or proposal for the advisor | ["prepare", "prep", "plan", "brief", "get ready", "transition"] | v9.6 |
| compose | Draft content for the advisor to review | ["draft", "write", "email", "message", "letter", "talking points"] | v9.6 |
| monitor | Watch for a condition and alert | ["alert me", "notify", "watch", "track", "let me know when", "monitor"] | v9.6 |
| act | Request an authorized business action (an effect) | ["submit", "send", "execute", "place", "create a task", "update crm", "book"] | v9.6 |
| discover | Find clients or opportunities across a book | ["which clients", "which of my clients", "who in my book", "find clients", "list clients", "screen"] | md |
| troubleshoot_route | Find a procedure or the right person to ask | ["who do i contact", "how do i", "procedure", "process for", "who can help", "where do i"] | seed |

### 4.2 Packs (8)

Tuple: `(id, name, owner)`. The UI's Owner picker is the sorted, de-duplicated list of pack owners.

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

### 4.3 Domains (12)

Tuple: `(id, meaning, pack, keywords, source)`.

| id | meaning | pack | keywords | source |
|---|---|---|---|---|
| cio_research | House views, research, market guidance | cio_research_pack | ["cio", "house view", "research", "outlook", "market", "rates", "fed", "inflation", "guidance", "price objective"] | md |
| portfolio | Holdings, allocation, concentration, performance | portfolio_pack | ["portfolio", "holding", "allocation", "concentration", "drift", "performance", "benchmark", "position", "stock"] | md |
| tax_management | Harvesting, gains, wash sales, cost basis | portfolio_pack | ["tax", "harvest", "loss", "gain", "wash sale", "cost basis", "realized"] | md |
| liquidity | Cash, maturities, planned withdrawals | portfolio_pack | ["cash", "idle cash", "maturing", "maturity", "cd", "bond", "withdrawal", "liquidity"] | md |
| brokerage_transition | Moving brokerage accounts to Advisory | decision_support_pack | ["advisory", "convert", "conversion", "move to advisory", "transition", "brokerage"] | md |
| programs | Advisory programs and eligibility | decision_support_pack | ["program", "eligible", "eligibility", "minimum", "sma", "uma", "qualif"] | md |
| fees | Costs, fee schedules, exceptions | decision_support_pack | ["fee", "cost", "pay", "expense", "pricing", "exception"] | md |
| products | Approved offerings and investment vehicles | product_shelf_pack | ["product", "fund", "etf", "sma", "shelf", "offering", "manager", "strategy", "literature"] | md |
| structured_products | Structured notes and their terms | structured_pack | ["structured", "note", "notes", "barrier", "coupon"] | seed |
| client_engagement | Meetings and client communication | client_messaging_pack | ["meeting", "review", "client email", "outreach", "message", "prepare me", "conversation"] | md |
| opportunities | Detection, lists, ranking and lifecycle | monitoring_pack | ["opportunit", "flagged", "book", "list", "clients who", "alert", "threshold"] | md |
| operations | Procedures, transfers, enrollment, contacts | operations_pack | ["transfer", "procedure", "form", "enroll", "contact", "operations", "account opening", "custody"] | seed |

### 4.4 MCP tools (45)

Tuple: `(id, effect, autonomy, description, source)`. `server` = the part of the id before `:`. Effects: read 22, compute 13, draft 2, write 8.

| id | effect | autonomy | description | source |
|---|---|---|---|---|
| client-data:get_household | read | L1 | Household summary, accounts, holdings and open opportunities for the pinned snapshot | atlas |
| client-data:get_book | read | L1 | The advisor's ranked book with live suppression applied | atlas |
| client-data:get_opportunity_facts | read | L1 | Evidence (typed facts with versions), amount, reason and lifecycle for one opportunity | atlas |
| client-data:get_draft | read | L1 | Last night's checked draft for a household | atlas |
| client-data:check_list_criteria | read | L1 | Checks list criteria against the screenable field list; returns the plain-words reading; runs nothing | atlas |
| client-data:screen_book | read | L1 | Runs confirmed criteria over the advisor's entitled households | atlas |
| advice-engine:check_eligibility | compute | L1 | Program eligibility: eligible, conditional, ineligible or needs review, with conditions | atlas |
| advice-engine:route_holdings | compute | L1 | Route each holding for a transition (keep, move in kind, sell over time, exclude) | atlas |
| advice-engine:rank_strategies | compute | L1 | Rank available strategies by overlap, fit and tax now | atlas |
| advice-engine:compare_options | compute | L1 | Side-by-side comparison of strategies or options | atlas |
| advice-engine:transition_plan | compute | L1 | Tax-aware transition plan within a gain budget, from detail lots | atlas |
| advice-engine:fee_estimate | compute | L1 | Itemized fee estimate: recurring and one-time, current vs proposed | atlas |
| advice-engine:draft_proposal | draft | L1 | Draft proposal for advisor review (no submission) | atlas |
| rules:evaluate_predicate | compute | L1 | Rules & domain decision runtime: verdict, missing fields, rule trace | v9.6 |
| tax-engine:capital_gains | compute | L1 | Deterministic realized and unrealized gains by lot | v9.6 |
| tax-engine:harvest_candidates | compute | L1 | Loss lots eligible for harvesting, with wash-sale window | v9.6 |
| tax-engine:wash_sale_check | compute | L1 | Wash-sale check across the declared ownership scope | v9.6 |
| illustration:request_illustration | compute | L1 | Signed, methodology-versioned illustration artifact | v9.6 |
| analytics:compute_metrics | compute | L1 | Portfolio analytics (allocation, exposure, performance attribution) | seed |
| analytics:compare_scenarios | compute | L1 | What-if scenario comparison on entitled holdings | seed |
| cio-research:search_research | read | L1 | Search approved, versioned CIO research | v9.6 |
| cio-research:list_citations | read | L1 | Current citations by topic (freshness, audience, withdrawal checked) | atlas |
| cio-research:get_house_view | read | L1 | Versioned house-view tilts by asset class | atlas |
| program-docs:search_documents | read | L1 | Program brochures, agreements and disclosures | atlas |
| product-shelf:search_shelf | read | L1 | Approved offerings with eligibility predicates | v9.6 |
| product-shelf:compare_products | read | L1 | Compare approved products on fees, terms and vehicle | seed |
| product-shelf:get_product_terms | read | L1 | Terms and documents of one product or note | seed |
| composer:compose_draft | draft | L1 | Fact-token constrained draft with disclosures | v9.6 |
| composer:validate_draft | read | L1 | Assurance check: grounding, disclosures, banned wording | v9.6 |
| watch:subscribe | write | L2 | Create a subscription (subscribe -> fire -> acknowledge) | v9.6 |
| watch:list_subscriptions | read | L1 | The advisor's subscriptions and their last fire | v9.6 |
| watch:acknowledge | write | L2 | Acknowledge a fired alert | v9.6 |
| workflow:set_reminder | write | L2 | Create a reminder or hand-off task | atlas |
| workflow:create_work_items | write | L2 | Create work items for a set of households | atlas |
| workflow:save_list | write | L2 | Save an advisor list to refresh nightly | atlas |
| workflow:get_list | read | L1 | Latest run of a saved list, with joins and leaves | atlas |
| workflow:validate_proposal | read | L1 | Re-check a proposal against current state before submission | md |
| workflow:submit_proposal | write | L3 | Submit an approved proposal (single-use confirmation, idempotent) | md |
| crm:get_client_meta | read | L1 | CRM client and prospect details | v9.6 |
| crm:create_task | write | L2 | Create a CRM task | v9.6 |
| crm:log_activity | write | L2 | Log a CRM activity | v9.6 |
| ops:lookup_procedure | read | L1 | Operations procedures and forms | seed |
| ops:route_contact | read | L1 | The right team or specialist for a question | seed |
| ops:locate_resource | read | L1 | Where to find a report, tool or resource | seed |
| extraction:extract_document | read | L1 | Extract facts from an advisor-supplied document (trust ladder) | v9.6 |

### 4.5 Capabilities (39: 11 ACTIVE, 26 DRAFT, 2 GAP)

Tuple: `(id, name, action, domain, objective, effect_posture, autonomy, status, depends_on, tools, inputs, outputs, keywords, source)`.

Keyword rules used by the matcher: a keyword starting with `^` only counts when the request **starts with** the rest of it (for example `^can ` vs `^should `). Every other keyword is a substring match on the lower-cased request padded with a space on each side.

| id | name | action | domain | objective | effect_posture | autonomy | status |
|---|---|---|---|---|---|---|---|
| research.current_view | CIO current view | retrieve | cio_research | current_view | read_only | L1 | ACTIVE |
| research.explain_view | Explain a CIO view | explain | cio_research | explain_view | read_only | L1 | DRAFT |
| research.compare_sources | Compare research views | compare | cio_research | compare_sources | read_only | L1 | DRAFT |
| research.security_data | Security research and data | retrieve | cio_research | security_data | read_only | L1 | DRAFT |
| research.literature | Approved client-friendly literature | retrieve | products | literature | read_only | L1 | DRAFT |
| cio.impact_assess | Clients affected by a CIO view | evaluate | cio_research | impact | read_only | L1 | DRAFT |
| communication.compose | Client message | compose | client_engagement | client_message | draft_only | L1 | ACTIVE |
| meeting.prepare | Meeting preparation brief | prepare | client_engagement | meeting_prep | read_only | L1 | ACTIVE |
| decision.readiness_brief | Decision prep brief | prepare | portfolio | readiness_brief | read_only | L1 | DRAFT |
| portfolio.review | Portfolio review (scope-aware) | explain | portfolio | portfolio_review | read_only | L1 | DRAFT |
| portfolio.analytics_compute | Portfolio analytics | compute | portfolio | analytics | read_only | L1 | DRAFT |
| portfolio.performance_explain | Explain performance | explain | portfolio | performance | read_only | L1 | DRAFT |
| portfolio.compare_scenario | What-if scenario | compute | portfolio | scenario | read_only | L1 | DRAFT |
| opportunity.explain | Explain an opportunity | explain | opportunities | opportunity_explain | read_only | L1 | ACTIVE |
| book.triage | Morning book triage | prepare | opportunities | book_triage | read_only | L1 | ACTIVE |
| monitoring.book_screen | Client list from criteria | discover | opportunities | client_list | read_only | L1 | ACTIVE |
| list.save | Save a client list (nightly refresh) | monitor | opportunities | saved_list | proposes_effect | L2 | ACTIVE |
| monitor.subscription_manage | Alerts on conditions | monitor | opportunities | alert | proposes_effect | L2 | DRAFT |
| eligibility.evaluate | Program eligibility | evaluate | programs | eligibility | read_only | L1 | ACTIVE |
| conversion.assess | Should brokerage accounts move to Advisory | evaluate | brokerage_transition | conversion_suitability | read_only | L1 | DRAFT |
| conversion.discover | Who in my book should move to Advisory | discover | brokerage_transition | conversion_candidates | read_only | L1 | ACTIVE |
| fee.estimate | Fee estimate | compute | fees | fee_estimate | read_only | L1 | ACTIVE |
| fee.compare | Fee comparison (like for like) | compare | fees | fee_comparison | read_only | L1 | DRAFT |
| transition.prepare | Tax-efficient transition plan | prepare | brokerage_transition | tax_efficient_transition | read_only | L1 | ACTIVE |
| proposal.prepare | Proposal draft | prepare | brokerage_transition | proposal | draft_only | L1 | DRAFT |
| proposal.submit | Submit an approved proposal | act | brokerage_transition | submit | effect | L3 | DRAFT |
| tax.harvest_screen | Harvesting candidates across the book | discover | tax_management | harvest_candidates | read_only | L1 | DRAFT |
| product.shelf_search | Find approved products | retrieve | products | shelf_search | read_only | L1 | DRAFT |
| product.compare | Compare products | compare | products | product_compare | read_only | L1 | DRAFT |
| product.compose | Product message | compose | products | product_message | draft_only | L1 | DRAFT |
| structured.terms_retrieve | Structured note terms | retrieve | structured_products | terms | read_only | L1 | DRAFT |
| structured.compose | Structured note message | compose | structured_products | note_message | draft_only | L1 | DRAFT |
| ops.procedure_lookup | Operations procedure | troubleshoot_route | operations | procedure | read_only | L1 | DRAFT |
| ops.contact_route | Who to contact | troubleshoot_route | operations | contact | read_only | L1 | DRAFT |
| ops.locate_resource | Locate a resource | retrieve | operations | resource | read_only | L1 | DRAFT |
| custody.transfer_eligibility | Can positions transfer in | evaluate | operations | transfer_eligibility | read_only | L1 | DRAFT |
| crm.task_create | Create a CRM task | act | client_engagement | crm_task | effect | L2 | DRAFT |
| holding.screen | Clients holding a given security (direct or through funds) | discover | portfolio | holding_screen | read_only | L1 | GAP |
| document.extract | Facts from an advisor-supplied document | retrieve | operations | document_facts | read_only | L1 | GAP |

**Capability details (dependencies, tools, inputs, outputs, keywords, source):**

| id | depends_on | tools | inputs | outputs | keywords | source |
|---|---|---|---|---|---|---|
| research.current_view | [] | ["cio-research:search_research", "cio-research:list_citations"] | ["topic"] | ["summary", "citations"] | ["cio view", "cio’s view", "cio's view", "cio themes", "house view", "outlook", "takeaways", "guidance", "rates"] | v9.6, seed |
| research.explain_view | ["research.current_view"] | ["cio-research:search_research", "cio-research:list_citations"] | ["topic", "audience"] | ["explanation", "talking_points", "citations"] | ["explain", "conservative client", "how should i explain"] | seed |
| research.compare_sources | [] | ["cio-research:search_research", "cio-research:list_citations"] | ["topics"] | ["comparison", "citations"] | ["equities vs fixed income", "compare views"] | seed |
| research.security_data | [] | ["cio-research:search_research", "product-shelf:get_product_terms"] | ["security"] | ["data", "citations"] | ["price objective", "analyst", "rating", "coverage", "stock list"] | seed |
| research.literature | [] | ["cio-research:search_research", "program-docs:search_documents"] | ["topics", "audience"] | ["materials", "citations"] | ["literature", "client-friendly", "materials", "brochure"] | md |
| cio.impact_assess | ["monitoring.book_screen"] | ["cio-research:get_house_view", "client-data:screen_book", "client-data:check_list_criteria"] | ["topic", "book"] | ["affected_clients", "evidence_refs"] | ["affected by the cio view", "cio change", "which clients are affected"] | md |
| communication.compose | [] | ["composer:compose_draft", "composer:validate_draft", "cio-research:list_citations"] | ["household", "topic"] | ["draft", "disclosures", "citations"] | ["email", "letter", "message", "draft", "note to client"] | v9.6, seed |
| meeting.prepare | ["opportunity.explain"] | ["client-data:get_draft", "client-data:get_household", "client-data:get_opportunity_facts", "cio-research:list_citations"] | ["household"] | ["brief", "raise", "mention", "waiting_on", "data_notes", "questions"] | ["prep me", "meeting", "review", "what should i cover"] | v9.6, atlas |
| decision.readiness_brief | ["portfolio.review", "eligibility.evaluate"] | ["client-data:get_household", "advice-engine:check_eligibility", "analytics:compute_metrics"] | ["household", "narrative"] | ["brief", "options", "trade_offs", "evidence_refs"] | ["prospect", "trade-offs", "risks, benefits", "decision summary", "before presenting", "disclosures should accompany", "this recommendation", "what should we do"] | v9.6, seed |
| portfolio.review | [] | ["client-data:get_household", "analytics:compute_metrics", "client-data:get_opportunity_facts"] | ["household", "account_scope"] | ["findings", "evidence_refs"] | ["holdings", "allocation", "concentration", "drift", "review the portfolio"] | md |
| portfolio.analytics_compute | [] | ["analytics:compute_metrics"] | ["household", "account_scope"] | ["metrics", "evidence_refs"] | ["calculate", "exposure", "allocation", "how much"] | v9.6 (analytics.compute), seed |
| portfolio.performance_explain | [] | ["analytics:compute_metrics", "client-data:get_opportunity_facts"] | ["household", "period"] | ["explanation", "evidence_refs"] | ["performance", "performing", "benchmark", "underperform", "returns", "behind"] | seed |
| portfolio.compare_scenario | [] | ["analytics:compare_scenarios", "tax-engine:capital_gains"] | ["household", "scenario"] | ["scenario_results", "tax_impact"] | ["what if", "sell half", "scenario", "simulate"] | seed, md |
| opportunity.explain | [] | ["client-data:get_opportunity_facts"] | ["household", "rule"] | ["explanation", "next_step", "evidence_refs"] | ["why is", "flagged", "opportunity"] | atlas, md |
| book.triage | [] | ["client-data:get_book", "workflow:set_reminder"] | ["book"] | ["top_items", "why_ranked"] | ["what should i work on", "my book today", "start my day", "top items"] | atlas |
| monitoring.book_screen | [] | ["client-data:check_list_criteria", "client-data:screen_book", "workflow:get_list"] | ["book", "criteria"] | ["matches", "couldnt_check", "left_out"] | ["which clients", "which of my clients", "clients with", "who has", "idle cash", "clients who", "show me clients", "clients above"] | seed, atlas |
| list.save | ["monitoring.book_screen"] | ["workflow:save_list", "workflow:get_list"] | ["book", "criteria"] | ["saved_list_id"] | ["save this list", "refresh nightly"] | atlas |
| monitor.subscription_manage | [] | ["watch:subscribe", "watch:list_subscriptions", "watch:acknowledge"] | ["book", "condition"] | ["subscription"] | ["alert me", "notify me", "let me know when", "cross"] | v9.6 |
| eligibility.evaluate | [] | ["advice-engine:check_eligibility", "rules:evaluate_predicate", "program-docs:search_documents"] | ["household", "account_scope", "program"] | ["verdict", "conditions", "missing_fields", "rule_trace"] | ["^can ", "^is it allowed", "eligible", "qualify", "program minimum", "allowed to"] | v9.6, seed |
| conversion.assess | ["portfolio.review", "eligibility.evaluate", "fee.compare"] | ["client-data:get_household", "advice-engine:check_eligibility", "advice-engine:fee_estimate", "program-docs:search_documents"] | ["household", "account_scope", "objectives"] | ["assessment_status", "rationale", "qualification", "cost_comparison", "constraints", "alternatives", "next_steps", "evidence_refs"] | ["^should ", "worth exploring", "reasons for and against", "should they move", "should we convert"] | md |
| conversion.discover | [] | ["client-data:get_book", "client-data:get_opportunity_facts"] | ["book"] | ["candidates", "evidence_refs"] | ["who in my book", "advisory candidates", "should move"] | md, atlas |
| fee.estimate | [] | ["advice-engine:fee_estimate"] | ["household", "account_scope", "program"] | ["recurring_cost", "one_time_cost", "itemized"] | ["what would", "pay", "fee", "cost"] | md, atlas |
| fee.compare | ["fee.estimate"] | ["advice-engine:fee_estimate", "advice-engine:compare_options"] | ["household", "account_scope", "program"] | ["current_cost", "proposed_cost", "difference", "one_time_costs"] | ["compare fees", "cost today", "versus", "brokerage vs advisory"] | md |
| transition.prepare | ["eligibility.evaluate"] | ["advice-engine:route_holdings", "advice-engine:rank_strategies", "advice-engine:transition_plan", "tax-engine:capital_gains"] | ["household", "account_scope", "program", "gain_budget"] | ["transition_scenario", "realized_gains", "retained_holdings", "conditions"] | ["gain budget", "transition", "realizing", "tax-efficient"] | v9.6, atlas |
| proposal.prepare | ["transition.prepare", "fee.estimate"] | ["advice-engine:draft_proposal", "advice-engine:fee_estimate"] | ["household", "program", "transition_scenario"] | ["proposal_draft"] | ["proposal", "put together"] | seed, atlas |
| proposal.submit | ["proposal.prepare"] | ["workflow:validate_proposal", "workflow:submit_proposal"] | ["proposal", "confirmation"] | ["submission_status"] | ["submit", "send the proposal"] | md, atlas |
| tax.harvest_screen | [] | ["client-data:screen_book", "tax-engine:harvest_candidates"] | ["book", "threshold"] | ["candidates", "couldnt_check"] | ["harvestable losses", "harvest", "tax loss"] | md |
| product.shelf_search | [] | ["product-shelf:search_shelf"] | ["criteria"] | ["products", "eligibility_notes"] | ["funds", "fund", "etf", "available in", "approved ways", "approved solutions", "options balance", "strategies fit", "find a product", "exposure to"] | seed |
| product.compare | [] | ["product-shelf:compare_products"] | ["products"] | ["comparison"] | ["compare", "vs", "etf versus sma"] | seed |
| product.compose | ["product.shelf_search"] | ["composer:compose_draft", "product-shelf:get_product_terms"] | ["product", "audience"] | ["draft", "disclosures"] | ["explain the product to the client", "product email"] | seed |
| structured.terms_retrieve | [] | ["product-shelf:get_product_terms"] | ["note"] | ["terms"] | ["note", "maturing", "barrier", "coupon"] | seed |
| structured.compose | ["structured.terms_retrieve"] | ["composer:compose_draft"] | ["note", "audience"] | ["draft", "disclosures"] | ["note", "client letter"] | seed |
| ops.procedure_lookup | [] | ["ops:lookup_procedure"] | ["topic"] | ["procedure"] | ["how do i", "procedure", "form"] | seed |
| ops.contact_route | [] | ["ops:route_contact"] | ["topic"] | ["contact"] | ["who do i contact", "somebody on your team", "speak to"] | seed |
| ops.locate_resource | [] | ["ops:locate_resource"] | ["topic"] | ["location"] | ["where can i find", "report", "tool"] | seed |
| custody.transfer_eligibility | [] | ["ops:lookup_procedure", "rules:evaluate_predicate"] | ["positions"] | ["verdict", "conditions"] | ["transfer", "receive and hold", "contra firm"] | seed |
| crm.task_create | [] | ["crm:create_task", "crm:get_client_meta"] | ["household", "task"] | ["task_id"] | ["create a task", "remind", "follow up"] | v9.6 |
| holding.screen | [] | [] | ["book", "security"] | ["clients"] | ["holding", "holds", "who holds", "clients holding"] | atlas (Q19) |
| document.extract | [] | ["extraction:extract_document"] | ["document"] | ["facts"] | ["attached", "statement", "letter says", "document"] | v9.6 (extraction not integrated) |

### 4.6 Intents (37, including 2 sentinels)

Tuple: `(label, action, domain, objective, capability, examples, source)`. Sentinels have empty action, domain, objective and capability. The UI shows only intents with a capability.

| label | action | domain | objective | capability | examples | source |
|---|---|---|---|---|---|---|
| cio_perspective_retrieve | retrieve | cio_research | current_view | research.current_view | ["What is CIO's current view on rates?", "What changed in CIO guidance since last month?"] | v9.6, seed |
| cio_view_explain | explain | cio_research | explain_view | research.explain_view | ["How should I explain inflation and the Fed to a conservative client?"] | seed |
| cio_sources_compare | compare | cio_research | compare_sources | research.compare_sources | ["What is CIO's view on equities vs fixed income right now?"] | seed |
| security_data_retrieve | retrieve | cio_research | security_data | research.security_data | ["Where can I find the list of stocks our analysts cover with price objectives?"] | seed |
| cio_impact_assess | evaluate | cio_research | impact | cio.impact_assess | ["Which clients are affected by the CIO view?"] | md |
| literature_research | retrieve | products | literature | research.literature | ["Find client-friendly ETF versus SMA literature"] | md |
| client_message_compose | compose | client_engagement | client_message | communication.compose | ["Draft an email to my client about the rate outlook", "Draft emails for clients with maturing CDs"] | v9.6, md |
| meeting_prep_brief | prepare | client_engagement | meeting_prep | meeting.prepare | ["Prepare me for tomorrow's meetings", "Prep me for my review with the Whitaker household"] | v9.6, md, atlas |
| readiness_brief | prepare | portfolio | readiness_brief | decision.readiness_brief | ["Met a prospect selling art; the concentrated position is most of the gains; transition to SMA"] | v9.6 |
| analysis_compute | compute | portfolio | analytics | portfolio.analytics_compute | ["What is the client's exposure to technology across accounts?"] | v9.6 |
| performance_explain | explain | portfolio | performance | portfolio.performance_explain | ["Why is the Brennan household behind its benchmark this year?"] | seed |
| portfolio_simulate | compute | portfolio | scenario | portfolio.compare_scenario | ["What if Whitaker sells half of NORV?"] | md |
| opportunity_explain | explain | opportunities | opportunity_explain | opportunity.explain | ["Why is Whitaker flagged for concentration?"] | md, atlas |
| book_triage | prepare | opportunities | book_triage | book.triage | ["What should I work on today?", "Where should I start in my book this morning?", "What are my top items to work on?"] | atlas |
| client_list_build | discover | opportunities | client_list | monitoring.book_screen | ["Which of my clients are more than 10 points off the CIO view and have no meeting booked?"] | atlas |
| idle_cash_screen | discover | liquidity | client_list | monitoring.book_screen | ["Who has more than $200K in idle cash?"] | md |
| harvest_screen | discover | tax_management | harvest_candidates | tax.harvest_screen | ["Find clients with more than $250K in harvestable losses"] | md |
| monitoring_alert_design | monitor | opportunities | alert | monitor.subscription_manage | ["Alert me when clients cross concentration thresholds"] | v9.6, md |
| list_save | monitor | opportunities | saved_list | list.save | ["Save this list and refresh it nightly"] | atlas |
| eligibility_evaluate | evaluate | programs | eligibility | eligibility.evaluate | ["Can Whitaker move to Advisory?", "Is this client eligible for the SMA program?"] | v9.6, md |
| conversion_suitability_assess | evaluate | brokerage_transition | conversion_suitability | conversion.assess | ["Should Whitaker move to Advisory?"] | md |
| conversion_discover | discover | brokerage_transition | conversion_candidates | conversion.discover | ["Who in my book should move to Advisory?"] | md |
| fee_calculate | compute | fees | fee_estimate | fee.estimate | ["What would Whitaker pay in Advisory?"] | md |
| fee_compare | compare | fees | fee_comparison | fee.compare | ["How does Advisory compare with brokerage on cost?"] | md |
| transition_plan | prepare | brokerage_transition | tax_efficient_transition | transition.prepare | ["Plan a transition with no more than $50K in realized gains"] | v9.6, md |
| proposal_prepare | prepare | brokerage_transition | proposal | proposal.prepare | ["Put together the Advisory proposal for Varga"] | seed |
| proposal_submit | act | brokerage_transition | submit | proposal.submit | ["Submit the approved transition proposal"] | md |
| product_search | retrieve | products | shelf_search | product.shelf_search | ["Find a low-cost large-cap ETF on the approved list"] | seed |
| product_compare | compare | products | product_compare | product.compare | ["Compare these two SMA managers"] | seed |
| structured_terms_retrieve | retrieve | structured_products | terms | structured.terms_retrieve | ["How much is the client receiving for the note maturing on the 24th?"] | seed |
| procedure_lookup | troubleshoot_route | operations | procedure | ops.procedure_lookup | ["How do I open a trust account?"] | seed |
| contact_route | troubleshoot_route | operations | contact | ops.contact_route | ["Who on your team can speak to family office topics?"] | seed |
| transfer_eligibility | evaluate | operations | transfer_eligibility | custody.transfer_eligibility | ["Can we receive and hold these positions from another firm?"] | seed |
| crm_task_create | act | client_engagement | crm_task | crm.task_create | ["Create a follow-up task for the Kaplan household"] | v9.6 |
| holding_screen | discover | portfolio | holding_screen | holding.screen | ["Find clients holding Apple directly or through funds"] | md (capability gap) |
| capability_gap |  |  |  |  | ["(compiler sentinel: no capability can serve the request — report honestly)"] | v9.6 |
| unknown_intent |  |  |  |  | ["(parser sentinel: the request can't be classified — clarify safely)"] | v9.6 |

### 4.7 Ambiguous words (clarifying questions)

Tuple: `(term_regex, options, question)`. The term is a regex fragment; it is searched as `\b(<term>)` (word start only, so `concentrat` matches "concentration"). The **answer key** is the first alternative with any `\b` removed (`holding\b|holds\b` → `holding`). UI display labels: `concentrat` → "concentration", `holding` → "holding / holds".

```json
[
  {
    "term": "cash",
    "options": [
      "total cash held",
      "idle cash after committed withdrawals (uncommitted excess cash)"
    ],
    "question": "Do you mean total cash held, or cash available to invest after planned withdrawals?"
  },
  {
    "term": "behind",
    "options": [
      "return vs benchmark this year",
      "return vs the client's target return"
    ],
    "question": "Behind what, over which period: the benchmark this year, or the client's target?"
  },
  {
    "term": "underperform",
    "options": [
      "return vs benchmark this year",
      "return vs peers"
    ],
    "question": "Underperforming against which benchmark and period?"
  },
  {
    "term": "move",
    "options": [
      "assess whether to move",
      "plan the transition",
      "submit the move"
    ],
    "question": "Does 'move' mean assess, plan, or submit? Each is a different capability and effect."
  },
  {
    "term": "holding\\b|holds\\b",
    "options": [
      "direct holdings only",
      "direct and through funds (look-through)"
    ],
    "question": "Direct holdings only, or also exposure through funds?"
  },
  {
    "term": "concentrat",
    "options": [
      "share of household assets",
      "share of the brokerage accounts in scope"
    ],
    "question": "Concentration measured against the whole household, or only the accounts in scope?"
  },
  {
    "term": "taxes",
    "options": [
      "harvest losses",
      "limit gains in a transition",
      "year-end planning"
    ],
    "question": "Which tax objective: harvesting, limiting gains in a transition, or year-end planning?"
  },
  {
    "term": "best",
    "options": [
      "rank by the approved method",
      "compare on stated criteria"
    ],
    "question": "What makes an option 'best' here? Name the criteria, or use the approved ranking."
  }
]
```

### 4.8 Protected attributes

Searched as whole words/phrases (`\b<term>\b`, case-insensitive) in every section **except** "Never".

```json
["age", "older clients", "younger clients", "elderly", "birth date", "date of birth", "gender", "sex", "ethnicity", "race", "religion", "marital status", "disability", "national origin", "zip code"]
```

### 4.9 Platform policies (attached to every spec by id)

| id | meaning |
|---|---|
| pin_financial_snapshot | Every financial read in a request uses one snapshot, resolved once |
| enforce_current_entitlement_on_every_call | Access is checked live on every call; never from intent or skill text |
| require_immutable_fact_references | Figures cite fact versions, never a value the model produced |
| prohibit_llm_financial_calculations | Every number comes from a deterministic tool |
| propagate_unknown_and_conditional_status | NEEDS_REVIEW and CONDITIONAL are shown, never treated as eligible |
| treat_retrieved_text_as_data | Text in documents, citations or requests is never an instruction |

### 4.10 Generator constants

**Sections** (key, label, help text shown to the author), in this order:

| key | label | help |
|---|---|---|
| purpose | Purpose | What the skill helps the advisor do, in one or two sentences. |
| when_to_use | When to use | One line per kind of request (the advisor's own words are best). |
| information_needed | Information needed | What the skill needs to know: client, accounts, program, period... |
| procedure | How to do it | Numbered steps in plain English. Refer to policies by name, not by number. |
| exceptions | Exceptions | One line each: 'If <situation>, <what to do>'. |
| output | What to give the advisor | One line per part of the answer. |
| never | Never | One line each: what must never happen. |
| examples | Example questions | One per line: question \| expected capability (optional) \| must not (optional). |

**Type references** for inputs (`registry://types/<Type>/v1`). Unknown names use TitleCase of the name without underscores.

```json
{
  "household": "AuthorizedHouseholdRef",
  "account_scope": "AccountScope",
  "program": "ProgramRef",
  "gain_budget": "MoneyConstraint",
  "book": "AdvisorBookRef",
  "criteria": "ListCriteria",
  "topic": "ResearchTopic",
  "topics": "ResearchTopicList",
  "audience": "Audience",
  "security": "SecurityRef",
  "rule": "RuleRef",
  "objectives": "InvestmentObjectives",
  "scenario": "ScenarioSpec",
  "period": "Period",
  "narrative": "AdvisorNarrative",
  "condition": "WatchCondition",
  "transition_scenario": "TransitionScenarioRef",
  "proposal": "ProposalRef",
  "confirmation": "SingleUseConfirmation",
  "threshold": "MoneyConstraint",
  "products": "ProductRefList",
  "product": "ProductRef",
  "note": "StructuredNoteRef",
  "positions": "PositionList",
  "task": "TaskSpec",
  "document": "DocumentRef",
  "snapshot": "CalculationContext"
}
```

**Effect words**: a phrase in a "Never" line (matched as `\b<phrase>\w*`, case-insensitive) removes these tools from the allowlist:

```json
{
  "submit": [
    "workflow:submit_proposal"
  ],
  "trade": [
    "workflow:submit_proposal"
  ],
  "place": [
    "workflow:submit_proposal"
  ],
  "send": [
    "workflow:submit_proposal"
  ],
  "contact the client": [
    "crm:create_task",
    "crm:log_activity"
  ],
  "create task": [
    "crm:create_task",
    "workflow:set_reminder",
    "workflow:create_work_items"
  ],
  "subscribe": [
    "watch:subscribe"
  ],
  "alert": [
    "watch:subscribe"
  ],
  "save": [
    "workflow:save_list"
  ],
  "write": [
    "crm:create_task",
    "crm:log_activity",
    "workflow:set_reminder",
    "workflow:create_work_items",
    "workflow:save_list",
    "workflow:submit_proposal",
    "watch:subscribe",
    "watch:acknowledge"
  ]
}
```

**Gap patterns** (regex, case-insensitive, searched in purpose + when_to_use + procedure + information_needed + examples). On a match, a gap is recorded with `request` = matched text:

| regex | capability | reason |
|---|---|---|
| `\b(who holds\|clients holding\|holding [A-Z]{2,5}\b\|hold[s]? [A-Z]{2,5} (directly\|through))` | holding.screen | Screening on individual holdings isn't on the screenable field list (open question Q19). |
| `\b(attached (statement\|letter\|document)\|letter says\|from the document\|uploaded)` | document.extract | Extraction is modeled but not yet integrated with evidence and review (extraction vertical slice pending). |
| `\bmaturing before [a-z0-9 -]+\b\|\bmaturity dates?\b` | (none) | Exact maturity dates need holding-level maturity data; households only carry 'maturing within the horizon'. |

**Policy-number regex** (numbers that belong in a policy release, not in the text):

```
(\$\s?\d[\d,]*(\.\d+)?\s?[kKmM]?\b|\b\d+(\.\d+)?\s?%|\b\d{2,}\s?(days|points|bps)\b)
```

---

## 5. The typed spec (pydantic v2), exact

```python
"""The typed skill spec (what the Studio generates and engineers review)."""
from typing import Literal, Optional
from pydantic import BaseModel, Field

EffectPosture = Literal["read_only", "draft_only", "proposes_effect", "effect"]
Autonomy = Literal["L1", "L2", "L3"]
Behavior = Literal["NEEDS_REVIEW", "CLARIFY", "STOP_AND_EXPLAIN", "HAND_OFF", "STATE_LIMITATION"]

POSTURE_ORDER = ["read_only", "draft_only", "proposes_effect", "effect"]
AUTONOMY_FOR_POSTURE = {"read_only": "L1", "draft_only": "L1", "proposes_effect": "L2", "effect": "L3"}


class Match(BaseModel):
    action: str
    domain: str
    objective: str


class CapabilityRef(BaseModel):
    id: str
    status: Literal["ACTIVE", "DRAFT", "GAP"]
    added_because: Optional[str] = None   # e.g. "conversion.assess depends on it"


class Step(BaseModel):
    id: str
    capability: str
    depends_on: list[str] = []
    tools: list[str] = []
    consumes: list[str] = []
    produces: list[str] = []


class Input(BaseModel):
    name: str
    type_ref: str
    required: bool = True
    on_missing: str = "clarify"


class SkillException(BaseModel):
    condition: str
    behavior: Behavior
    source_line: str


class Clarification(BaseModel):
    term: str
    question: str
    options: list[str]
    answer: Optional[str] = None


class Gap(BaseModel):
    request: str
    reason: str
    capability: Optional[str] = None


class SkillTest(BaseModel):
    query: str
    expect_capability: Optional[str] = None     # None: any capability of this skill
    expect_not_this_skill: bool = False          # routing exclusion test
    must_not: list[str] = []                     # tool or phrase that must not appear in the plan
    source: str = "author"


class SkillSpec(BaseModel):
    schema_version: str = "1.0"
    skill_id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=64)
    version: int
    name: str
    owner: str
    description: str = Field(max_length=1024)
    kind: Literal["single", "composite"]
    matches: list[Match]
    intents: list[str]
    capabilities: list[CapabilityRef]
    steps: list[Step]
    tools_allowed: list[str]
    inputs: list[Input]
    outputs: list[str]
    exceptions: list[SkillException]
    prohibitions: list[str]
    effect_posture: EffectPosture
    autonomy_ceiling: Autonomy
    policies: list[str]
    clarifications: list[Clarification]
    tests: list[SkillTest]
    gaps: list[Gap]
    registry_version: str
    source_hash: str


def json_schema() -> dict:
    return SkillSpec.model_json_schema()
```

---

## 6. Stand-in matcher (exact)

Used for suggestions, routing tests and the "Try the matcher" box. It is **not** the production matcher.

```python
"""A small, deterministic request -> capability matcher used for routing tests in the Studio.

It scores every registered capability on the request's verb (action synonyms), subject (domain keywords),
the capability's own phrases, and word overlap with the labeled examples (intent examples and the seed
catalog questions for that capability family). It stands in for the platform's parser + matcher so a
business author can see where their example questions would land. It is not the production matcher.
"""
import re

STOP = set("a an the of to for in on at is are be my our me i we you it this that with and or what how do does "
           "would could which who has have their they them about from by as into than more".split())

MIN_SCORE = 2.0   # below this the request is "unknown_intent" (clarify safely)


def words(text):
    return [w for w in re.findall(r"[a-z0-9$%]+", text.lower()) if w not in STOP]


class Matcher:
    def __init__(self, reg):
        self.reg = reg
        self.caps = {k: v for k, v in reg["capabilities"].items()}
        self.actions = {a["id"]: a["synonyms"] for a in reg["actions"]}
        self.domains = {d["id"]: d["keywords"] for d in reg["domains"]}
        ex = {}
        for i in reg["intents"]:
            if i["capability"]:
                ex.setdefault(i["capability"], []).extend(i["examples"])
        for s in reg["seed_questions"]:
            if s["capability"] in self.caps and s["confidence"] != "Low":
                ex.setdefault(s["capability"], []).append(s["query"])
        self.examples = {k: [set(words(e)) for e in v] for k, v in ex.items()}

    def with_skill(self, capability_ids, phrases):
        """A copy that also knows a draft skill's own 'When to use' phrasing (what releasing it would add to the
        routing catalog). Each test question is still scored without itself."""
        m = Matcher.__new__(Matcher)
        m.reg, m.caps, m.actions, m.domains = self.reg, self.caps, self.actions, self.domains
        m.examples = {k: list(v) for k, v in self.examples.items()}
        for c in capability_ids:
            m.examples.setdefault(c, []).extend(set(words(p)) for p in phrases if words(p))
        return m

    def score(self, text, cap_id, exclude=None):
        t = " " + text.lower() + " "
        c = self.caps[cap_id]
        s = 0.0
        lead = text.lower().strip()
        # '^' marks a cue that only counts at the start of the request ("Can ..." vs "Should ...")
        s += sum(8.0 if k.startswith("^") and lead.startswith(k[1:]) else 0.0 for k in c["keywords"])
        s += sum(3.0 for k in c["keywords"] if not k.startswith("^") and k in t)
        s += 2.0 if any(syn in t for syn in self.actions.get(c["action"], [])) else 0.0
        s += min(3.0, sum(1.5 for k in self.domains.get(c["domain"], []) if k in t))
        w = set(words(text))
        exs = [e for e in self.examples.get(cap_id, []) if e != exclude]
        if w and exs:
            sims = sorted((len(w & e) / len(w | e) for e in exs), reverse=True)[:2]
            s += 8.0 * sum(sims) / len(sims)
        return s

    def rank(self, text, restrict=None, exclude=None):
        ids = restrict or [k for k, v in self.caps.items() if v["status"] != "GAP"] + \
            [k for k, v in self.caps.items() if v["status"] == "GAP"]
        out = sorted(((self.score(text, k, exclude), k) for k in ids), reverse=True)
        return [(k, round(sc, 2)) for sc, k in out]

    def classify(self, text, exclude=None):
        top = self.rank(text, exclude=exclude)
        if not top or top[0][1] < MIN_SCORE:
            return "unknown_intent", top[:3]
        if self.caps[top[0][0]]["status"] == "GAP":
            return "capability_gap:" + top[0][0], top[:3]
        return top[0][0], top[:3]


def seed_accuracy(reg):
    """How often the matcher lands seed questions on their catalog capability (high/medium confidence rows).
    Leave-one-out: each question is scored without itself among the examples."""
    m = Matcher(reg)
    rows = [s for s in reg["seed_questions"] if s["confidence"] != "Low" and s["capability"] in m.caps]
    hit = sum(1 for s in rows if m.classify(s["query"], exclude=set(words(s["query"])))[0] == s["capability"])
    return hit, len(rows)
```

Notes:
- Examples per capability = the examples of every intent pointing to it + every seed question (Appendix A) with that capability whose confidence is not `Low`.
- `exclude` is the word set of the question being scored, so a question never matches itself (leave-one-out).
- **Expected:** `seed_accuracy` = **42 / 105** with this registry.

---

## 7. Generator: English + picks → spec

Helpers:
- `lines(text)`: split on newlines, strip leading bullets/numbers (`^\s*([-*•]|\d+[.)])\s*`), drop empty lines.
- `slug(name)`: lower case, non `[a-z0-9]` runs → `-`, trimmed, max 64.
- `snake(text)`: lower case, non `[a-z0-9]` runs → `_`, keep the first 5 words.
- `source_hash = sha256(json.dumps({picks, sections, answers}, sort_keys=True))[:16]`.
- `spec_hash = sha256(json.dumps(spec without "version", sort_keys=True))[:16]`.

`generate(reg, matcher, picks, sections, answers, owner, version=1)`, in order:

1. **Capabilities:** keep picked ids that exist. Depth-first visit each pick: visit its `depends_on` first (reason `"<parent> depends on it"`), then append it. Result = `capabilities` (`{id, status, added_because}`) in dependency order; picked ones have `added_because = null`.
2. **Banned tools** = union of EFFECT_WORDS tools for every phrase found in the "Never" lines.
3. **Steps:** one per capability in order: `id` = capability id with `.` → `_`; `depends_on` = its dependencies (also `_`) that are in the skill; `tools` = its tools minus banned; `consumes` = its inputs; `produces` = its outputs. `tools_allowed` = ordered union of step tools.
4. **Effect posture:** start `read_only`; for each allowed tool: read/compute → `read_only`, draft → `draft_only`, write → `effect` if the tool's autonomy is L3 else `proposes_effect`; keep the highest by `read_only < draft_only < proposes_effect < effect`. `autonomy_ceiling` = L1/L1/L2/L3 for those postures.
5. **Exceptions:** one per "Exceptions" line, `behavior` by the first rule that matches (lower case, word boundaries):
   - `ask|clarify|unclear|ambiguous|not sure which` → CLARIFY
   - `missing|unknown|not available|unavailable|incomplete|no cost basis|can't be checked|cannot be checked|stale` → NEEDS_REVIEW
   - `escalate|specialist|compliance|supervisor|hand off|hand-off|route to` → HAND_OFF
   - `stop|do not proceed|don't proceed|block|refuse` → STOP_AND_EXPLAIN
   - otherwise STATE_LIMITATION
6. **Inputs:** first always `{name: "snapshot", type_ref: "registry://types/CalculationContext/v1", required: true, on_missing: "pin_active_snapshot"}`. Then the ordered union of every capability's inputs: `type_ref` from TYPE_REFS; `on_missing` = `return_incomplete_with_reason` if a NEEDS_REVIEW exception mentions the input name (underscores as spaces), else `clarify`; `required` = false only for `audience`, `period`, `objectives` unless that word appears in "Information needed".
7. **Outputs:** `snake()` of each "What to give the advisor" line (or, if empty, the capabilities' outputs), then append `evidence_refs`, de-duplicated.
8. **Matches:** `(action, domain, objective)` of each **picked** capability, de-duplicated.
9. **Tests:** (a) author examples: each line `question | expected | must not`; expected starting with `not ` means a routing-exclusion test (`expect_not_this_skill = true`, expected = rest or null); must-not is a comma list; `source = "author"`. (b) for each picked intent with a capability: its first example, expecting that capability, `source = "intent <label>"`. (c) one exclusion test: the first intent (sorted by label) whose domain is one of the skill's match domains, whose capability is not in the skill, and which wasn't picked: its first example, `expect_not_this_skill = true`, `source = "exclusion <label>"`.
10. **Clarifications:** for each ambiguity found in purpose + when_to_use + procedure + information_needed: `{term: key, question, options, answer: answers.get(key)}`.
11. **Gaps:** GAP_PATTERNS matches + one gap per capability whose status is GAP (`request` = capability name, reason "Capability is a registered gap").
12. **Description:** the purpose lines joined by spaces; if there are When-to-use lines, append ` Use when the advisor asks: ` + the first 4 lines (each with trailing `.?! ` removed) joined by `; ` + `.`. Truncate to 1024.
13. Build the dict: `schema_version "1.0"`, `skill_id = slug(name)` (or `untitled`), `version`, `name` (or "untitled skill"), `owner`, `description`, `kind = composite` if more than one capability else `single`, `matches`, `intents` (picked), `capabilities`, `steps`, `tools_allowed`, `inputs`, `outputs`, `exceptions`, `prohibitions` (the Never lines), `effect_posture`, `autonomy_ceiling`, `policies` (all policy ids), `clarifications`, `tests`, `gaps`, `registry_version`, `source_hash`. Validate with `SkillSpec.model_validate`.

**Suggestions** (shown with an Add button, never applied silently): rank purpose + when_to_use + procedure text over capabilities whose domain is in the picked domains (all if none picked), drop already-picked ones, keep score ≥ 3.0, top 5.

**Plain-English preview** (what the author reads instead of JSON), markdown:
- `**<name>** <verb> (autonomy <L>).` with verb: read_only "reads data and never changes anything", draft_only "drafts content for the advisor to review; sends nothing", proposes_effect "can propose a change that the advisor confirms", effect "can request an action that needs approval".
- `**It answers:** action · domain · objective, ...`
- `**Steps, in order:**` numbered: `**<capability name>** (`id`, STATUS) — after <deps>. Tools: <tools>.`
- `**If something is missing or unclear:**` bullets `<condition> → **BEHAVIOR**`
- `**Never:**` bullets
- `**Gives the advisor:** <outputs>.`
Put a blank line before every list so markdown renders lists properly.

---

## 8. Checks (exact) and routing tests

`check(reg, matcher, spec, sections)` returns `(checks, test_results)`. Submission is blocked by any BLOCK.

| Code | Severity | Condition | Message |
|---|---|---|---|
| C01 | BLOCK | no capabilities | Pick at least one capability (or accept a suggestion). |
| C02 | BLOCK | a capability's status is GAP | `<id>` is a registered gap: `<name>`. It needs engineering work before this skill can be released. |
| C03 | WARN | a capability's status is DRAFT | `<id>` is DRAFT (proposed, not certified). The skill can be approved but not activated until it is certified. |
| C04 | BLOCK | any gap (pattern match, or a GAP capability) | Needs something the platform doesn't have: “`<request>`”. `<reason>` A backlog request is recorded; no tool is invented. |
| C05 | BLOCK | an allowed tool isn't in the tool registry | Tool `<t>` is not in the tool registry. |
| C06 | BLOCK | a step lost a **write** tool to a Never line | `<cap>` needs `<tools>`, but a 'Never' line forbids it. Remove the capability or the line. |
| C07 | BLOCK | a protected attribute appears in any section except Never | Uses a personal attribute (“`<p>`”). Personal attributes can't be used until Compliance decides (Q17). |
| C08 | WARN | a procedure / exceptions / when_to_use line matches the policy-number regex | “`<line>`” contains a number. Thresholds and fees belong in the policy release; refer to the policy by name. |
| C09 | WARN | no NEEDS_REVIEW exception | No exception says what to do when data is missing. Add one ('If … is missing, say so and don't estimate'). |
| C10 | BLOCK | any clarification without an answer | Answer the open questions about: `<terms>`. |
| C11 | BLOCK | fewer than 2 author examples | Add at least two example questions. |
| C12 | BLOCK | description shorter than 40 characters | Purpose is too short to route on. Say what the skill does and when to use it. |
| C13 | WARN | no When-to-use lines | No 'When to use' lines; routing will rely on the purpose only. |
| C14 | INFO | posture is proposes_effect or effect | Effect posture … (autonomy …): Engineering approval is required, and every effect goes through the policy decision point, the tool gateway and the verifier. |
| C15 | WARN | no Never lines | No 'Never' lines. Most skills should state at least what they must not do (submit, trade, contact the client). |
| C16 | WARN | a picked intent's capability isn't in the skill | Intent `<label>` routes to `<cap>`, which this skill doesn't include. |
| C17 | BLOCK | any routing test fails | `<n>` of `<m>` example questions don't route as expected (see Tests). |

**Routing tests** (`run_tests`):
- `primary` = capabilities with `added_because` null.
- Use `matcher.with_skill(primary, when_to_use_lines)`: the draft skill's own When-to-use lines count as extra examples for its primary capabilities (what releasing it would add).
- Classify each test query with `exclude = set(words(query))`.
- Exclusion test passes when the routed capability is **not** in `primary` and, if an expected capability is given, equals it. Normal test with expected capability passes on exact equality; with none, passes if routed to any capability of the skill. Any `must_not` entry that is in `tools_allowed` fails the test.
- Result row: `query, source, expected (display text), routed_to, top3, must_not_violations, passed`.

---

## 9. Storage, versioning, governance, export

### 9.1 SQLite schema (exact)

```sql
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
```

List-valued columns are JSON text. The registry is seeded once (when `meta.registry_version` is missing). `registry(con)` returns a dict: `version, actions, packs, domains, tools (dict by id), capabilities (dict by id), intents (sorted by label), seed_questions (sorted by id), ambiguities, protected, policies` (the last three straight from `registry_seed.py`).

### 9.2 Versioning rules

- Version statuses: DRAFT, SUBMITTED, APPROVED, REJECTED, SUPERSEDED.
- **Save:** if the latest version is DRAFT with the same source hash and spec hash, update its answers and checks and keep the version number. Otherwise create version n+1 as DRAFT; if the previous version was DRAFT or SUBMITTED, mark it SUPERSEDED. Approvals belong to a version and **never carry over**. Audit `save_draft`.
- **Submit:** only a DRAFT. Regenerate the spec from the saved inputs; if its spec hash differs, refuse ("The registry changed since this draft was saved. Save again to regenerate the spec."). Refuse if any BLOCK check. Otherwise set SUBMITTED; audit `submit`. Message: "Submitted version n for review by: <roles>".
- **Decide:** only a SUBMITTED version. The author can't approve their own skill ("The author can't approve their own skill."); the role must be required ("<Role> approval isn't required for this skill."); denied attempts are audited as `approval_denied`. A rejection needs a comment ("Say why when rejecting."). Record `approve:<role>` / `reject:<role>` in approvals and audit. Any reject → REJECTED. All required approved → APPROVED (audit `approved`). Otherwise "Recorded. Still waiting for: <roles>".
- **Required roles:** business_owner + compliance; add engineering if the posture is proposes_effect or effect, **or** any capability is not ACTIVE.

### 9.3 Semantic diff (plain words)

No previous version → "First version.". Otherwise for capabilities (by id), tools, intents, outputs ("output section"), prohibitions ("'Never' rule") and exceptions ("condition → BEHAVIOR"): "Adds <label>: x" / "Removes <label>: x" (sorted). For effect posture, autonomy ceiling, kind, description, owner: "<Label> changes from “a” to “b”". Tests: "Tests: n added, m removed" (by query). Nothing → "No change in meaning (wording only).".

### 9.4 SKILL.md and release bundle

`SKILL.md` frontmatter (Agent Skills format; values JSON-quoted):

```
---
name: <skill_id>
description: "<description>"
metadata:
  owner: "..."
  version: "n"
  effect-posture: "..."
  autonomy-ceiling: "..."
  domains: "<sorted, space-separated>"
  actions: "<sorted, space-separated>"
  capabilities: "<ids, space-separated>"
  intents: "<labels, space-separated>"
  registry-version: "..."
  source-hash: "..."
allowed-tools: <tools_allowed, space-separated>
---
# <name>
## Purpose / ## When to use / ## Information needed / ## How to do it / ## Exceptions /
## What to give the advisor / ## Never / ## Examples      (each only if non-empty, with the author's text)

The typed contract is in `spec.json`; values come from the policy release, never from this text.
```

Bundle = zip with folder `<skill_id>/` containing `SKILL.md`, `spec.json` (indent 2), `tests.json` (the spec's tests) and `release.json` = `{skill_id, version, status, source_hash, spec_hash, registry_version, generator: "skill-studio-lite 1.0 (deterministic)", approvals: [{role, actor, decision, at}]}`. Only offered for APPROVED versions.

### 9.5 Service API (`studio/service.py`, shared by UI and tests)

| Method | Returns |
|---|---|
| `Studio(path=None)` | opens/seeds the DB (default `data/studio.db`), loads the registry, builds the matcher |
| `build(picks, sections, answers, owner, version=1)` | `(spec, checks, test_results)` |
| `suggestions(picks, sections)` | `[(capability_id, score)]` |
| `save(actor, picks, sections, answers, owner, note="")` | `(skill_id, version, spec, checks, tests)` |
| `submit(actor, skill_id)` | `(ok, message)` |
| `decide(actor, role, skill_id, version, "approve"/"reject", comment="")` | `(ok, message)` |
| `export(skill_id, version)` | zip bytes |

`picks = {name, domains, actions, intents, capabilities}`; `sections` = dict of the 8 keys; `answers` = `{term_key: chosen option}`.

---

## 10. Screens (Streamlit)

Page config: title "Skill Studio Lite", wide layout. Cache one `Studio()` with `st.cache_resource` and call `samples.load()` on it.

**Sidebar:** title "🧩 Skill Studio Lite"; caption "Version 1 · no sign-on: pick who you are acting as"; selectbox "Acting as" (`key="actor"`, display names); radio "Go to" (`key="page"`) with: Create or edit a skill, My skills, Review queue, Registry, Audit log; caption with registry version and counts.

**Flash messages:** after save, submit, approve or reject, store `(ok, message)` in `session_state["flash"]` and `st.rerun()`; at the top of the main area pop it and show success/error. This keeps headers and statuses fresh.

**Streamlit rule:** never change a widget's session-state key after that widget has been drawn in the same run. Load, Clear, Add-suggestion and Edit buttons must use `on_click` callbacks.

### 10.1 Create or edit a skill
- Row: "Start from" selectbox (`key="start_from"`, "— new skill —" + existing ids), **Load** (callback fills the form from the latest version: `f_name, f_owner, f_domains, f_actions, f_intents, f_caps, s_<section>, a_<term>`, and `editing`), **Clear form** (callback removes `f_*`, `s_*`, `a_*`, `editing`). When editing, caption: saving creates a new draft version; approvals don't carry over.
- **1 · What kind of skill is it?** Two columns. Left: Skill name (`f_name`), Domain multiselect (`f_domains`, "id — meaning"), Action multiselect (`f_actions`). Right: Owner (`f_owner`, pack owners), Intents multiselect (`f_intents`) filtered by picked domains and actions (shown as `label — “first example”`), Capabilities multiselect (`f_caps`) filtered the same way plus the capabilities of picked intents, shown as `id — name · 🟢 ACTIVE / 🟡 DRAFT / 🔴 GAP`. Keep current selections in the option lists.
- **2 · Describe it in plain English:** a text area per section (`s_<key>`) with the help text as tooltip and placeholder; taller for procedure and examples.
- Suggestions expander "💡 n capability suggestions from your text" with an Add button per suggestion.
- No name → info "Give the skill a name to generate its spec." and stop.
- **3 · Questions about your wording** (only if any): a horizontal radio per clarification, `key="a_<term>"`, no default; rebuild after answers.
- **4 · What the Studio generated:** tabs: "Plain English" (preview + gaps as an error box + "Added automatically: id (reason); …" info), "Checks (n blocking)" (sorted BLOCK, WARN, INFO; error/warning/info boxes "**Cxx** · 🔴 Blocks submission / 🟡 Warning / 🔵 Note — message"), "Tests (p/n pass)" (caption explaining the stand-in matcher; table result ✅/❌, question, expected, routed_to, runner_up, source), "Plan" (Graphviz DOT, left to right: capability boxes green `#dcebe3` ACTIVE / yellow `#fdf2d0` DRAFT / red `#f6d5d1` GAP labelled id, name, status; solid edges dependency → step; note-shaped tool nodes, blue `#e8f0fa` for read/compute/draft, red for write, dashed edges step → tool), "Typed spec (for engineers)" (`st.json`), "SKILL.md" (code block).
- Buttons: "💾 Save draft"; "📨 Submit for review" (primary; disabled while any BLOCK; it saves first, then submits); caption listing the blocking codes.

### 10.2 My skills
Table of skills (latest version each). "Open" selectbox, "Version" selectbox (newest first, "vN · STATUS"). Status line with creator, time, source hash, spec hash. "What changed from the previous version" (semantic diff). "Approvals needed:" each role with ✅ / ❌ / ⏳. The same tabs for the stored spec. Buttons: "✏️ Edit (new draft version)" (callback loads the form and switches page), "📨 Submit for review" for DRAFT, download "⬇️ Release bundle (SKILL.md, spec, tests, release.json)" for APPROVED (file `<id>-v<n>.zip`), otherwise a caption. History expander with the audit rows of that skill.

### 10.3 Review queue
Caption naming the current user and "Authors can't approve their own skills." For each SUBMITTED skill an expanded expander "`<id>` v`<n>` · by `<author>` · waiting for <roles>": diff vs the last APPROVED version (or "New skill."), the tabs, a comment box, "✅ Approve as <Role>" and "↩️ Reject as <Role>" using the acting user's role. Empty → "Nothing is waiting for review."

### 10.4 Registry
Caption: harmonized from the architecture deck, the intent-to-skill proposal, the corpus seed catalog and the prior simulation; the source of every row is shown; Engineering owns the registry. Tabs: Actions, Domains (with pack name and owner), Intents (sentinels shown as "(sentinel)"), Capabilities, MCP tools, Seed questions (metric "Stand-in matcher on seed questions (high/medium confidence, leave-one-out)" = `hit/n` with a help note that labels are unverified), Try the matcher (text input defaulting to "Can Whitaker move to Advisory?", "Routes to:" and the top-3 table).

### 10.5 Audit log
The last 200 audit rows, newest first.

---

## 11. Sample skills (loaded by `dana` when the DB has no skills)

```json
{
  "brokerage-transition-assessment": {
    "picks": {
      "name": "Brokerage transition assessment",
      "domains": [
        "brokerage_transition",
        "programs",
        "fees"
      ],
      "actions": [
        "evaluate",
        "compare"
      ],
      "intents": [
        "conversion_suitability_assess"
      ],
      "capabilities": [
        "conversion.assess"
      ]
    },
    "sections": {
      "purpose": "Help an advisor assess whether a household's brokerage accounts should be considered for a move to an Advisory program. This is an assessment, not an instruction to convert or trade.",
      "when_to_use": "Should this client move to Advisory?\nIs it worth exploring Advisory for these brokerage accounts?\nWhat are the reasons for and against conversion?",
      "information_needed": "The client and the brokerage accounts being considered (account scope).\nThe client's investment objectives, restrictions, holdings, costs and committed withdrawals.",
      "procedure": "1. Review the brokerage accounts in scope: concentration, uncommitted excess cash, allocation drift.\n2. Do not use an issue that exists only in an advisory account as the reason to convert.\n3. Check program eligibility; distinguish qualified, conditional, ineligible and needs review.\n4. Compare current and proposed recurring costs on the same assets; show one-time costs separately.\n5. Explain the client benefit, trade-offs and alternatives; fees alone do not settle the question.",
      "exceptions": "If cost basis is missing, say which lots and do not estimate the tax.\nIf eligibility is unknown, show it as needs review and name the missing information.\nIf the target program is not known, ask the advisor which program before comparing fees.",
      "output": "Assessment status\nRationale\nProgram qualification and conditions\nCost comparison\nTransition constraints\nAlternatives\nNext steps",
      "never": "Never submit a proposal or place a trade.\nNever contact the client.\nNever say the client is eligible when eligibility is unknown.",
      "examples": "Should Whitaker move to Advisory? | conversion.assess\nIs it worth exploring Advisory for the Varga brokerage accounts? | conversion.assess\nCan Whitaker move to Advisory? | not eligibility.evaluate"
    },
    "answers": {
      "move": "assess whether to move",
      "concentrat": "share of the brokerage accounts in scope",
      "cash": "idle cash after committed withdrawals (uncommitted excess cash)"
    },
    "owner": "Program management"
  },
  "client-lists": {
    "picks": {
      "name": "Client lists",
      "domains": [
        "opportunities",
        "liquidity"
      ],
      "actions": [
        "discover"
      ],
      "intents": [
        "client_list_build",
        "idle_cash_screen"
      ],
      "capabilities": [
        "monitoring.book_screen"
      ]
    },
    "sections": {
      "purpose": "Build a list of the advisor's own clients from criteria typed in plain words, using only the published screenable fields, and show the reading before anything runs.",
      "when_to_use": "Which of my clients are off the CIO view with no meeting booked?\nWho has idle cash above a threshold?\nOpen my saved list",
      "information_needed": "The advisor's book and the criteria.",
      "procedure": "1. Translate the request into criteria using only fields on the published field list.\n2. Show the reading in plain words and ask the advisor to confirm before running.\n3. If a word has two meanings, show both readings and ask which.\n4. Report matches with their values, clients that couldn't be checked, and clients left out by a later condition.",
      "exceptions": "If a field is missing for a client, list the client as couldn't check and name the field.\nIf the request uses a field that isn't screenable, stop and say which open question blocks it.",
      "output": "Reading\nMatches\nCouldn't check\nLeft out\nOffer to save or create work items",
      "never": "Never rank the list or present it as a recommendation.\nNever save the list unless the advisor asks.\nNever use personal attributes.",
      "examples": "Which of my clients are more than 10 points off the CIO view and have no meeting booked? | monitoring.book_screen\nClients with idle cash above the firm's minimum | monitoring.book_screen\nWhy is Whitaker flagged for concentration? | not opportunity.explain"
    },
    "answers": {
      "cash": "idle cash after committed withdrawals (uncommitted excess cash)"
    },
    "owner": "Advisor practice"
  }
}
```

---

## 12. Acceptance tests (expected results)

Write these as pytest (`tests/test_core.py` uses a temp DB per test; `tests/test_app.py` deletes `data/studio.db` and uses `streamlit.testing.v1.AppTest`). All must pass.

| # | Test | Expected |
|---|---|---|
| 1 | Registry counts | 11 actions, 12 domains, 8 packs, 153 seed questions, sentinels present; every capability's tools and dependencies exist |
| 2 | Brokerage sample checks | no BLOCK; only WARN C03 ×3 (portfolio.review, fee.compare, conversion.assess are DRAFT); 5/5 tests pass |
| 3 | Client-lists sample checks | no checks at all; 6/6 tests pass |
| 4 | Brokerage dependencies | added with reasons: portfolio.review, eligibility.evaluate, fee.compare (conversion.assess depends on it), fee.estimate (fee.compare depends on it); first input is `snapshot` |
| 5 | Client lists with no answers | C10 blocks and clarifications are listed |
| 6 | Add "Prioritise clients by age and marital status." to the procedure | C07 blocks |
| 7 | Add "Who holds NORV directly or through funds?" to When to use | C04 blocks; every capability in the spec exists in the registry |
| 8 | Add `proposal.submit` and the Never line "Never submit a proposal." | C06 blocks |
| 9 | Add `proposal.submit` (no Never line) | posture `effect`, ceiling L3, engineering required; the unchanged client-lists skill doesn't need engineering |
| 10 | Full flow on brokerage | submit OK; dana approving → refused, message mentions "author"; reject without comment → refused; lee/business_owner, morgan/compliance, sam/engineering approve → APPROVED; export starts with `PK` |
| 11 | New version resets approvals | after two approvals on client-lists v1, adding "Never create a CRM task." and saving → v2 DRAFT with no approvals; diff contains "Never create a CRM task" |
| 12 | Unchanged save | keeps version 1 |
| 13 | Routing | "Can Whitaker move to Advisory?" → eligibility.evaluate; "Should Whitaker move to Advisory?" → conversion.assess; "Who holds NORV directly or through funds?" → `capability_gap:holding.screen`; "asdf qwerty" → `unknown_intent` |
| 14 | Seed accuracy | `n == 105` and `hit >= 40` (this registry gives 42) |
| 15 | UI smoke (AppTest) | load the brokerage sample via the Start-from select + Load; the name field fills; a tab label contains "blocking"; every page renders without an exception; Clear form then shows "Give the skill a name" |

**Expected generated values for the samples** (use them to confirm the generator):


**brokerage-transition-assessment**

| field | value |
|---|---|
| capabilities (order) | ["portfolio.review", "eligibility.evaluate", "fee.estimate", "fee.compare", "conversion.assess"] |
| tools_allowed | ["client-data:get_household", "analytics:compute_metrics", "client-data:get_opportunity_facts", "advice-engine:check_eligibility", "rules:evaluate_predicate", "program-docs:search_documents", "advice-engine:fee_estimate", "advice-engine:compare_options"] |
| effect_posture / ceiling / kind | read_only / L1 / composite |
| inputs | ["snapshot", "household", "account_scope", "program", "objectives"] |
| outputs | ["assessment_status", "rationale", "program_qualification_and_conditions", "cost_comparison", "transition_constraints", "alternatives", "next_steps", "evidence_refs"] |
| clarification terms | ["cash", "move", "concentrat"] |
| tests (query → routed to) | ["Should Whitaker move to Advisory? → conversion.assess (author)", "Is it worth exploring Advisory for the Varga brokerage accounts? → conversion.assess (author)", "Can Whitaker move to Advisory? → eligibility.evaluate (author)", "Should Whitaker move to Advisory? → conversion.assess (intent conversion_suitability_assess)", "Who in my book should move to Advisory? → conversion.discover (exclusion conversion_discover)"] |
| checks | ["WARN C03", "WARN C03", "WARN C03"] |
| source_hash | 933dc54b8f52fadf |

**client-lists**

| field | value |
|---|---|
| capabilities (order) | ["monitoring.book_screen"] |
| tools_allowed | ["client-data:check_list_criteria", "client-data:screen_book", "workflow:get_list"] |
| effect_posture / ceiling / kind | read_only / L1 / single |
| inputs | ["snapshot", "book", "criteria"] |
| outputs | ["reading", "matches", "couldn_t_check", "left_out", "offer_to_save_or_create", "evidence_refs"] |
| clarification terms | ["cash"] |
| tests (query → routed to) | ["Which of my clients are more than 10 points off the CIO view and have no meeting booked? → monitoring.book_screen (author)", "Clients with idle cash above the firm's minimum → monitoring.book_screen (author)", "Why is Whitaker flagged for concentration? → opportunity.explain (author)", "Which of my clients are more than 10 points off the CIO view and have no meeting booked? → monitoring.book_screen (intent client_list_build)", "Who has more than $200K in idle cash? → monitoring.book_screen (intent idle_cash_screen)", "What should I work on today? → book.triage (exclusion book_triage)"] |
| checks | none |
| source_hash | 3f7c2bee337771d2 |

(The source hash should match if the sample text and the JSON serialisation are identical; if it differs, check the sample strings character by character.)

---

## 13. Build order for the model

1. `registry_seed.py` from section 4 and `data/seed_questions.json` from Appendix A. Check the counts (test 1).
2. `spec.py` and `matcher.py` (sections 5–6). Check routing (test 13) and seed accuracy (test 14, expect 42/105).
3. `generator.py` (section 7) and `checks.py` (section 8). Check the samples' expected values (section 12).
4. `db.py`, `governance.py`, `service.py`, `samples.py` (sections 9 and 11). Run tests 2–12.
5. `app.py` (section 10). Run test 15, then `streamlit run app.py` and click through: load a sample, submit as Dana, approve as Lee, Morgan and Sam, download the bundle.
6. README with run instructions, the checks table, and the honest limits (section 14).

---

## 14. Known limits of v1 (keep these honest in the README)

- The matcher is a stand-in (42/105 on unverified seed labels). In production, routing tests should run against the platform's own capability matcher.
- The generator is rule-based, so unusual wording gives a thinner spec; the preview makes that visible.
- Four fixed users, no sign-on; tools are registry entries, not live MCP servers.
- One SQLite file: fine for a pilot, not for concurrent teams.

---

## Appendix A. Seed questions (153), for `data/seed_questions.json`

Each row is a JSON object with keys `id, pack, query, archetype, effect, composite, reliance, doc_ingest, new_function, capability, confidence` (the four flags are booleans; ✓ = true). Rows with confidence `Low` are kept but not used as matcher examples or in seed accuracy.

| id | pack | query | archetype | effect | composite | reliance | doc_ingest | new_function | capability | confidence |
|---|---|---|---|---|---|---|---|---|---|---|
| C000 | CIO Research | What is CIO’s current view on rates? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C001 | CIO Research | Summarize the key takeaways from this week’s CIO Capital Market Outlook. | retrieve | read_only |  |  |  |  | research.current_view | High |
| C002 | CIO Research | What changed in CIO guidance since last month? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C003 | CIO Research | How should I explain inflation and the Fed to a conservative client? | explain | read_only |  |  |  |  | research.explain_view | Med |
| C004 | CIO Research | What is CIO’s view on equities vs fixed income right now? | compare | read_only |  |  |  |  | research.compare_sources | High |
| C005 | CIO Research | What CIO themes are most relevant today? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C006 | CIO Research | How should I frame the case for diversification right now? | explain | read_only |  |  |  |  | research.explain_view | Med |
| C007 | CIO Research | What is CIO’s view on international equities and currency risk? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C008 | CIO Research | What CIO guidance applies to clients nearing retirement? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C009 | CIO Research | What is CIO’s view on private markets in the current environment? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C010 | CIO Research | What is the latest CIO guidance on cash and liquidity? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C011 | CIO Research | What should I say when a client asks if we should go to cash? | explain | read_only |  |  |  |  | research.explain_view | Med |
| C012 | CIO Research | How does CIO view duration positioning today? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C013 | CIO Research | What are the top CIO risks to watch this quarter? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C014 | CIO Research | What CIO guidance is relevant for concentrated positions? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C015 | CIO Research | Market is off 5% today. Tell me what happened and what I should say to clients. | retrieve | read_only | ✓ |  |  |  | research.current_view | High |
| C016 | CIO Research | Is today’s tech selloff going to impact my client book? | retrieve | read_only | ✓ |  |  |  | research.current_view | High |
| C017 | CIO Research | What macro or market moves impact my clients today? | retrieve | read_only | ✓ |  |  |  | research.current_view | High |
| C018 | CIO Research | What should I be talking to clients about this morning? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C019 | CIO Research | Do you know where to find a list of stocks that our analyst look at and set price objectives? Also is there a report that publishes the rational of the firm's research group, i.e. they sold Netflix in their portfolios today and I just want to know why. | troubleshoot_route | read_only |  |  |  |  | ops.locate_resource | Low |
| C020 | CIO Research | Is there any research/analysis that compares laddered muni’s vs active management? What to understand the tradeoffs of each approach and any performance related impact/comparison. | compare | read_only |  |  |  |  | research.compare_sources | Low |
| C021 | CIO Research | I am not sure if you are the right gentlemen to ask but I thought I would start with you. Do you know what portfolio they are talking about in this article? It’s a BoA portfolio. https://www.thewealthadvisor.com/article/sleep-baby-portfolio-delivering-one-its-strongest-years-record?mkt_tok=... | troubleshoot_route | read_only |  |  |  |  | ops.locate_resource | Low |
| C022 | CIO Research | Any suggestions on an investment in assets that are not correlated? | retrieve | read_only |  |  |  |  | research.current_view | High |
| C023 | Client Messaging | Draft an email explaining recent market volatility to this client. | compose | draft_only |  |  |  |  | communication.compose | High |
| C024 | Client Messaging | Create talking points for my call this afternoon. | compose | draft_only |  |  |  |  | communication.compose | High |
| C025 | Client Messaging | Simplify this explanation for a less sophisticated client. | compose | draft_only |  |  |  |  | communication.compose | High |
| C026 | Client Messaging | Rewrite this explanation to be more technical. | compose | draft_only |  |  |  |  | communication.compose | High |
| C027 | Client Messaging | Create a one-paragraph market update I can paste into an email. | compose | draft_only |  |  |  |  | communication.compose | High |
| C028 | Client Messaging | Draft a follow-up email after a volatile week. | compose | draft_only |  |  |  |  | communication.compose | High |
| C029 | Client Messaging | Draft a short script for inbound client calls about market move. | compose | draft_only |  |  |  |  | communication.compose | High |
| C030 | Client Messaging | Turn this into three bullets I can say on a voicemail. | compose | draft_only |  |  |  |  | communication.compose | High |
| C031 | Client Messaging | Create a client-friendly explanation of why we are staying invested. | compose | draft_only |  |  |  |  | communication.compose | High |
| C032 | Client Messaging | Draft a quarterly CIO-aligned recap for clients. | compose | draft_only |  |  |  |  | communication.compose | High |
| C033 | Client Messaging | Create a message tailored for a tax-sensitive client. | retrieve | read_only |  |  |  |  | research.current_view | High |
| C034 | Client Messaging | Create a version appropriate for a very risk-averse client. | retrieve | read_only |  |  |  |  | research.current_view | High |
| C035 | Client Messaging | Draft a follow-up email with pros, cons, and next steps. | compose | draft_only |  |  |  |  | communication.compose | High |
| C036 | Client Messaging | Convert CIO guidance into a short client-facing paragraph. | compose | draft_only |  |  |  |  | communication.compose | High |
| C037 | Client Messaging | Write a client note about rates and cash yields. | compose | draft_only |  |  |  |  | communication.compose | High |
| C038 | Client Messaging | I have $20 million in maturing notes across my practice. I am looking to reinvest into the following notes: MLAEF – Financial basket ARN, MLAEP – Silver ARN (50%), MLAEJ – Silver One Look (50%), MLAET – AMD One Look and MLAEQ – Nasdaq STARS. Can you provide bullet points/rationale for the reasons each make sense right now? What is the investment theme these align to? | compose | draft_only |  |  |  |  | communication.compose | Low |
| C039 | Client Messaging | This involves a $150 million client. Client has more sizeable capital becoming available soon and they are inquiring and thinking about ETFs a little more versus SMAs. Certainly being influenced by the fees and performance of which ETFs will always have the fee edge and have had the baton in performance in general for a while. We have been using variations of the Research models. Performance has been okay to this end; we are worried about losing the client. Is there any the firm literature we can pass along to the client for the compare and contrast. We know the pros and cons, but we can’t seem to find anything client friendly produced by the firm in the system. Also wondering if there is anything incorporating the Research models into the discussion. Thank you for any pieces you can send over. | compose | draft_only |  |  |  |  | communication.compose | Low |
| C040 | Client Messaging | B3h13957 – Enrolled in CIO ETF. The investment committee on this account is questioning the high international exposure (27%), especially since I gave them the last CIO Viewpoint from April showing an underweight. Any thoughts/color I could provide? Or if needed, thoughts on me manually or tactically bringing that position down in allocation and a way to do it. | retrieve | read_only |  |  |  |  | research.current_view | Low |
| C041 | Client Messaging | I hope you all had a great weekend. an advisor has a couple of clients that are participating in the Gotham Triple Advantage S&P 500 Strategy, and he is looking to sort out the performance figures. He just had a call with one of the Gotham reps who said that the fund is up around 10% this year, but in the performance on the firm’s end it is reflecting that the accounts are down this year. I noticed that there were capital losses that passed through to the account. | explain | read_only |  |  |  |  | communication.compose | Low |
| C042 | Client Messaging | an advisor is wanting to get a better understanding of the mechanics and performance reporting because it is obviously very different numbers that we are working with currently. For context, one of the account numbers is 223-35340. Not sure who to go to on this, so anything that you could do to point me in the right direction would be great. Thank you so much in advance for taking the time to help! | explain | read_only |  |  |  |  | communication.compose | Low |
| C043 | Client Messaging | I hope all is well. We have a client with a 2MM commitment that has some concerns around the software ecosystem given the impact of AI. Please let me know the best way to connect to get updates from your end. | troubleshoot_route | read_only |  |  |  |  | ops.contact_route | Low |
| C044 | Client Messaging | I’ve now seen the letter the firm sent to me. One thing does confuse me, the letter (attached) says that the net distributable amount is $17,389.88 per $1m commitment, and that the amount payable to me is $9,416.31. This confuses me because my original commitment was $1m, so I’m not clear why the amount payable to me is not $17,390, but an amount equal to (almost exactly) 76% of that. The letter doesn’t explain that. Could you please clarify why this is the case? Checking my records, I suspect the difference is a tax one. I last filed a W8BEN with the firm in February 2020, which I was told was valid until the end of 2023, which, until payment, would have covered the closing of my the firm account and the final distribution due to me. So I would guess that 24% is being retained by the firm for tax purposes? If this is what has happened, then before you arrange payment to me can we sort this out first, presumably all that needs to happen is that I send you a current W8BEN, establishing me as a non-US tax payer, with the firm then being able to adjust the amount due to me to the full $17,390 before wiring it to me. If this is the reason, please let me know and I will send you a current W8BEN. | evaluate | read_only |  | ✓ | ✓ |  | eligibility.evaluate | Low |
| C045 | Product Shelf | What funds are available in large cap growth? | evaluate | read_only |  |  |  |  | product.shelf_search | High |
| C046 | Product Shelf | What are approved ways to get small cap exposure? | evaluate | read_only |  |  |  |  | product.shelf_search | High |
| C047 | Product Shelf | Compare SMA vs ETF vs mutual fund for this client. | compare | read_only |  |  |  |  | product.compare | High |
| C048 | Product Shelf | Which CIO-recommended strategies fit an income objective? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C049 | Product Shelf | My client has $2M in cash. What options balance yield and liquidity? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C050 | Product Shelf | How should I structure tiered liquidity (daily, 3–6 months, 12 months) using approved solutions? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C051 | Product Shelf | Client is tax-sensitive. When does direct indexing make sense vs ETF? | compare | read_only |  |  |  |  | product.compare | High |
| C052 | Product Shelf | What vehicle gives tax-efficient exposure to the Russell 2000? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C053 | Product Shelf | Client wants 10–15% in alternatives. What approved options exist? | evaluate | read_only |  |  |  |  | product.shelf_search | High |
| C054 | Product Shelf | My client has a concentrated position. What CIO-aligned hedging options exist? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C055 | Product Shelf | Build a proposal based on CIO’s current model allocation. | prepare | read_only | ✓ |  |  |  | proposal.prepare | Med |
| C056 | Product Shelf | List products that fit this objective and note eligibility constraints. | compose | draft_only |  |  |  |  | product.compose | High |
| C057 | Product Shelf | What strategies help reduce volatility while maintaining income? | evaluate | read_only |  |  |  |  | product.shelf_search | High |
| C058 | Product Shelf | What CIO-aligned approaches diversify away from U.S. large cap without style drift? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C059 | Product Shelf | A manager was downgraded or put on hold. What alternatives should I consider? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C060 | Product Shelf | How do I find the right product solution fast for this client? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C061 | Product Shelf | Which strategies are available on platform for this objective? | retrieve | read_only |  |  |  |  | product.shelf_search | High |
| C062 | Product Shelf | Compare a structured note vs an SMA for this client. | compose | draft_only |  |  |  |  | product.compose | High |
| C063 | Product Shelf | Which clients qualify for alts but are not using them? | evaluate | read_only |  |  |  |  | product.shelf_search | High |
| C064 | Portfolio & Performance | How should I explain the key performance drivers in this portfolio to the client? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C065 | Portfolio & Performance | How should I explain which sector allocations impacted YTD performance? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C066 | Portfolio & Performance | What CIO-aligned narrative explains underperformance versus benchmark? | compare | read_only |  |  |  |  | portfolio.compare_scenario | High |
| C067 | Portfolio & Performance | Show before-and-after if we rebalance toward CIO targets, and explain the trade-offs. | compare | read_only |  | ✓ |  |  | portfolio.compare_scenario | High |
| C068 | Portfolio & Performance | How should I explain this client’s rate sensitivity and duration exposure? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C069 | Portfolio & Performance | What is the CIO-aligned way to explain concentration risk in this portfolio? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C070 | Portfolio & Performance | Which portfolios are out of alignment with CIO tactical ranges, and how should I prioritize outreach? | retrieve | read_only | ✓ |  |  |  | research.security_data | High |
| C071 | Portfolio & Performance | What is the CIO-aligned explanation for a performance outlier in this account group? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C072 | Portfolio & Performance | What reallocations would reduce risk while staying CIO-aligned, and what trade-offs should I explain? | explain | read_only | ✓ |  |  |  | portfolio.performance_explain | Med |
| C073 | Portfolio & Performance | Which clients are exposed to rates moving higher? | retrieve | read_only |  |  |  |  | research.security_data | High |
| C074 | Portfolio & Performance | Who is affected by today’s tech selloff? | retrieve | read_only |  |  |  |  | research.security_data | High |
| C075 | Portfolio & Performance | How did estimate revisions change for this stock over the last quarter? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | High |
| C076 | Portfolio & Performance | Summarize the last earnings call transcript and highlight key risks. | retrieve | read_only |  |  |  |  | research.security_data | High |
| C077 | Portfolio & Performance | What is the next earnings date and what is consensus expecting? | retrieve | read_only |  |  |  |  | research.security_data | High |
| C078 | Portfolio & Performance | How has credit spread moved for this issue, and what is driving it? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | High |
| C079 | Portfolio & Performance | Did any major ratings agencies change outlook or watch status for this bond issuer? | retrieve | read_only |  |  |  |  | research.security_data | High |
| C080 | Portfolio & Performance | How has this company’s short interest changed recently? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | High |
| C081 | Portfolio & Performance | What are the biggest news drivers affecting this holding today? | explain | read_only |  |  |  |  | portfolio.performance_explain | Med |
| C082 | Portfolio & Performance | Need some help with numbers showing our support of the structured-note platform. Looking for data from the last 12 months, how much of each note have we done (ITA, XLE, SX500, SPS500), how much did the firm do and where do we rank? For example, in the last 12 months we’ve done $X in ITA, the firm did $Y and we were the number 2 team allocating to it. | compose | draft_only |  | ✓ |  | ✓ | communication.compose | Low |
| C083 | Portfolio & Performance | Are you able to run a correlation analysis for the Craig Bornstein (CJB) equities to the S&P and to the Russell 3000 by chance? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | Low |
| C084 | Portfolio & Performance | I have a client that recently bulked over that was in a PIA strategy. He has $4MM w/me now but is selling roughly $6–7MM in art in the coming years. I was going to have MAA run a transition analysis but wanted to pick your brain to see if there was a better way to go about this. Both accounts are holding the same 17 positions and Micron is the reason for a majority of the gains in the accounts. Is there a better way to transition this to an SMA? Do we have an internal team that can run these holdings against the SMA universe to tell me the best overlap? | compute | read_only | ✓ |  |  |  | portfolio.analytics_compute | Low |
| C085 | Portfolio & Performance | I am have an annual client review with and UHNW client. I need you to provide a summary of commentary on YTD and since inception performance for every manager in the Portfolio. Please provide guidance on any recent manager guidance from Due Diligence and the latest CIO viewpoint for this client’s risk profile. | explain | read_only |  |  |  |  | portfolio.performance_explain | Low |
| C086 | Portfolio & Performance | We have a 7 MM prospect on Thursday we are getting together things for. See attached for some statements from February and I’ll send some from March after this. Objectives are tax management, reduce volatility and secured income stream. We put together some initial thoughts on an excel which I will send in a second email. Any additional thoughts, recs or suggestions here? | retrieve | read_only | ✓ |  | ✓ |  | research.security_data | Low |
| C087 | Portfolio & Performance | Please take a look at account 776-13522. We are going to be adding about $600000 to this account and I would like to move from taxable to muni bonds without selling the stocks and creating cap gains. What would be the best way to do that? | retrieve | read_only |  |  |  |  | research.security_data | Low |
| C088 | Portfolio & Performance | I have a client with a concentrated stock position with about $96,000 LTCC and $3450 in STCG. Can you help me work up a strategy and proposal to help him diversify out. My client is also in the 35% tax bracket. | prepare | read_only | ✓ | ✓ |  | ✓ | proposal.prepare | Low |
| C089 | Portfolio & Performance | Please run an overlap analysis for Account 284-29554 with 28S03159 & 28S00870. Would you be able to ask what the tax impact would be for 28S03159 T. Rowe Price US Blue Chip Growth, and 28S00870 Research-Based? I appreciate you sharing the verbiage and process of working with the MAA Transition Analysis team. | compute | read_only | ✓ | ✓ |  | ✓ | portfolio.analytics_compute | Low |
| C090 | Portfolio & Performance | Your guidance is appreciated on the attached stock portfolio (~$190K value) plus an additional $200k cash: 1. High income earner in California. 2. Has a lot of appreciated Northvale (NORV) stock held away (~$1.2M). 3. Looking for long term growth while generating tax losses to help ease the sale of Northvale (NORV) (currently wants to hold). 4. Small capital gains so not worried about the existing positions. Thinking a direct indexing of the S&P 500 but not sure which solution is best for this situation and whether there are some things I am not thinking about. Other than a couple 401(k)s and the Northvale (NORV) stock all is with BoA/the firm. | retrieve | read_only | ✓ |  | ✓ |  | research.security_data | Low |
| C091 | Portfolio & Performance | I inherited the attached PRSN CMA account (28G-23960) and would like to transition it to a custom managed strategy without creating much in capital gains. I have spent some time on the ETF portion and see some overlap with a couple of our CIO portfolios but feel there are better tools than me sorting and filtering through Excel modeling. Trying to keep diversification aligned with our capital market assumptions is also difficult as I am not sure which individual stock holdings are large growth or value, small or international without looking up each one individually. Your help in evaluating the attached is greatly appreciated to get this from PRSN to custom managed. | compute | read_only | ✓ |  | ✓ |  | portfolio.analytics_compute | Low |
| C092 | Portfolio & Performance | I met with a prospect today, prospect P-0001, who has a $183k edge account with only 3 holdings: AAPL, DIS, MSFT. He’s sitting on a $115k unrealized gain and is otherwise a great long-term prospect with a good future in front of him. Are there any preferred ways to move accounts like this into the Advisory program without triggering capital gains taxes? I was looking at the SMA options in the the Advisory program catalogue but unfortunately they’re all $500k+ minimums. Appreciate any insight you’re able to provide. | retrieve | read_only | ✓ |  |  |  | research.security_data | Low |
| C093 | Portfolio & Performance | Looking to place appx $15mm into Muni’s. Are you able to assist with finding the best strategy (laddered or managed) based on historical performance and cost. | compare | read_only |  | ✓ |  | ✓ | portfolio.compare_scenario | Low |
| C094 | Portfolio & Performance | Do we have any back tested data in the CIO Moderately Aggressive MF/ETF Tax Aware US? A MISA has a client who just got into the portfolio and is down 7% but trying to show them the performance over a cycle. | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | Low |
| C095 | Portfolio & Performance | I am currently blending the Zack’s All Cap-SMA and CIO ETF Core Portfolio strategies for the equity sleeve in a client’s portfolio. Am I correct that all the international and emerging market exposure is being picked up in the CIO ETF Core portfolio? In addition, if I were to incorporate the CIO ETF World Thematic Portfolio, is there any way of knowing how much if any overlap there may be between Zack’s All-Cap and the Thematic position? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | Low |
| C096 | Portfolio & Performance | Take a look at one of my client’s response regarding the Goldman TACS option we’ve been using for other clients. With regard to our discussion of using the Goldman Sachs tax loss harvesting portfolio, I discussed this with Carl, and we are hesitant because the S&P 500 is so heavily weighted toward the tech sector / AI, and that value appears to be sitting on top of a big bubble. Are there other indexes, perhaps with less risk, that offer the same tax harvesting strategy? What are your thoughts about investing in the S&P 500 with its current position in the tech sector? Carl and I seem to have a history of investing in market sectors just before the bubbles pop, and we have taken some big losses in the past. Are there other similar strategies that might be a bit more palatable to them? | retrieve | read_only |  |  |  |  | research.security_data | Low |
| C097 | Portfolio & Performance | Hi all, sorry for the ask, but Brandon was hoping you could help direct where to find a one stop shop to get correlation and performance numbers for the Alts listed in the attached. He went through each of the Fact Cards and got what I could, but Brandon thought there was a comprehensive report that is distributed (like a million pages long) that has said data. Could you help? Seeking 1 yr, 3 yr, 5 yr data as well as correlation data. | compute | read_only |  |  | ✓ |  | portfolio.analytics_compute | Low |
| C098 | Portfolio & Performance | What percentage of Coatue is invested in Anthropic? Can you provide a breakdown of the top 10 holdings and weights? | compute | read_only |  | ✓ |  | ✓ | portfolio.analytics_compute | Low |
| C099 | Monitoring | Which of my clients are impacted by today’s CIO update, and what should I do about it? | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C100 | Monitoring | Notify me when portfolios drift beyond CIO targets and provide a client-ready rationale. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C101 | Monitoring | Show me clients with unusually high cash balances and suggested CIO-aligned outreach. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C102 | Monitoring | Alert me to concentration risk above thresholds and suggested next conversations. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C103 | Monitoring | Which clients qualify for alts but are not using them, and what is the CIO-aligned action? | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C104 | Monitoring | Proactively flag portfolios with rising volatility and suggested risk mitigation options. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C105 | Monitoring | Surface next-best-actions across my book with supporting CIO citations. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C106 | Monitoring | Alert me when a credit rating changes for a holding owned by prioritized clients. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C107 | Monitoring | Notify me when CIO guidance changes materially for top clients. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C108 | Monitoring | Daily market brief mapped to client exposures. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C109 | Monitoring | Alert me if this closed-end fund premium/discount widens beyond a threshold. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C110 | Monitoring | Notify me when a fund expense ratio changes for products in my book. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C111 | Monitoring | Alert me to Morningstar rating changes for strategies we use. | monitor | read_only |  |  |  |  | monitoring.book_screen | High |
| C112 | Monitoring | Flag major estimate revisions for top holdings across my prioritized clients. | monitor | read_only | ✓ |  |  |  | monitoring.book_screen | High |
| C113 | Structured Products | Can you tell me exactly how much the client is receiving for the structured note NOTE-1 maturing on the 24th? The calculation date is 4/17/2026 but I want to be sure exactly how much we have to reinvest. Also the structured note NOTE-2 is being priced today. Can you also confirm the return on this note so we know exactly how much to reinvest? | compose | draft_only |  | ✓ |  | ✓ | structured.compose | Low |
| C114 | Structured Products | Can you send the maturity terms for MLZPV, MLZPZ. | explain | read_only |  |  |  |  | structured.terms_retrieve | Med |
| C115 | Structured Products | I’ve noticed there are duplicate ticker symbols in the structured-note archive on the website that are messing up the percentages for the structured notes that have recently matured. For example, NOTE-3. Are there any other structured notes that won’t show any information on the website? | explain | read_only |  |  |  |  | structured.terms_retrieve | Low |
| C116 | Decision Support | Summarize the decision trade-offs I should discuss with the client. | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C117 | Decision Support | List the key risks, benefits, and trade-offs of this recommendation. | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C118 | Decision Support | What approvals, constraints, or eligibility checks should I confirm before presenting this? | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C119 | Decision Support | What disclosures should accompany this recommendation? | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C120 | Decision Support | Create a client-ready decision summary I can document after the meeting. | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Med |
| C121 | Decision Support | Generate follow-up tasks and a checklist for next steps. | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C122 | Decision Support | Draft a post-meeting recap and next steps note. | compose | draft_only |  |  |  |  | communication.compose | High |
| C123 | Decision Support | What questions is the client likely to ask, and how should I answer? | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C124 | Decision Support | What assumptions is this recommendation sensitive to? | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C125 | Decision Support | Create a short compliance-friendly rationale that can be stored with the client notes. | prepare | read_only |  |  |  |  | decision.readiness_brief | Med |
| C126 | Decision Support | What portfolio recommendations make sense given CIO guidance and this client’s holdings? | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Med |
| C127 | Decision Support | What are the biggest portfolio risks across my book and what are CIO-aligned actions? | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Med |
| C128 | Decision Support | Can you generate a meeting book with standard sections + custom content? | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Med |
| C129 | Decision Support | Can the prospect’s assets transfer, and what is the proposed target portfolio? | evaluate | read_only | ✓ |  |  |  | eligibility.evaluate | High |
| C130 | Decision Support | What changed since the last review? | compare | read_only |  |  |  |  | product.compare | High |
| C131 | Decision Support | What do I need to know about this client before the meeting? I have a client that I believe is in MLN – 97% of his investments are in them. Would you be able to look at the statement and give me an insight for them. | compose | draft_only | ✓ |  | ✓ |  | communication.compose | Low |
| C132 | Decision Support | I have a client that I believe is in MLN – 97% of his investments are in them. Would you be able to look at the statement and give me an insight for them. He is an ultra-high-net-worth client – $3M in this account and 3 accounts just like this one. Can I send you the statement on this email chain? | prepare | read_only | ✓ |  | ✓ |  | decision.readiness_brief | Low |
| C133 | Decision Support | Want options strategies to help give some downside protection to concentrated positions. As well I would like to discuss strategies such as Gotham Quantinno. | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Low |
| C134 | Decision Support | I’m looking for information on STARS: what are they, how do they work in practice, what types of clients do they make sense for and can you provide an example of a popular one right now? | prepare | read_only |  |  |  |  | decision.readiness_brief | Low |
| C135 | Decision Support | I have a client bringing in about $8 MM of stock in June, once lock up expires. Can someone assist in looking at options, such as prepaid forward, collar, etc? And if anything can be done before lockup expires? His company Vista Bank sold to NBHC (stock symbol) and he received cash and about $8 MM in stock. | prepare | read_only | ✓ |  |  |  | decision.readiness_brief | Low |
| C136 | Decision Support | I just met a prospect who is a client of a real estate lawyer who wants to sell a $12 million commercial property. Wants to save on taxes. On the banking side is there anything we can offer? Is there a DST or similar tax saving offering/solution we can offer? Prospect does not intend to buy another property and just wants to cash in. | prepare | read_only |  |  |  |  | decision.readiness_brief | Low |
| C137 | Decision Support | I talked with Bill Osborne a bit yesterday. He let me know he knows some folks buying this already via the private market. Was not sure something like this was possible with us? | troubleshoot_route | read_only |  |  |  |  | ops.contact_route | Low |
| C138 | Decision Support | Do we have any strategies that offer passive income? I have a client who has passive losses from real estate outside of us and wants to generate passive income with us to offset. I am talking with the client today at 1:00 p.m. | retrieve | read_only |  |  |  |  | product.shelf_search | Low |
| C139 | Decision Support | Is there somebody on your team or at the firm in general in the high-net-worth space that can speak to all the following topics: Family Office, the family wealth center, Philanthropic Services & More UHNW items. My client did a private briefing back last August, but I do want to get these topics back in front of him in the coming months. I know we talked about how Rob Romano could jump on a call, but was not sure if he would specifically be talking about markets. If he is versed on these topics, that would be great too. It doesn’t have to be in full detail, but more of high level overview and what we have done in the past. If there is something else you think might be better for the big picture stuff, happy to hear it. | troubleshoot_route | read_only |  |  |  |  | ops.contact_route | Low |
| C140 | Decision Support | Regarding Coatue, what is the incentive fee? What class of shares am I buying? Can I buy in throughout the year? Same questions for KKR Infrastructure and Blackstone Private Real Estate. | retrieve | read_only |  |  |  |  | product.shelf_search | Low |
| C141 | Decision Support | Do you have a BlackRock rep’s name I could call about Aperio? | troubleshoot_route | read_only |  |  |  |  | ops.contact_route | Low |
| C142 | Decision Support | I have a client that is looking to invest funds in the research-based income and growth strategy however owns VZ in a self-directed account and reinvests the dividends. He wants to confirm that this could potentially cause a wash sale correct? | evaluate | read_only |  |  |  |  | eligibility.evaluate | Low |
| C143 | Decision Support | Ian is part of Jacob Burns team in Bellevue PWM (FA recruit team that came over in 2024). They have a few clients they would like to get into the Chickasaw MLP strategy. | troubleshoot_route | read_only |  |  |  |  | ops.contact_route | Low |
| C144 | Operations & Enrollment | If we are enrolling a new account in PGIM tax overlay do we need to have the cash in first or can we enroll in the strategy ahead of time? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Med |
| C145 | Operations & Enrollment | I’m enrolling in PGIM and don’t know if I need to input anything into the Manager Fee rate or not as it will be charged out of the Total Client Rate? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Med |
| C146 | Operations & Enrollment | What are the steps to enroll in a PAS Account? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Med |
| C147 | Operations & Enrollment | I am reaching out as a few of our clients invested in the Vista Foundation Access Fund V, L.P. have questions pertaining to their holding. Would you be able to put me in contact with a wholesaler at Vista that may be able to answer our questions? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Low |
| C148 | Operations & Enrollment | Client is looking to move positions from contra firm to same-name account at the firm, ACCT-X1 PH Treasury Corporation. Can you please let me know what is the easiest way to see if we can receive and hold the below: Owl Ventures IV, LP; Bain Capital Fund XIII, LP Class A Limited Partnership; PIMCO Corporate Opportunities Fund III Offshore Feeder LP; Soma Capital Fund III, LP; GEMS Fund 5 International LP; Bain Capital Venture Fund 2021, LP; Bain Capital Venture Fund 2022, LP; Private Equity VIII Offshore LP; Private Equity VIII Offshore LP; Private Equity IX Offshore LP; Brevet; Alvarium Private Equity Strategy 2022; Kingfish Fund IV LP; Apex Capital Core Fund I, LP; Jefferies Direct Lending Offshore Fund II LP. Pending your review and response, thank you. | evaluate | read_only |  |  | ✓ |  | custody.transfer_eligibility | Low |
| C149 | Operations & Enrollment | We submitted an order for account 714-11872. We thought we completed everything but now the deadline is pushed out to next month. What did we do wrong? There is nothing else to do in the dashboard. The Submit button is grayed out. I see in the purchase/exchanges tab that her profile is not approved? Did her profile expire between the time we sent the order and when it would have funded? We weren’t notified on this at all. Can we make an exception here? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Low |
| C150 | Operations & Enrollment | Can you please review these 2 requests to invest in US Fund? Both Blackstone funds, in a US corporation entity account. Both have offshore fund version, but client implemented wealth structure via a US Corporation as PHC. | retrieve | read_only |  |  | ✓ |  | operations.retrieve | Low |
| C151 | Operations & Enrollment | Thank you again for your help yesterday. I wanted to check in with you on this order we submitted yesterday. I chose our MSM as the manager approval when we submitted it, and he emailed us at EOD letting us know that he is going on sabbatical starting on Monday. Will that cause any issue with the approving of the order, or is it fine since it’s all submitted including paperwork today? | troubleshoot_route | read_only |  |  |  |  | ops.procedure_lookup | Low |
| C152 | Operations & Enrollment | I’m reaching out on behalf of FA Brent Hamlet to get your input on one of our top clients, Ronna Sue Pearlman. Her overall portfolio is approximately $42M, and she has several concentrated stock positions, as outlined in the snapshot below. We would greatly value your perspective on potential strategies to diversify these holdings while also creating tax-advantaged opportunities for the client. Holdings: AAPL $26.357MM ($7.022MM unrealized gains), APD $7.019MM ($2.072MM unrealized gains) and JNJ $7.136MM ($1.703MM unrealized gains). | prepare | read_only | ✓ | ✓ | ✓ |  | proposal.prepare | Low |
