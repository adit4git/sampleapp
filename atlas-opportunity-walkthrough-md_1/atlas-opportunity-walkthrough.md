# From raw data to advisor action: how Atlas finds opportunities

Slide-by-slide copy of `atlas-opportunity-walkthrough.pptx` (47 slides), for reading without PowerPoint. All households, securities and figures are illustrative and come from the Atlas simulation (snapshots of 26 and 27 Nov 2026).

## Contents

| Section | Slides |
|---|---|
| [Overview](#overview) | 1–2 |
| [Pipeline, data sources and the flow](#pipeline-data-sources-and-the-flow) | 3–8 |
| [Row-by-row trace from raw tables to the final store](#row-by-row-trace-from-raw-tables-to-the-final-store) | 9–19 |
| [Households and their opportunities](#households-and-their-opportunities) | 20–28 |
| [CIO citations](#cio-citations) | 29–30 |
| [Advisor screens](#advisor-screens) | 31–34 |
| [Ask Atlas](#ask-atlas) | 35–37 |
| [What comes next](#what-comes-next) | 38 |
| [Appendix: holdings for the other nine households](#appendix-holdings-for-the-other-nine-households) | 39–47 |

---

## Overview

### Slide 1. From raw data to advisor action: how Atlas finds opportunities

![Slide 1: From raw data to advisor action: how Atlas finds opportunities](images/slide-01.png)

> **Note:** Purpose: show a non-technical audience how nightly data becomes the opportunities an advisor sees, using real rows from the simulation.

### Slide 2. Atlas turns nightly feeds into ranked, evidenced opportunities, and every figure an advisor sees traces back to a raw row

*EXECUTIVE SUMMARY*

![Slide 2: Atlas turns nightly feeds into ranked, evidenced opportunities, and every figure an advisor sees traces back to a raw row](images/slide-02.png)

> **Note:** Read top to bottom. Each message is backed by later slides: pipeline, sources and flow (3-8), row-by-row trace from raw tables to the final store (9-19), households (20-28), CIO citations (29-30), screens (31-34), Ask Atlas (35-37); holdings for the other nine households are in the appendix (39-47).

---

## Pipeline, data sources and the flow

### Slide 3. Eight sources flow through four stores each night; screens and Ask Atlas read only the published results

*OVERALL DATA PIPELINE*

![Slide 3: Eight sources flow through four stores each night; screens and Ask Atlas read only the published results](images/slide-03.png)

> **Note:** The gates decide whether tonight's serving documents go live. Nothing in the daytime reads the lakehouse directly.

### Slide 4. Eleven client and account feeds arrive each night; each is curated into a core table before any rule reads it

*DATA SOURCES · CLIENT AND ACCOUNT FEEDS*

![Slide 4: Eleven client and account feeds arrive each night; each is curated into a core table before any rule reads it](images/slide-04.png)

> **Note:** Planned cash flows are entered in the financial planning tool by the advisor with the client and marked committed or tentative; only committed flows reduce excess cash.

### Slide 5. Market and reference feeds, and the program rules releases, are curated the same way and pinned to the night

*DATA SOURCES · MARKET, REFERENCE AND PROGRAM FEEDS*

![Slide 5: Market and reference feeds, and the program rules releases, are curated the same way and pinned to the night](images/slide-05.png)

### Slide 6. Each store has one writer and known readers; chat history and the CIO cache sit in the stores the day reads

*EVERY TABLE HAS A HOME*

![Slide 6: Each store has one writer and known readers; chat history and the CIO cache sit in the stores the day reads](images/slide-06.png)

> **Note:** Full list with every column: docs/data-sources-and-lineage.md and docs/data-dictionary.md in the simulation package.

### Slide 7. Nine nightly steps carry data from the raw store to the advisor app; step 6 is where opportunities are created

*THE FLOW*

![Slide 7: Nine nightly steps carry data from the raw store to the advisor app; step 6 is where opportunities are created](images/slide-07.png)

> **Note:** Step 6 (amber) is where opportunities are created. The tables under each step are the main ones written by that step.

### Slide 8. Each step has a clear job, named tables and a control that protects the advisor from bad results

*THE FLOW IN DETAIL*

![Slide 8: Each step has a clear job, named tables and a control that protects the advisor from bad results](images/slide-08.png)

> **Note:** Table text is 11pt by design: this slide is a reference page for pre-reading.

---

## Row-by-row trace from raw tables to the final store

### Slide 9. Raw codes become plain values, and each household is assigned the advisor who covers it on the night

*TRACE · STEP 1 → 2 · CLEAN UP*

![Slide 9: Raw codes become plain values, and each household is assigned the advisor who covers it on the night](images/slide-09.png)

### Slide 10. Positions become the value of record; the unknown security is set aside instead of silently dropped

*TRACE · STEP 1 → 3 · POSITIONS*

![Slide 10: Positions become the value of record; the unknown security is set aside instead of silently dropped](images/slide-10.png)

### Slide 11. Each tax lot is priced at tonight's price, so gain or loss, holding term and missing basis are known per lot

*TRACE · STEP 1 → 3 · TAX LOTS*

![Slide 11: Each tax lot is priced at tonight's price, so gain or loss, holding term and missing basis are known per lot](images/slide-11.png)

### Slide 12. Ratings get a direction from the rating scale, and fund holdings add hidden stock exposure

*TRACE · RATINGS AND FUND LOOK-THROUGH*

![Slide 12: Ratings get a direction from the rating scale, and fund holdings add hidden stock exposure](images/slide-12.png)

### Slide 13. All of H001's facts collapse into one profile row, each measure built from named curated tables

*TRACE · STEP 3 → 4 · HOUSEHOLD PROFILE*

![Slide 13: All of H001's facts collapse into one profile row, each measure built from named curated tables](images/slide-13.png)

### Slide 14. All 13 rules run on H001's profile row; 11 say yes, and each result records why it could be trusted

*TRACE · STEP 4 → 5 · RULE RESULTS*

![Slide 14: All 13 rules run on H001's profile row; 11 say yes, and each result records why it could be trusted](images/slide-14.png)

### Slide 15. Each yes becomes an opportunity row, compared with last night and scored on four ranking dimensions

*TRACE · STEP 5 → 6 · OPPORTUNITIES*

![Slide 15: Each yes becomes an opportunity row, compared with last night and scored on four ranking dimensions](images/slide-15.png)

### Slide 16. Each opportunity gets traceable fact rows, and the advisor's whole book is ranked into one list

*TRACE · STEP 6 → 8 · EVIDENCE AND RANKING*

![Slide 16: Each opportunity gets traceable fact rows, and the advisor's whole book is ranked into one list](images/slide-16.png)

### Slide 17. After the quality checks pass, the household's results are published as one document the screens and Ask Atlas read

*TRACE · STEP 9 · FINAL STORE*

![Slide 17: After the quality checks pass, the household's results are published as one document the screens and Ask Atlas read](images/slide-17.png)

### Slide 18. A committed home purchase in the financial planning tool turns a large cash balance into no excess cash

*TRACE · H009 · PLANNED CASH FLOW*

![Slide 18: A committed home purchase in the financial planning tool turns a large cash balance into no excess cash](images/slide-18.png)

### Slide 19. When the rating feed does not arrive, the downgrade opportunity is marked data unavailable, not resolved

*TRACE · NIGHT 2 · MISSING FEED*

![Slide 19: When the rating feed does not arrive, the downgrade opportunity is marked data unavailable, not resolved](images/slide-19.png)

---

## Households and their opportunities

### Slide 20. Whitaker holds $3.54M in two brokerage accounts; 14.7% sits in cash against a 5% target

*HOUSEHOLD 1 · H001 WHITAKER · HOLDINGS*

![Slide 20: Whitaker holds $3.54M in two brokerage accounts; 14.7% sits in cash against a 5% target](images/slide-20.png)

> **Note:** H001 Whitaker Household, advisor A100. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 21. One brokerage household yields 11 opportunities; a CD maturing in 21 days ranks first on the advisor's list

*HOUSEHOLD 1 · H001 WHITAKER*

![Slide 21: One brokerage household yields 11 opportunities; a CD maturing in 21 days ranks first on the advisor's list](images/slide-21.png)

> **Note:** Tables: raw.position, raw.tax_lot, raw.crm_meeting → fact.* → feat.household_features_S_20261127 → gold.rule_eval → gold.opportunity → gold.ranked_work.

### Slide 22. Petrov is 91% equity in a single advisory account against a 55% target

*HOUSEHOLD 2 · H011 PETROV · HOLDINGS*

![Slide 22: Petrov is 91% equity in a single advisory account against a 55% target](images/slide-22.png)

> **Note:** H011 Petrov Household, advisor A100. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 23. Stock held inside a fund pushes H011 over the 10% concentration line; a direct-only view would miss it

*HOUSEHOLD 2 · H011 PETROV*

![Slide 23: Stock held inside a fund pushes H011 over the 10% concentration line; a direct-only view would miss it](images/slide-23.png)

> **Note:** The same exposure figure is used for detection, sizing and evidence, so the advisor never sees two different percentages.

### Slide 24. Haddad holds almost half of its $1.04M in cash, but that cash is earmarked for a home purchase

*HOUSEHOLD 3 · H009 HADDAD · HOLDINGS*

![Slide 24: Haddad holds almost half of its $1.04M in cash, but that cash is earmarked for a home purchase](images/slide-24.png)

> **Note:** H009 Haddad Household, advisor A200. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 25. Cash already committed to a home purchase is not flagged as idle, while the maturing CD still is

*HOUSEHOLD 3 · H009 HADDAD*

![Slide 25: Cash already committed to a home purchase is not flagged as idle, while the maturing CD still is](images/slide-25.png)

> **Note:** Without the planned cash flow, the household would have been told to invest money it needs in three weeks.

### Slide 26. Ortiz holds $1.55M, mostly bonds in an advisory account; after a $370K withdrawal, cash is back at target

*HOUSEHOLD 4 · H003 ORTIZ · HOLDINGS*

![Slide 26: Ortiz holds $1.55M, mostly bonds in an advisory account; after a $370K withdrawal, cash is back at target](images/slide-26.png)

> **Note:** H003 Ortiz Household, advisor A200. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 27. A $370,000 withdrawal changes three opportunities overnight; each status says exactly why

*HOUSEHOLD 4 · H003 ORTIZ*

![Slide 27: A $370,000 withdrawal changes three opportunities overnight; each status says exactly why](images/slide-27.png)

> **Note:** Tables: raw.position (both nights) → feat.household_features_S_20261126 / _27 → gold.rule_eval → gold.opportunity with lifecycle.

### Slide 28. Four households show the four ways an opportunity is captured: direct, through funds, net of plans and over time

*HOUSEHOLDS COMPARED*

![Slide 28: Four households show the four ways an opportunity is captured: direct, through funds, net of plans and over time](images/slide-28.png)

> **Note:** All four come from the same 13 rules and the same tables; only the data differs.

---

## CIO citations

### Slide 29. CIO research is fetched each night for the topics tonight's opportunities raise, and only current, advisor-facing citations are used

*CIO CITATIONS*

![Slide 29: CIO research is fetched each night for the topics tonight's opportunities raise, and only current, advisor-facing citations are used](images/slide-29.png)

> **Note:** CIO corpus ingestion is out of scope; the other team's service returns citations and summaries. The mock in the simulation reproduces a timeout and a withdrawal.

### Slide 30. The cache keeps citation metadata and a short summary per topic, never full documents, and knows when each expires

*CIO CITATION CACHE*

![Slide 30: The cache keeps citation metadata and a short summary per topic, never full documents, and knows when each expires](images/slide-30.png)

---

## Advisor screens

### Slide 31. Five screens and Ask Atlas read published documents, so every element traces back to a pipeline table

*MAPPING TO THE ADVISOR APP*

![Slide 31: Five screens and Ask Atlas read published documents, so every element traces back to a pipeline table](images/slide-31.png)

### Slide 32. The advisor's morning starts with one ranked list; H001's maturing CD is first because a date is close

*SCREEN 1 · BOOK*

![Slide 32: The advisor's morning starts with one ranked list; H001's maturing CD is first because a date is close](images/slide-32.png)

### Slide 33. Opening H001 shows each opportunity as a card, with the facts behind it one click away

*SCREEN 2 · CLIENT VIEW AND EVIDENCE*

![Slide 33: Opening H001 shows each opportunity as a card, with the facts behind it one click away](images/slide-33.png)

### Slide 34. The meeting-prep brief is drafted overnight, and every number and citation in it is checked before it is shown

*SCREEN 3 · MEETING PREP*

![Slide 34: The meeting-prep brief is drafted overnight, and every number and citation in it is checked before it is shown](images/slide-34.png)

---

## Ask Atlas

### Slide 35. Advisors can skip the screens and ask Atlas directly; answers come from the same documents through the same checks

*ASK ATLAS · HOW IT WORKS*

![Slide 35: Advisors can skip the screens and ask Atlas directly; answers come from the same documents through the same checks](images/slide-35.png)

### Slide 36. The same opportunity data answers book, client and program questions in chat, and refuses clients the advisor does not cover

*ASK ATLAS · EXAMPLE QUESTIONS*

![Slide 36: The same opportunity data answers book, client and program questions in chat, and refuses clients the advisor does not cover](images/slide-36.png)

> **Note:** Ask Atlas does not bypass the opportunity flow: it reads the same published documents the screens read, so chat and screens never disagree. Each turn is saved in ops.chat_turn (next slide).

### Slide 37. Chat history lives in the operational store with work items and workflows, and every answer can be replayed from its fact ids

*ASK ATLAS · CONVERSATION HISTORY*

![Slide 37: Chat history lives in the operational store with work items and workflows, and every answer can be replayed from its fact ids](images/slide-37.png)

> **Note:** The nightly pipeline never reads chat history. Work items changed in chat go to ops.work_item like any other dismissal.

---

## What comes next

### Slide 38. The simulation proves the opportunity flow end to end; the program and transition rules are the next build

*WHAT THIS SHOWS AND WHAT COMES NEXT*

![Slide 38: The simulation proves the opportunity flow end to end; the program and transition rules are the next build](images/slide-38.png)

---

## Appendix: holdings for the other nine households

### Slide 39. Kaplan holds $6.06M, two-thirds in an advisory account, and sits close to its own mandate

*APPENDIX · H002 KAPLAN · HOLDINGS*

![Slide 39: Kaplan holds $6.06M, two-thirds in an advisory account, and sits close to its own mandate](images/slide-39.png)

> **Note:** H002 Kaplan Family, advisor A100. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (mandate).

### Slide 40. Delacroix's $2.0M is close to its target mix, but a quarter of it is one stock inside the advisory account

*APPENDIX · H004 DELACROIX · HOLDINGS*

![Slide 40: Delacroix's $2.0M is close to its target mix, but a quarter of it is one stock inside the advisory account](images/slide-40.png)

> **Note:** H004 Delacroix Household, advisor A100. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 41. Nakamura is 79% equity against a 70% target, and its single-stock risk sits in an IRA

*APPENDIX · H005 NAKAMURA · HOLDINGS*

![Slide 41: Nakamura is 79% equity against a 70% target, and its single-stock risk sits in an IRA](images/slide-41.png)

> **Note:** H005 Nakamura Household, advisor A200. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 42. Moreau's $1.34M is now all advisory after its brokerage account converted; bonds are 10 points over target

*APPENDIX · H006 MOREAU · HOLDINGS*

![Slide 42: Moreau's $1.34M is now all advisory after its brokerage account converted; bonds are 10 points over target](images/slide-42.png)

> **Note:** H006 Moreau Household, advisor A200. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 43. Okafor is 90% in one index fund, but with no risk profile on file Atlas cannot judge the mix

*APPENDIX · H007 OKAFOR · HOLDINGS*

![Slide 43: Okafor is 90% in one index fund, but with no risk profile on file Atlas cannot judge the mix](images/slide-43.png)

> **Note:** H007 Okafor Household, advisor A300. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (none).

### Slide 44. Brennan has half of its $612K in one energy stock and no bonds

*APPENDIX · H008 BRENNAN · HOLDINGS*

![Slide 44: Brennan has half of its $612K in one energy stock and no bonds](images/slide-44.png)

> **Note:** H008 Brennan Household, advisor A300. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 45. Varga is 94% equity against a 70% target, all in brokerage after a $1.2M transfer-in

*APPENDIX · H010 VARGA · HOLDINGS*

![Slide 45: Varga is 94% equity against a 70% target, all in brokerage after a $1.2M transfer-in](images/slide-45.png)

> **Note:** H010 Varga Household, advisor A300. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 46. Abara has 73% of its $1.1M in one industrial stock

*APPENDIX · H012 ABARA · HOLDINGS*

![Slide 46: Abara has 73% of its $1.1M in one industrial stock](images/slide-46.png)

> **Note:** H012 Abara Household, advisor A200. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

### Slide 47. Lindgren is 96% equity, with 30% in one stock and $220K of harvestable losses

*APPENDIX · H013 LINDGREN · HOLDINGS*

![Slide 47: Lindgren is 96% equity, with 30% in one stock and $220K of harvestable losses](images/slide-47.png)

> **Note:** H013 Lindgren Household, advisor A300. Source tables: fact.account_position (27 Nov) with core.dim_security asset classes; targets from core.dim_target (risk_profile).

