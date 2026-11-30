# Ask Atlas in production: how a request flows

**What this shows:** how Ask Atlas works end to end, layer by layer. It covers sign-in, the gateways, the agent, the model, the tools and the data, for a screen loading, a chat question, generating a proposal and the nightly batch.

**Design (from you):**
- **UI:** a React SPA served from containers on the firm's container platform.
- **Sign-in:** the identity provider's PKCE flow, which returns a JWT. The JWT and the client ID go in the request headers.
- **Agent:**
  - **Everything goes through one agent.** Every screen and the chat call the Ask Atlas agent on the central agentic runtime, and the same agent runs the nightly batch.
  - **The agent doesn't use the model for deterministic work.**
  - The agent has an API endpoint, and an agentId identifies it in the agent registry.
- **Gateways:** an agent gateway in front of the runtime validates the token. The MCP gateway in front of the tools validates it again.
- **Data:** MCP servers over **read-optimized gold views in the lakehouse**, not the raw warehouse tables. Systems of record load the lakehouse nightly.
- **CIO content:** from the **CIO research service, owned by another team** and reached over A2A or MCP. It provides document lists, citations and summaries. Atlas does not ingest or index CIO publications.
- **Calculations:** a fee calculator, the tax-efficient transition model and proposal generation, called depending on the step and the type of opportunity.

**Added in earlier versions:**
- **Atlas gold tables:** the nightly pipeline writes opportunities, evidence and book summaries next to the firm's gold views.
- **Operational store (MongoDB):** sessions, progress, traces and draft proposals.
- **Entitlements service:** covers teams and coverage, not just the advisor's own book.
- **PII guard:** in the runtime, for every model call, by day and at night.

**Changed in this version** (in line with the opportunity engine stages document and the MCP server design):
- **CIO content from another team.** The in-house vector store of CIO publications is gone. The CIO research service is reached over A2A or MCP through the MCP gateway.
- **Serving store.** After the quality gates pass, the gold tables are published to a serving store in MongoDB, a cluster separate from the operational store. Screens and the client data MCP read from it, and switching snapshots is one alias change.
- **Nightly CIO citation prefetch.** One call per topic, not per household. The results go into a citation cache that screens and flag questions read without a live CIO call.
- **Selective nightly drafting with checks.** Drafts only for households with a meeting within 14 days or a new flag with impact ≥ 3, and only where inputs changed, at most 10 per advisor. Every draft is checked in code before it's stored: citations, figures, PII, length.
- **Two model tiers:** a chat tier for answers and a drafting tier for nightly drafts and summaries.

---

## 1. One agent, three kinds of request

| Mode | Who starts it | What happens | Model? |
|---|---|---|---|
| **Action** | A screen loads or the advisor clicks, e.g. `load_screen`, `generate_proposal` | The agent runs a named action from its catalog in the registry and calls the tools directly | **No.** Nothing is tokenized, because nothing goes to a model |
| **Chat** | The advisor types a question | The agentic loop: the model picks tools, the agent runs them, the model writes the answer | Yes, tokens only, through the PII guard |
| **Batch** | The scheduler, after the nightly switch | Figures and flags are already computed by the data pipeline. The agent prefetches CIO citations once per topic, then drafts for the selected households and checks each draft in code | Only for the drafts (drafting tier) |

**Why this works:** the step 2 panel (action) and the chat answer (chat) call the **same transition and fee tools**, so the numbers can't disagree. This is the production version of "Under the hood": ⚙ parts are actions, ✦ parts are model drafts.

## 2. The layers

![Layers](images/seq-1-layers.png)

| # | Layer | What runs there |
|---|---|---|
| 1 | Presentation | React SPA. Every screen and the chat call the agent |
| 2 | Identity | Identity provider: sign-in, MFA, short-lived JWT |
| 3 | Edge | Agent gateway: token checks, rate limits, routing by agentId |
| 4 | Agentic runtime | Scheduler, runtime, agent registry (action catalog, tools per mode, model tiers), Ask Atlas agent, PII guard |
| 5 | Model | Approved model endpoint; tokens only; chat tier and drafting tier |
| 6 | Tools | MCP gateway, entitlements service, client data MCP, program documents MCP, advice engine (fee, transition, proposal tools), workflow MCP; **CIO research service (other team)** |
| 7 | Data | **Serving store** (MongoDB; published nightly; read by screens and tools); lakehouse (raw, facts, features, Atlas gold tables; analytics and backtests); operational store (MongoDB; writes by day); program document store; systems of record. The CIO corpus belongs to the CIO team |

## 3. The full sequence (by day)

The example: the advisor opens Whitaker's Advisory move at step 2, asks "What if the budget is $500K?", then generates the proposal. The step numbers below match the diagram.

![Full sequence](images/seq-2-sequence.png)

The same diagram in three parts, easier to read on a small screen:

![A and B: sign in, a screen loads](images/seq-2a-signin-and-screen.png)

![C, D and E: a chat question](images/seq-2b-chat.png)

![F: generating the proposal](images/seq-2c-proposal.png)

### A · Sign in (steps 1–6), once per session

- The SPA makes a one-time secret (`code_verifier`) and sends only its hash to the identity provider.
- The advisor signs in with SSO and MFA.
- The SPA gets a short-lived **JWT** and a refresh token, **kept in memory**, not in browser storage.

### B · A screen loads (steps 7–29): action mode, no model

**7–8 · The SPA calls the agent** at `POST /agents/{agentId}/invoke`, in action mode, with `load_screen(screen, household, opportunity, step)`.
- **Headers:** the Bearer JWT and the client ID.

**Agent gateway checks:**
- the JWT's signature, against the identity provider's published keys (JWKS);
- issuer, audience, expiry and scopes;
- that the client ID **matches the one in the token**;
- the rate limit.

A bad token gets a 401 (step 9), and the SPA refreshes the token and retries once.

**10–12 · The runtime looks up the agentId in the registry.** It returns:
- the version and the model;
- the allowed tools;
- the **action catalog**: which actions are deterministic, which need confirmation;
- the policies.

**13–14 · The agent runs the action without the model.** It calls the MCP gateway with an **exchanged token** (audience: MCP gateway; subject: the advisor; scoped to this agent).

**15–16 · The MCP gateway asks the entitlements service** whether this advisor may see this household: own book, team or coverage.

**17–20 · The client data MCP reads the household document from the serving store.** It holds features, opportunities, evidence, and the stored nightly draft with its cached CIO citations. Everything is from last night's published snapshot. If the household's inputs have changed since drafting, the draft is marked stale and a fresh summary is made on demand.

**21–23 · The transition and fee tools calculate** for the current budget, reading lots and the fee schedule from the lakehouse gold views.

**24–29 · The runtime saves progress** ("step 2 opened") to MongoDB, then the screen renders.

### C · The advisor asks (steps 30–36): chat mode

**30–32 · The same endpoint is called in chat mode.** The body carries the message, the session ID and the context record (IDs only). The gateway runs the same token checks.

**33 · The runtime loads the session history** from MongoDB.

**35–36 · The PII guard tokenizes the question and context.** The household becomes `CLIENT_7`, and free text is scanned for identifiers.

### D · The agentic loop (steps 37–53)

**37–38 · The model asks for a tool.** It gets **only the tools for this step** and replies with the next call, e.g. `transition_plan(CLIENT_7, 500000)`.

**39–40 · The PII guard swaps tokens back to internal IDs.** The agent calls the MCP gateway, which runs the same checks as in B.

**41–51 · One of three paths, depending on the question:**

| Path | Steps | What happens |
|---|---|---|
| Client data | 41–44 | Read from the serving store: features, evidence and the **cached CIO citations** for each flag |
| Program rules | 45–46 | Program documents MCP: term sheet, brochure and conversion-rule passages with document, version and page |
| CIO view | 47–48 | **Only if the cached citations don't cover the question:** a live call to the CIO research service (other team), which returns citations and summaries, current versions only |
| Fee and transition | 49–51 | **The same tools the screen used in step 21** |

**52–53 · The result is tokenized again**, and retrieved text (program documents and CIO summaries) is treated as untrusted and checked for hidden instructions.

### E · The answer (steps 54–61)

**54–55 · The model writes the answer** in tokens, with citations. It never calculates figures itself.

**56 · The PII guard checks the answer and restores the names.** It scans for identifiers and checks that every token belongs to this request.

**58 · The runtime saves the turn and the tokenized trace** to MongoDB, for supervision, audit and "Under the hood".

**59–61 · The answer streams back** through the gateway (server-sent events).

### F · Generating the proposal (steps 62–73): a write, so the advisor confirms

**62–64 · The agent proposes and the advisor confirms.** The SPA then calls **action mode** with `generate_proposal`. The registry marks this action as needing confirmation.

**67–70 · The proposal tool generates it** from the gold views and **stores the draft in MongoDB**.

**71–73 · The advisor gets a link** to review the draft. Nothing goes to the client without the advisor.

## 4. Nightly: the pipeline builds tomorrow's views, the agent drafts

![Nightly batch](images/seq-3-nightly.png)

**1–4 · Overnight load and the opportunity engine** (the data pipeline, no model):
- **Load:** systems of record, including the program rules feeds, load the lakehouse. The load is reconciled against the source, and unmapped records go to quarantine.
- **Build:** facts, household features and program checks; rule evaluation then writes opportunities, evidence and the book summary.
- **Gate:** quality gates check totals, coverage, fee tiers and sample households.
- **Publish and switch:** the gold tables are published to new serving-store collections and the alias switches in one step. If any gate failed, yesterday's stays live and the team is alerted.

**5–13 · CIO citation prefetch, once per topic.**
- **Who runs it:** the scheduler starts the agent's nightly job with a **service identity limited to batch**, since there's no advisor token at night.
- **What's fetched:** for each topic with open flags (about 60), the agent asks the CIO research service for current citations and summaries.
- **Where it goes:** saved to `cio_citation_cache` through the workflow MCP's batch-only `save_citations`.
- **If the service times out:** one retry, then the cached entry is kept if it's under 7 days old.

**14–18 · Select.** Households with a meeting within 14 days, or a new flag with impact ≥ 3. Skip any whose material inputs haven't changed since the last draft. At most 10 per advisor, which is about 160,000 a night at full scale.

**19–30 · Draft and check, for each selected household (about 190 in flight, 04:30–07:00):**
1. Read features, flags, evidence and cached citations.
2. Tokenize through the PII guard.
3. Draft on the drafting tier, with a cached prefix: about 9,000 tokens in, 600 out.
4. **Check in code:** every citation must be in the cache, every $ and % figure must be in the request, no PII, length limit. Retry once naming the failure, else fall back to a template built from the evidence.
5. Restore names and save with `save_draft`, which is batch-only and refuses unchecked drafts.

**By day:**
- **Screens show the stored drafts with their citations.** If a household's inputs change during the day (a new budget, a chosen option), the draft is marked stale and a fresh summary is made on demand.
- **Drafting never delays the switch.** Households not drafted by 07:00 get their summary on first page open.
- **Every screen and answer shows the snapshot's "as of" date.** Trades made today aren't in it.
- **Sample records and sizing:** sections 14–15 of the opportunity engine stages document.

### CIO content: the other team's service

![CIO research service](images/seq-4-cio-service.png)

The CIO research team owns ingestion, search and summaries. Atlas uses the service three ways:

| When | How | Live CIO call? |
|---|---|---|
| Night (steps 1–5) | Prefetch once per topic into `cio_citation_cache` | Yes, about 120 calls a night |
| Day, screens and flag questions (6–9) | `get_opportunity_facts` returns evidence with the cached citations for the rule's topics | No |
| Day, a question not tied to a flag (10–13) | `search` or `list_citations` through the MCP gateway, with the advisor's token exchanged and entitlements passed through | Yes, about 19,000 a day; about 1 a second in the busiest hour |

**What Atlas needs from the CIO team:**
- stable citation IDs with document, version, section, page and publish date;
- summaries of at most about 200 tokens;
- current versions only, as-of filtering, and a notice when a document is superseded (step 14), so the cache entry is cleared;
- respect for who may see each document;
- p95 ≤ 1.5 s and about 10 requests a second sustained.

Everything the service returns is treated as untrusted text.

## 5. The operational store in MongoDB

MongoDB runs as **two clusters**:
- **Serving store:** published nightly; read-mostly. Holds household, evidence, book, `household_draft` and `cio_citation_cache`. Sized in section 13 of the opportunity engine stages document.
- **Operational store:** below. Everything Ask Atlas writes during the day.

The lakehouse stays read-only by day.

| Collection | One document per | Holds | Written by | Kept |
|---|---|---|---|---|
| `sessions` | Conversation | Turns (tokenized), context records, trace IDs | Runtime | Per the recordkeeping policy |
| `traces` | Request | Services called, rules, citations, guardrail results, model request in tokens | Runtime | Per the recordkeeping policy; feeds "Under the hood" and supervision |
| `work_items` | Advisor × household × opportunity | Step reached, options chosen, budget, reminders and due dates | Runtime (action and chat) | Until done, then archived |
| `guide_answers` | Household | The decision guide's answers (tax tolerance, who decides) | Runtime | While the client is active |
| `proposals` | Draft proposal | Option, figures, document ID, status (draft, reviewed, delivered) | Proposal tool | Per the recordkeeping policy |

**Setup:**
- **Indexes:** `advisorId` + `householdId` on every collection; `dueDate` on `work_items` for the bell and reminders; `traceId` on `traces`.
- **Write safety:** a replica set with majority writes, so a saved step or reminder isn't lost if a node fails.
- **Who gets in:** only the runtime and the proposal tool connect, each with its own service identity, and every query filters by the households the entitlements service allows. The SPA never connects directly.
- **What's stored:**
  - **Tokens, not names,** in `sessions` and `traces`; the token table stays in the PII guard.
  - **Internal IDs** in `work_items` and `proposals`.
  - **Encryption at rest:** turned on.
- **Retention:** expiry indexes (TTL) only for short-lived data, such as unsaved chat after a set number of days. Records that have to be kept go to the firm's archive before anything expires.

## 6. Which tools are offered, by screen and step

| Where the advisor is | Action on load (no model) | Tools offered to the model in chat |
|---|---|---|
| Book view, client list | Book and opportunities from the gold views | Client data |
| Client deep dive | Household view, CIO view (cached citations), stored draft | Client data, CIO research service |
| Step 1, what led here (any opportunity) | Opportunity facts with cached citations | Client data, program documents, CIO research service |
| Step 2, Advisory move | Strategy fit, **fee estimate**, **transition plan** | Client data, fee, transition, program documents |
| Step 2, other opportunities | Lots, maturities, cash | Client data, program documents, CIO research service |
| Step 3, proposal | Proposal sections | **Proposal generation** (needs confirmation) |

## 7. Cross-cutting

**Tracing:**
- One trace ID per request across every hop (W3C `traceparent`).
- The nightly run has its own trace ID per household.

**Tokens per hop:**

| Hop | Token |
|---|---|
| Browser → agent gateway | The advisor's JWT, audience = agent gateway |
| Runtime → MCP gateway (by day) | Exchanged token: audience = MCP gateway, subject = advisor, scoped to this agent |
| Runtime → MCP gateway (at night) | Service identity, batch scope only; `save_citations` and `save_draft` allowed only here |
| MCP gateway → CIO research service | Token exchanged for the CIO service's audience: the advisor's by day, the batch identity at night |
| MCP servers → stores | Service identity, with row filters from the entitlements service |
| Runtime, proposal tool → MongoDB | Their own service identities; queries filtered by allowed households |

**Capacity:**
- Screen loads go through the agent too, so the runtime and both gateways carry **every page view**, not just chat.
- Action mode should be fast: no model, and reads go to the serving store (indexed point reads by advisor and household).
- Size and autoscale the runtime for page views.
- **Nightly drafting:**
  - about 168,000 model requests including retries, about 19 a second and about 190 in flight over 04:30–07:00;
  - about 10M input tokens a minute on the drafting tier;
  - plan rate limits for that window separately from the chat peak (about 7.7M input tokens a minute at the busiest hour).

**When things fail:**
- **The model is unavailable:** actions still work, so the screens load and show the overnight drafts; only chat and new drafts pause.
- **The CIO research service is unavailable:** screens and flag questions still show the cached citations (kept up to 7 days). Chat says it can't reach CIO content for anything else. Nightly drafts go ahead without new citations and say so.
- **The runtime is unavailable:** the screens are down too, because everything goes through the agent. That makes the runtime as critical as any core API, so it needs the same availability targets.
- **A tool times out:** the agent answers with what it has and says what's missing.

## 8. Open questions for the platform teams

- **Action mode on the runtime:** does the runtime support named, deterministic actions with **no model call**, with a latency target for page loads? Or does every invocation go through the loop?
- **Token exchange:** does the identity provider support it for the runtime → MCP gateway hop?
- **Entitlements:** which service is the source for teams, client associates and coverage?
- **Gold views:** how fast is a single-household read on the lakehouse's SQL engine, and can Atlas write its own gold tables, or do they go through the data team's pipeline?
- **The nightly window:** is 04:30–07:00 available for drafting after the switch, and what rate limits can the model platform give the drafting tier in that window (about 10M input tokens a minute)?
- **CIO research team:** A2A or MCP? Stable citation IDs, superseded notices, entitlement passthrough, and the service levels above?
- **Streaming:** do both gateways pass server-sent events through without buffering?
- **MongoDB retention:** which collections count as books and records, and where are they archived?

## 9. What can still improve

In order of impact.

**1. Changes made today.**
- **The problem:** gold views are as of last night. If the advisor sells a position or moves cash this morning, Atlas could still suggest the sale or count the cash.
- **The fix:** add a small tool, `get_activity_since(snapshot)`, that reads today's orders, executions and cash movements from the order system. Atlas then either shows them alongside the figures or warns "1 trade since last night isn't reflected".
- **Also:** hide opportunities the advisor has already acted on. MongoDB's `work_items` knows.

**2. A snapshot ID on everything.** Every response, cache key, trace and work item carries the snapshot ID. Then:
- a page never mixes two snapshots while the switch happens;
- "what changed since you left" compares two snapshots;
- an answer can always be reproduced.

**3. Contracts for the gold views and versioned tools.**
- A change to a gold view's columns can silently break an MCP tool, so put contract tests in the data team's pipeline.
- Pin each MCP tool version to the agent version in the registry.

**4. Evals in the release path.** Before an agent version in the registry takes traffic, it runs:
- expected values for every action;
- graded answers for chat questions;
- the planted-identifier leak test;
- attack tests.

Then roll it out to a share of advisors first, and keep the previous version one switch away. Thumbs-down feedback, stored in MongoDB, feeds new test questions.

**5. Lower nightly cost further.**
- **Already in the design:** the input-hash skip, the per-advisor cap, cached prompt prefixes and the drafting tier.
- **Still open:** use the provider's batch endpoint for drafts that aren't urgent. Meeting prep within 2 days stays real time; everything else can land by mid-morning.

**6. Tighter service-to-service security.**
- Mutual TLS between the gateways, the runtime and the MCP servers.
- Network rules so that only the PII guard's path can reach the model endpoint.
- Write tools (proposal generation) behind their own MCP gateway policy.

**7. Better search of the program documents.**
- Combine keyword and vector search for term sheets and the brochure. Exact phrases like "short-term budget" match better that way.
- CIO search quality belongs to the CIO research team. Atlas tracks citation precision in its evals and reports issues to them.

**8. Write back to the systems advisors already use.**
- Sync reminders and work items to the CRM's tasks.
- Hand approved proposals to the proposal system of record.

That avoids a second task list and a second proposal store.

**9. A switch per mode.** The registry can turn off chat or the nightly drafts for an agent version while actions keep running, so screens stay up during a model incident or a supervisory review.

## Appendix: diagram sources

The layers diagram is HTML (`src/1-layers.html` in the zip). The sequences are Mermaid:

### Full sequence (by day)

```mermaid
sequenceDiagram
  autonumber 1
  box rgb(240,244,248) Presentation · browser
    actor U as Advisor
    participant SPA as Ask Atlas UI (React SPA)
  end
  box rgb(246,240,252) Identity
    participant IDP as Identity provider (OIDC, PKCE)
  end
  box rgb(238,246,240) Edge
    participant AGW as Agent gateway
  end
  box rgb(252,246,234) Atlas agentic runtime
    participant RT as Runtime
    participant REG as Agent registry
    participant AG as Ask Atlas agent (agentId)
    participant PG as PII guard
  end
  box rgb(243,239,252) Model
    participant LLM as Approved model endpoint
  end
  box rgb(236,244,252) Tools
    participant MGW as MCP gateway
    participant ENT as Entitlements service
    participant DM as Client data MCP
    participant RM as Program documents MCP
    participant CT as Fee · transition · proposal tools
  end
  box rgb(255,255,255) Other team
    participant CIO as CIO research service (A2A or MCP)
  end
  box rgb(244,244,244) Data
    participant SVS as Serving store (MongoDB, published nightly)
    participant SS as Lakehouse gold views (read-optimized)
    participant OPS as Operational store (MongoDB)
  end

  Note over U,IDP: A · Sign in, once per session
  U->>SPA: Open Atlas (static bundle served from the container platform)
  Note right of SPA: Make code_verifier and code_challenge (S256)
  SPA->>IDP: Redirect to /authorize with client_id, code_challenge, scopes
  IDP->>U: Single sign-on and MFA
  IDP-->>SPA: Redirect back with authorization code
  SPA->>IDP: POST /token with code, code_verifier, client_id
  IDP-->>SPA: Access token (JWT, short-lived) and refresh token, held in memory
  
  Note over U,SS: B · A screen loads: same agent, deterministic action, no model
  U->>SPA: Open Whitaker · Advisory move · step 2
  SPA->>AGW: POST /agents/{agentId}/invoke. Bearer JWT, client ID. Body - mode action, load_screen(screen, household ID, opportunity, step)
  Note right of AGW: Validate the JWT - signature (JWKS), issuer, audience, expiry, scopes. Client ID must match the token. Rate limit.
  alt Token missing, expired or invalid
    AGW-->>SPA: 401, the UI refreshes the token and retries once
  end
  AGW->>RT: Forward with the verified identity
  RT->>REG: Look up agentId
  REG-->>RT: Version, model, allowed tools, action catalog, policies
  RT->>AG: Run action load_screen
  Note right of AG: Deterministic action. No model call, so no PII guard needed.
  AG->>MGW: get_screen_data(household, step), transition_plan(household, budget). Token exchanged, scoped to this agent.
  MGW->>ENT: May this advisor see this household?
  ENT-->>MGW: Yes - own book, team or coverage
  MGW->>DM: get_screen_data(household, step)
  Note right of DM: Serving store collections are published after the nightly quality gates pass.
  DM->>SVS: Read the household document - features, opportunities, evidence, stored draft with cached CIO citations
  SVS-->>DM: Last night's snapshot, draft marked stale if inputs changed
  DM-->>MGW: Approved fields only
  MGW->>CT: transition_plan(household, budget), fee_estimate(household, strategy)
  CT->>SS: Lots, cost basis, fee schedule (gold views)
  CT-->>MGW: Years, tax per year, fee per year
  MGW-->>AG: Results, call logged
  AG-->>RT: Screen data
  RT->>OPS: Save progress (step 2 opened)
  RT-->>AGW: Response
  AGW-->>SPA: Response
  SPA-->>U: Step 2 panel with the transition schedule
  
  Note over U,PG: C · The advisor asks in the chat (same agent, chat mode)
  U->>SPA: "What if the budget is $500K?"
  SPA->>AGW: POST /agents/{agentId}/invoke. Bearer JWT, client ID. Body - mode chat, message, session ID, context record (IDs only)
  AGW->>RT: Same token checks, then forward
  RT->>OPS: Load the session history
  RT->>AG: Start the chat turn
  AG->>PG: Tokenize the question and context
  PG-->>AG: Household becomes CLIENT_7, free text scanned for identifiers
  
  Note over AG,CIO: D · Agentic loop, until the agent has what it needs (step limit from the registry)
  loop Each step of the loop
    AG->>LLM: Instructions, tokenized context, results so far, tools for this step
    LLM-->>AG: Next tool call, e.g. transition_plan(CLIENT_7, budget 500000)
    AG->>PG: Swap tokens back to internal IDs
    AG->>MGW: Tool call with the exchanged token
    Note right of MGW: Same checks as in B - token, tool allowed for this agent, entitlements
    alt Client data
      MGW->>DM: get_positions, get_opportunity_facts(household)
      DM->>SVS: Read the serving store
      SVS-->>DM: Features, evidence, cached CIO citations for each flag
      DM-->>MGW: Approved fields only
    else Program rules (program documents MCP)
      MGW->>RM: search("what counts toward the budget")
      RM-->>MGW: Term sheet passages with document, version and page
    else CIO view (the other team's service - nightly cache first)
      MGW->>CIO: list_citations or search, only if the cached citations don't cover the question
      CIO-->>MGW: Citations and summaries, current versions only
    else Fee and transition (the same tools the screen used in B)
      MGW->>CT: transition_plan(household, 500000)
      CT->>SS: Lots, cost basis
      CT-->>MGW: Years, tax per year
    end
    MGW-->>AG: Tool result
    AG->>PG: Tokenize the result, check retrieved text for hidden instructions
  end
  
  Note over U,OPS: E · Answer
  AG->>LLM: Write the answer from the results, cite sources
  LLM-->>AG: Answer in tokens, with citations
  AG->>PG: Scan the answer, restore names
  AG-->>RT: Answer, citations, next steps, trace ID
  RT->>OPS: Save the turn and the tokenized trace (supervision, audit)
  RT-->>AGW: Stream the answer (server-sent events)
  AGW-->>SPA: Stream
  SPA-->>U: Answer with citation chips
  
  Note over U,OPS: F · Step 3, generate the proposal (a write, so the advisor confirms)
  AG-->>SPA: Proposes "Generate the proposal for the chosen option?"
  U->>SPA: Confirm
  SPA->>AGW: POST invoke, mode action, generate_proposal(household, option, budget). Bearer JWT
  AGW->>RT: Same token checks, then forward
  RT->>AG: Run action generate_proposal (confirmed)
  AG->>MGW: proposal_generate(household, option, budget)
  MGW->>CT: Generate the proposal
  CT->>SS: Positions, trades, figures
  CT->>OPS: Store the draft proposal
  CT-->>MGW: Proposal document ID
  MGW-->>AG: Proposal ready
  AG-->>SPA: Link to the draft proposal for review
```

### Nightly

```mermaid
sequenceDiagram
  autonumber 1
  box rgb(252,246,234) Atlas agentic runtime
    participant SCH as Scheduler
    participant RT as Runtime
    participant AG as Ask Atlas agent (batch mode)
    participant PG as PII guard
  end
  box rgb(243,239,252) Model
    participant LLM as Model endpoint (drafting tier)
  end
  box rgb(236,244,252) Tools
    participant MGW as MCP gateway
    participant DM as Client data MCP
    participant WF as Workflow MCP
  end
  box rgb(255,255,255) Other team
    participant CIO as CIO research service (A2A or MCP)
  end
  box rgb(244,244,244) Data
    participant SVS as Serving store (MongoDB)
    participant GOLD as Lakehouse (Atlas gold tables)
    participant WH as Lakehouse raw and refined
    participant SOR as Systems of record
  end

  Note over SOR,GOLD: 1 · Overnight load and the opportunity engine (data pipeline, no model)
  SOR->>WH: Positions, lots, accounts, clients, transactions, program rules feeds
  Note right of WH: Reconcile to source, quarantine unmapped records
  WH->>GOLD: Facts, household features, program checks, rules → opportunity, evidence, book summary
  Note right of GOLD: Quality gates - totals, coverage, fee tiers, sample households
  GOLD->>SVS: Publish to new collections for the snapshot (household, evidence, book)
  SVS->>SCH: Alias switched to the new snapshot (if any gate failed, yesterday's stays live)

  Note over SCH,CIO: 2 · CIO citation prefetch, once per topic (not per household)
  SCH->>RT: Run nightly drafting for agentId (service identity, batch scope)
  RT->>AG: Start the batch
  AG->>MGW: list_citations(topic) for each topic with open flags (about 60)
  MGW->>CIO: Same, with the CIO service's token audience
  CIO-->>MGW: Current citations and summaries
  MGW-->>AG: Results (timeout: retry once, then keep a cached entry under 7 days old)
  AG->>MGW: save_citations (batch only)
  MGW->>WF: Write
  WF->>SVS: cio_citation_cache

  Note over AG,SVS: 3 · Select: meeting within 14 days or new flag with impact 3+, inputs changed, at most 10 per advisor
  AG->>MGW: get_book(selection)
  MGW->>DM: Bulk read (batch quota)
  DM->>SVS: Household documents, input hashes, previous drafts
  DM-->>MGW: Selected households (about 160,000 at full scale)
  MGW-->>AG: Queue

  Note over AG,SVS: 4 · Draft and check (about 190 in flight, 04:30-07:00)
  loop Each selected household
    AG->>MGW: get_household, get_opportunity_facts
    MGW->>DM: Read
    DM-->>MGW: Features, flags, evidence, cached citations
    MGW-->>AG: Results
    AG->>PG: Tokenize - household becomes a token, no identifiers
    AG->>LLM: Draft request (cached prefix, about 9,000 tokens in)
    LLM-->>AG: Draft in tokens with citation IDs (about 600 tokens out)
    AG->>AG: Checks - citations in the cache, every $ and % in the request, no PII, length. Retry once, else template
    AG->>PG: Restore names for display
    AG->>MGW: save_draft (batch only, refuses unchecked drafts)
    MGW->>WF: Write
    WF->>SVS: household_draft
  end
  Note over AG,SVS: Drafting never delays the switch. Drafts not done by 07:00 are made on first page open.
```

### CIO research service

```mermaid
sequenceDiagram
  autonumber 1
  participant AG as Ask Atlas agent
  participant MGW as MCP gateway
  participant DM as Client data MCP
  participant SVS as Serving store (citation cache)
  participant CIO as CIO research service (other team)
  Note over AG,CIO: Night - prefetch once per topic
  AG->>MGW: list_citations(topic, as_of)
  MGW->>CIO: Token audience = CIO service, batch identity
  CIO-->>MGW: Citation ID, document, version, section, page, publish date, summary
  MGW-->>AG: Results, marked untrusted
  AG->>SVS: save_citations (through the workflow MCP)
  Note over AG,CIO: Day - screens and flag questions use the cache
  AG->>MGW: get_opportunity_facts(household, rule)
  MGW->>DM: Read
  DM->>SVS: Evidence + cached citations for the rule's topics
  DM-->>AG: No live CIO call needed
  Note over AG,CIO: Day - a question not tied to a flag
  AG->>MGW: search(query)
  MGW->>CIO: Token exchanged for the advisor, entitlements passed through
  CIO-->>MGW: Ranked citations with summaries
  MGW-->>AG: Results, marked untrusted and checked for hidden instructions
  Note over CIO,SVS: When a document is superseded
  CIO-->>SVS: Superseded notice clears the cached entry (or the nightly prefetch replaces it)
```

