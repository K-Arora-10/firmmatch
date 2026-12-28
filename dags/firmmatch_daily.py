"""Refresh the company records every day: extract, then transform, then load."""
from datetime import datetime, timedelta

from airflow.sdk import dag, task

from firmmatch import pipeline


@dag(
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,  # only the latest day matters, so don't re-run missed ones
    max_active_runs=1,  # runs share the same files, so never overlap
    is_paused_upon_creation=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
)
def firmmatch_daily():
    @task
    def extract():
        pipeline.run_extract()

    @task
    def transform():
        pipeline.run_transform()

    @task
    def load():
        pipeline.run_load()

    extract() >> transform() >> load()


firmmatch_daily()
