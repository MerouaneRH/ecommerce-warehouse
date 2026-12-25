"""Two DAGs: the monthly pipeline, and the reference tables to load once before it.

The work is done by the ingestion program and by dbt, in their own Python environment. Airflow
decides when and in which order they run, and tries again after a failure.
"""

import os
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, CronDataIntervalTimetable

PROJECT = "/opt/project"
INGESTION = f"{PROJECT}/.venv/bin/python -m ingestion"
MONTH = "{{ data_interval_start.strftime('%Y-%m') }}"
DEFAULTS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "execution_timeout": timedelta(minutes=15),
}

with DAG(
    dag_id="ecommerce_reference",
    description="Products, sellers, zip codes and category names. Run it once, by hand.",
    schedule=None,
    max_active_runs=1,
    default_args=DEFAULTS,
    tags=["ecommerce"],
):
    replay_reference = BashOperator(
        task_id="replay_reference", bash_command=f"{INGESTION} replay reference"
    )
    load_reference = BashOperator(
        task_id="load_reference", bash_command=f"{INGESTION} load reference"
    )
    replay_reference >> load_reference

with DAG(
    dag_id="ecommerce_monthly",
    description="Replay one month of orders, load it into Snowflake, then build and test with dbt.",
    # One run per month: the run of January covers January, whatever the day it really runs.
    schedule=CronDataIntervalTimetable("0 0 1 * *", timezone="UTC"),
    start_date=datetime.strptime(os.environ["FIRST_MONTH"], "%Y-%m"),
    end_date=datetime.strptime(os.environ["LAST_MONTH"], "%Y-%m"),
    catchup=True,
    # The months must go through in order, one at a time. A failed month pauses the DAG: repair it,
    # clear it, then switch the DAG on again. The loader also refuses a month that skips another.
    max_active_runs=1,
    max_consecutive_failed_dag_runs=1,
    default_args=DEFAULTS,
    tags=["ecommerce"],
):
    replay_month = BashOperator(task_id="replay_month", bash_command=f"{INGESTION} replay {MONTH}")
    load_month = BashOperator(task_id="load_month", bash_command=f"{INGESTION} load {MONTH}")
    # One command for every model and test, the same at each try. Cosmos showed one task per model,
    # but a second try did not run every test: a failed check could turn green.
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{PROJECT}/.venv/bin/dbt build --profiles-dir . --target snowflake",
        cwd=f"{PROJECT}/dbt",
        retries=1,
    )
    replay_month >> load_month >> dbt_build
