FROM apache/airflow:2.9.3-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
USER airflow
RUN pip install --no-cache-dir psycopg2-binary && python -m venv /opt/airflow/meltano_venv && /opt/airflow/meltano_venv/bin/pip install --no-cache-dir meltano
COPY --chown=airflow:root meltano /opt/airflow/meltano
WORKDIR /opt/airflow/meltano
RUN /opt/airflow/meltano_venv/bin/meltano install
WORKDIR /opt/airflow
