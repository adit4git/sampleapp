# Atlas data pipeline: a sample night, from raw data to opportunities

This walkthrough follows three made-up households and four accounts through one nightly run. It shows the data at each layer and which tool does the work at each step, ending with what an advisor sees through the MCP tools. All names, ids and numbers are illustrative.

![One nightly run](images/nightly-run.png)

**Tools at a glance**

| Tool | Role |
|---|---|
| DataStage | Extracts and cleans source data |
| HDFS | Stores the files |
| Iceberg | Turns the files into versioned tables |
| Hive metastore | Lists the tables |
| Spark | Does the heavy computing |
| dbt | Holds the SQL that defines each layer, plus its tests |
| Impala | Answers fast queries |
| Airflow | Runs every step in order (Oozie could run the Hadoop steps instead) |

---

## 0. The sample book

| Household | Accounts | Total | What we expect to find |
|---|---|---:|---|
| **H001 Whitaker** | A101 brokerage, taxable · A102 IRA | $1,340,000 | Idle cash to put to work; one concentrated stock, with a lot missing its cost basis |
| **H002 Varga** | A201 brokerage, taxable | $1,350,000 | Lots of cash, but almost all of it committed to a home purchase, so no opportunity |
| **H003 Okafor** | A301 advisory, moderate model | $1,450,000 | Drifted away from the CIO model targets |

Policy values in force:

| Policy | Value | Version |
|---|---:|---|
| Minimum excess cash for an opportunity | $100,000 | v3 |
| Concentration line (single issuer as a share of household assets) | 20% | v2 |
| Drift band (asset class vs model target) | 5 percentage points | v1 |

---

## 1. Sources (around 9:00 pm): DataStage extracts

**Tool:** DataStage jobs read the systems of record and write extract files. Airflow's first task, `wait_for_sources`, waits until every feed reports it is complete for 28 Dec.

Positions feed (books and records):

| account | symbol | qty | price | market_value |
|---|---|---:|---:|---:|
| A101 | NVTK | 2,000 | 190.00 | 380,000 |
| A101 | USEQ-ETF | 1,100 | 200.00 | 220,000 |
| A101 | MUNI-FUND | 15,000 | 10.00 | 150,000 |
| A101 | CASH | | | 300,000 |
| A102 | CORE-BOND | 18,000 | 10.00 | 180,000 |
| A102 | INTL-ETF | 1,500 | 60.00 | 90,000 |
| A102 | CASH | | | 20,000 |
| A102 | CORE-BOND | 18,000 | 10.00 | 180,000 |
| A201 | USEQ-ETF | 3,000 | 200.00 | 600,000 |
| A201 | BOND-LADDER | | | 250,000 |
| A201 | CASH | | | 500,000 |
| A301 | USEQ-ETF · INTL-ETF · CORE-BOND · CASH | | | 900,000 · 100,000 · 400,000 · 50,000 |

*Note the A102 CORE-BOND row appears twice. That's a real-world duplicate from the feed, and we'll see it caught.*

Other feeds:
- **Client master:** H001 liquidity need $80,000 and moderate risk profile. H002 liquidity need $104,000. H003 is in the moderate model, with a liquidity need of $30,000.
- **Cash commitments:** H002 has $400,000 earmarked for a home purchase.
- **Tax lots for NVTK:** lot 1 is 1,000 shares bought in 2015 for $60,000. Lot 2 is 1,000 shares transferred in during 2022, **with no cost basis**.
- **CIO research (the research team's verified allocation table):**

  | Model | Asset class | Target | Range |
  |---|---|---:|---|
  | Moderate | US equity | 45% | 40–50% |
  | Moderate | International equity | 15% | 10–20% |
  | Moderate | Fixed income | 35% | 30–40% |
  | Moderate | Cash | 5% | 0–10% |

  Each row carries its doc id and page.

---

## 2. Raw (about 9:30 pm): landed unchanged

**Tools:** DataStage writes the extracts as **Iceberg tables** on **HDFS**, registered in the **Hive metastore**. Nothing is changed or fixed at this layer.

```
hdfs:///warehouse/raw.db/positions/
    data/load_date=2026-12-28/00000-a1.parquet      ← the rows above
    metadata/v118.metadata.json                     ← Iceberg's record of this version
Hive metastore:  raw.positions → hdfs:///warehouse/raw.db/positions (format: iceberg)
```

Raw keeps every load. If a source sends bad data, we can always see exactly what arrived and when.

---

## 3. Core (about 10:00 pm): cleaned and linked

**Tool:** DataStage conform jobs (quality stages).

What happens:
- Codes are standardized: account types, registration types and security ids.
- Accounts are linked to households:

  | account | household | registration | taxable |
  |---|---|---|---|
  | A101 | H001 | individual | yes |
  | A102 | H001 | IRA | no |
  | A201 | H002 | joint | yes |
  | A301 | H003 | individual (advisory) | yes |

- **The duplicate A102 CORE-BOND row is removed.** The quality stage's rule is one position per account, security and day; the dropped row is logged.
- Securities get classifications from the security master: NVTK → US equity, single stock; USEQ-ETF → US equity, diversified fund; and so on.

---

## 4. Fact (about 10:30 pm): one row per thing per day

**Tools:** **dbt** models, executed on **Spark**. Airflow task: `dbt_run_fact_feature`.

`models/fact/fact_position_daily.sql`

```sql
select
  p.as_of_date,
  a.household_id,
  p.account_id,
  p.security_id,
  s.asset_class,
  s.is_diversified_fund,
  p.market_value,
  {{ fact_id('position', 'p.account_id', 'p.security_id', 'p.as_of_date') }} as fact_id
from {{ ref('core_positions') }} p
join {{ ref('core_account') }}  a using (account_id)
join {{ ref('core_security') }} s using (security_id)
where p.as_of_date = '{{ var("run_date") }}'
```

Output for H001:

| account | security | asset_class | market_value | fact_id |
|---|---|---|---:|---|
| A101 | NVTK | us_equity | 380,000 | F-POS-A101-NVTK-20261228 |
| A101 | USEQ-ETF | us_equity | 220,000 | F-POS-A101-USEQ-20261228 |
| A101 | MUNI-FUND | fixed_income | 150,000 | F-POS-A101-MUNI-20261228 |
| A101 | CASH | cash | 300,000 | F-POS-A101-CASH-20261228 |
| A102 | CORE-BOND | fixed_income | 180,000 | F-POS-A102-BOND-20261228 |
| A102 | INTL-ETF | intl_equity | 90,000 | F-POS-A102-INTL-20261228 |
| A102 | CASH | cash | 20,000 | F-POS-A102-CASH-20261228 |

Lot facts (`fact_lot`) for NVTK:

| lot | qty | cost_basis | market_value | unrealized_gain | basis_status |
|---|---:|---:|---:|---:|---|
| L1 | 1,000 | 60,000 | 190,000 | 130,000 | known |
| L2 | 1,000 | — | 190,000 | — | **missing** |

---

## 5. Feature (about 10:45 pm): metrics from the metric registry

**Tools:** dbt on Spark. Each metric's formula comes from the governed metric registry, so the same definition is used everywhere.

**Excess cash** = cash balance − committed cash − required reserve, floored at zero.

| Household | Cash balance | Committed | Reserve | Excess cash |
|---|---:|---:|---:|---:|
| H001 | 320,000 | 0 | 80,000 | **240,000** |
| H002 | 500,000 | 400,000 | 104,000 | **0** (would be −4,000) |
| H003 | 50,000 | 0 | 30,000 | **20,000** |

**Top single-issuer exposure.** Diversified funds are excluded, since an ETF isn't one company.

| Household | Largest single issuer | Value | Share of household |
|---|---|---:|---:|
| H001 | NVTK | 380,000 | **28.4%** |
| H002 | none (only funds and a bond ladder) | — | **0%** |
| H003 | none | — | **0%** |

**Drift against the CIO moderate model** (H003 only). This uses the verified allocation rows from the research team.

| Asset class | Actual | Target | Drift | Outside the 5-point band? |
|---|---:|---:|---:|---|
| US equity | 62.1% | 45% | **+17.1** | yes |
| International equity | 6.9% | 15% | **−8.1** | yes |
| Fixed income | 27.6% | 35% | −7.4 | yes |
| Cash | 3.4% | 5% | −1.6 | no |

The `household_metrics` output carries a `fact_id` on every value, plus the inputs it used. For example, H001's excess cash cites F-POS-A101-CASH, F-POS-A102-CASH, the commitment fact and the reserve policy v3.

---

## 6. Gold (about 11:00 pm): opportunities, tests and the snapshot tag

**Tools:** dbt on Spark builds gold. **dbt tests** and a reconciliation step check it. **Iceberg** tags the snapshot.

`models/gold/household_opportunity.sql` (simplified)

```sql
select household_id, 'cash_to_work' as opportunity,
       cash_excess >= {{ policy('min_excess_cash') }} as is_open,
       cash_excess as size_usd,
       'min_excess_cash@v3' as rule_version
from {{ ref('household_metrics') }}
union all
select household_id, 'concentration',
       top_issuer_share > {{ policy('concentration_line') }},
       top_issuer_value, 'concentration_line@v2'
from {{ ref('household_metrics') }}
union all
select household_id, 'rebalance_to_model',
       max_abs_drift > {{ policy('drift_band') }},
       max_abs_drift, 'drift_band@v1'
from {{ ref('household_metrics') }}
where model_id is not null
```

Result:

| Household | Opportunity | Open? | Size | Rule | Conditions |
|---|---|---|---|---|---|
| H001 | cash_to_work | **yes** | $240,000 | min_excess_cash@v3 | — |
| H001 | concentration | **yes** | $380,000 (28.4%) | concentration_line@v2 | `missing_cost_basis` (lot L2) → tax impact needs review |
| H002 | cash_to_work | no | $0 | min_excess_cash@v3 | cash committed to home purchase |
| H002 | concentration | no | 0% | concentration_line@v2 | — |
| H003 | cash_to_work | no | $20,000 | min_excess_cash@v3 | — |
| H003 | rebalance_to_model | **yes** | 17.1 points | drift_band@v1 | — |

**Tests (Airflow task `dbt_test + reconcile`):**

| Test | Result |
|---|---|
| `unique(account_id, security_id, as_of_date)` on fact_position_daily | pass (the duplicate was removed in core) |
| `not_null(household_id)` on every gold table | pass |
| Every household in core appears in gold | pass, 3 of 3 |
| Excess cash is never negative | pass (H002 floored at 0) |
| Reconciliation: positions total vs the books-of-record control total | pass: $4,140,000 vs $4,140,000 |
| Allocation table present for every model in use | pass (moderate) |
| Lots with missing basis | **warn** (1 lot). Doesn't fail the run; flagged on the opportunity |

The reconciliation query runs on **Impala**, because it's a fast read:

```sql
select sum(market_value) from fact.fact_position_daily
where as_of_date = '2026-12-28';                 -- 4,140,000
```

All tests passed, so Airflow tags the snapshot:

```sql
ALTER TABLE gold.household_opportunity CREATE TAG `S-20261228`;
-- (the same tag goes on every gold table)
```

---

## 7. Serving store (about 11:30 pm): load and switch

**Tools:** Spark reads the tagged gold snapshot and loads the serving store. A pointer is then switched, all at once.

**Option A, MongoDB:** one document per household, in a collection for this snapshot.

```json
{
  "_id": "H001", "snapshot_id": "S-20261228", "as_of": "2026-12-28",
  "advisor_id": "ADV-07",
  "metrics": {
    "cash_excess": {"value": 240000, "fact_id": "F-H001-cash_excess", "rule": "min_excess_cash@v3"},
    "top_issuer_share": {"value": 0.284, "issuer": "NVTK", "fact_id": "F-H001-top_issuer"}
  },
  "opportunities": [
    {"type": "cash_to_work", "open": true, "size_usd": 240000},
    {"type": "concentration", "open": true, "size_usd": 380000,
     "conditions": ["missing_cost_basis"]}
  ]
}
```

Then the pointer document changes from `S-20261227` to `S-20261228`.

**Option B, Oracle:** rows in a schema for this snapshot.

```
ATLAS_S20261228.HOUSEHOLD_OPPORTUNITY
H001  CASH_TO_WORK   Y  240000  MIN_EXCESS_CASH@V3
H001  CONCENTRATION  Y  380000  CONCENTRATION_LINE@V2  MISSING_COST_BASIS
H003  REBALANCE      Y  17.1    DRIFT_BAND@V1
```

Then the synonyms are repointed to `ATLAS_S20261228`.

The last Airflow task, `testlab_smoke`, runs a few Test lab scenarios against the new snapshot to confirm the tools return what the scenarios expect.

---

## 8. Next morning: what the advisor sees

The advisor asks: *"Which of my clients have more than $100K of idle cash?"*

The agent calls **`book.screen_book`** through the MCP gateway. The gateway checks that ADV-07 is entitled to H001, H002 and H003.

```json
{
  "tool": "book.screen_book", "snapshot_id": "S-20261228", "as_of": "2026-12-28", "status": "ok",
  "criteria": [{"field": "cash_excess_uncommitted", "op": ">=", "value": 100000}],
  "households_screened": 3,
  "facts": [{"household_id": "H001", "name": "cash_excess_uncommitted", "value": 240000,
             "fact_id": "F-H001-cash_excess", "as_of": "2026-12-28"}]
}
```

Atlas answers:

> **One client qualifies: Whitaker, with $240,000 of uncommitted cash** (as of 28 Dec), after an $80,000 reserve for planned spending. Varga holds $500,000 in cash, but $400,000 is committed to a home purchase, so there's nothing idle to invest.

If the advisor asks what the CIO says about cash, the agent calls `cio-research.get_current_view("cash")`. The passage comes back with its doc id, page and publish date, and the answer cites it.

If the advisor opens Whitaker's concentration opportunity, the answer says the tax impact **needs review**, because one NVTK lot has no cost basis. Atlas doesn't guess the gain.

---

## 9. When something goes wrong

**Bad night (29 Dec): the positions feed arrives half-empty.**

1. The reconciliation test fails: $2,010,000 against a control total of $4,140,000.
2. Airflow stops the run. No snapshot tag, no load, no switch.
3. The serving store stays on **S-20261228**, and the tools return `status: "stale"` with `as_of: 2026-12-28`. The advisor sees "data as of 28 Dec".
4. An alert goes to the data team. Once the feed is resent, they rerun from `datastage_ingest`.

**Replay: "what did Atlas tell this advisor on 28 Dec?"** The trace records `snapshot_id = S-20261228` and the fact ids. Iceberg time travel returns exactly that data:

```sql
select * from gold.household_opportunity VERSION AS OF 'S-20261228'
where household_id = 'H001';
```

---

## 10. The Airflow DAG

```python
with DAG("atlas_nightly", schedule="0 21 * * 1-5", catchup=False,
         default_args={"retries": 2, "retry_delay": timedelta(minutes=10)}) as dag:
    wait      = ExternalTaskSensor(task_id="wait_for_sources", ...)        # all feeds complete
    ingest    = DataStageRunJob(task_id="datastage_ingest", job="atlas_raw_load")
    conform   = DataStageRunJob(task_id="datastage_conform", job="atlas_core_conform")
    fact      = BashOperator(task_id="dbt_run_fact_feature",
                             bash_command="dbt run --select fact feature --target spark")
    gold      = BashOperator(task_id="dbt_run_gold", bash_command="dbt run --select gold --target spark")
    tests     = BashOperator(task_id="dbt_test_and_reconcile",
                             bash_command="dbt test --select gold && python reconcile.py --engine impala")
    tag       = SparkSqlOperator(task_id="iceberg_tag_snapshot", sql="tag_snapshot.sql")
    load      = SparkSubmitOperator(task_id="load_serving_store", application="load_serving.py")
    switch    = PythonOperator(task_id="switch_pointer", python_callable=switch_snapshot)
    smoke     = PythonOperator(task_id="testlab_smoke", python_callable=run_smoke_scenarios)

    wait >> ingest >> conform >> fact >> gold >> tests >> tag >> load >> switch >> smoke
```

`DataStageRunJob` stands for whatever operator or command your platform uses to start DataStage jobs. If the firm keeps **Oozie** for cluster jobs, the dbt and Spark steps can be an Oozie workflow, and Airflow starts it and waits for it to finish.

---

## 11. Who owns which step

| Step | Tool | Owner |
|---|---|---|
| Sources, raw, core | DataStage, HDFS, Iceberg, Hive metastore | Data platform team |
| Fact, feature, gold, tests | dbt on Spark, Impala for checks | Atlas data team (analytics engineers) |
| Metric definitions and policy values | Metric registry, rules store | Data steward, business owner, compliance |
| CIO allocation table | Research team pipeline | CIO research team |
| Load and switch the serving store | Spark, MongoDB or Oracle | Atlas engineering |
| Orchestration and alerts | Airflow (or Oozie for cluster jobs) | Data platform plus Atlas engineering |
| MCP tools | client-data, book, analytics and others | Atlas engineering |
