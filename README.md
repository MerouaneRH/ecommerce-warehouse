# E-commerce warehouse

A data warehouse for the orders of [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
a Brazilian marketplace: 99,441 orders from September 2016 to October 2018. Airflow replays them
month by month, Snowflake stores them, dbt models and tests them.

**Main result:** a late parcel is rated 2.27 out of 5 on average, against 4.29 on time. The score
already falls to 3.3 with one to three days of delay.

![Dashboard: review score by delay, late rate by state, sales by month](docs/images/dashboard.png)

## How it works

```mermaid
flowchart LR
    csv[Olist CSV files] --> replay[replay_month<br/>Python, DuckDB]
    replay --> load[load_month<br/>PUT and COPY INTO]
    load --> raw[(RAW)]
    raw --> dbt[dbt_build<br/>models and tests]
    dbt --> marts[(STAGING<br/>INTERMEDIATE<br/>MARTS)]
    marts --> export[CSV of totals] --> app[Streamlit]
    subgraph Airflow in Docker
        replay
        load
        dbt
    end
    subgraph Snowflake
        raw
        marts
    end
```

Olist is a fixed extract: it only gives the final state of each order. The replay rebuilds what the
shop would have sent at the end of each month. An order bought in January and delivered in February
is sent twice, first without its delivery date. This is a **simulation**, but the changes are real:
36,612 orders (37%) change over several months, so the incremental models have real updates to merge.

![Airflow: 26 monthly runs, all successful](docs/images/airflow.png)

## Model

| Table | One row per |
|---|---|
| `fct_orders` | order, updated when it changes or is reviewed (incremental, merge) |
| `fct_order_items`, `fct_payments` | item sold, payment (incremental, merge) |
| `dim_customers` | person and address period (SCD2, 96,355 versions for 96,096 people) |
| `dim_products`, `dim_sellers`, `dim_date` | product, seller, day |
| `mart_monthly_sales`, `mart_delivery_by_state`, `mart_score_by_delay`, `mart_seller_performance` | month, state, delay, seller |

![Snowflake: the eleven tables of the MARTS schema with their row counts](docs/images/snowflake.png)

After the 26 months, Snowflake gives back the totals of the source files to the cent: 112,650 items,
R$ 13,591,643.70 of products, R$ 2,251,909.54 of freight, R$ 16,008,872.12 of payments.

## Choices

| Choice | Reason |
|---|---|
| Delete and copy a month in one transaction | A month can be loaded again without duplicates, and a crash leaves the former rows |
| Months in order, one at a time | The customer versions depend on it. The loader refuses a gap, and a failed month pauses the DAG |
| SCD2 computed from the orders, not a dbt snapshot | The versions start on the real purchase dates and can be rebuilt at any time |
| One `dbt build` task, not one task per model with Cosmos | With Cosmos in watcher mode, a second try did not run every test: a failed check could turn green |
| LocalExecutor | One machine is enough: no Redis, no Celery |
| Two service users with key pairs | The loader only writes `RAW`, dbt cannot change it. Only the container that runs the tasks gets the keys |
| The same dbt project on DuckDB | Free development and CI, and a second engine to compare results with |

Comparing the two engines paid off. Snowflake computed a median on a view as if its `distinct` was
not there: 13,237 zip codes had a wrong position while every test passed. The view is now a table,
and [a test](dbt/tests/assert_zip_code_points_ignore_duplicates.sql) covers it.

## Run it without Snowflake

It needs [uv](https://docs.astral.sh/uv/). The dashboard and the tests need no data:

```bash
uv sync
uv run streamlit run dashboard/app.py
uv run pytest
```

To build the warehouse in a local DuckDB file, download the source, then replay as many months as
you want, in order:

```bash
curl -L -o olist.zip https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce
mkdir -p data && unzip olist.zip -d data/olist
uv run python -m ingestion replay reference 2016-09 2016-10
uv run python -m ingestion load-local reference 2016-09 2016-10
(cd dbt && uv run dbt build --profiles-dir .)
```

## Run it on Snowflake with Airflow

It needs a Snowflake account, Docker, and a Mac: the scripts keep the passphrases in its keychain.

1. Read the two SQL files, then run them with the Snowflake CLI:
   `snow sql --role USERADMIN -f snowflake/01_roles.sql`, then
   `snow sql --role SYSADMIN -f snowflake/02_objects.sql`.
2. Run `scripts/create_service_keys.sh`. It creates the key pairs and prints the SQL that registers
   the public keys. Run this SQL as `USERADMIN`.
3. Run `export SNOWFLAKE_ACCOUNT=<organisation>-<account>`, then check the rights with
   `scripts/check_access.sh`.
4. Start Airflow with `scripts/airflow.sh up --build --detach` and open <http://localhost:8080>.
5. Run the DAG `ecommerce_reference` once. When it is finished, switch on `ecommerce_monthly`: the
   26 months take about 25 minutes.

Stop with `scripts/airflow.sh down`. Export the totals of the dashboard with
`uv run python scripts/export_dashboard.py`.

## Limits

- The source does not date the cancellations: a cancelled order gets its final status in the month of
  its last known date.
- The score by delay is a comparison. It does not prove that the delay causes the bad score.
- An order with several sellers counts for each of them in `mart_seller_performance`.
- Airflow runs on one machine, without alerts by email. It is a portfolio project, not a production
  service.

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The totals in
`dashboard/exports` are derived from it and keep this licence. The repository holds no row per order
or per customer, and the text of the reviews is never loaded.
