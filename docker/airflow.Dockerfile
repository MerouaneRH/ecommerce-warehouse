FROM apache/airflow:3.4.1-python3.12@sha256:b988b8debfe3aa993395fb5d276547e50c0e4dd38f53ecac457cb38586b8e3e7

USER root
RUN mkdir -p /opt/project /data/landing && chown -R airflow:0 /opt/project /data
USER airflow

# The ingestion and dbt have their own environment, with the versions of uv.lock: their
# dependencies cannot clash with those of Airflow.
WORKDIR /opt/project
COPY --chown=airflow:0 pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --group dbt --no-install-project --no-cache
COPY --chown=airflow:0 src ./src
RUN uv sync --locked --no-default-groups --group dbt --no-editable --no-cache

COPY --chown=airflow:0 dbt ./dbt
COPY --chown=airflow:0 dags /opt/airflow/dags
WORKDIR /opt/airflow
