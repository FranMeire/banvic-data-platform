from datetime import datetime, timedelta
import os, zipfile, psycopg2
from airflow import DAG
from airflow.sensors.filesystem import FileSensor
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

ZIP_PATH = "/opt/airflow/data/input/banvic_data.zip"
EXTRACT_DIR = "/tmp/banvic_extracted"
TABLES = [
    "agencias", "clientes", "colaborador_agencia",
    "colaboradores", "contas", "propostas_credito", "transacoes"
]

default_args = {
    "owner": "banvic_de",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=1),
    "execution_timeout": timedelta(minutes=15),
}

def extract_zip():
    os.makedirs(EXTRACT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        zf.extractall(EXTRACT_DIR)

def validate_table(table_name):
    with open(f"{EXTRACT_DIR}/{table_name}.csv", "r", encoding="utf-8") as f:
        csv_rows = sum(1 for _ in f) - 1
    conn = psycopg2.connect(
        host=os.environ["TARGET_POSTGRES_HOST"], port=os.environ["TARGET_POSTGRES_PORT"],
        dbname=os.environ["TARGET_POSTGRES_DATABASE"], user=os.environ["TARGET_POSTGRES_USER"],
        password=os.environ["TARGET_POSTGRES_PASSWORD"]
    )
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM raw_banvic.{table_name};")
    pg_rows = cur.fetchone()[0]
    cur.close(); conn.close()
    print(f"[{table_name}] Origem CSV: {csv_rows} | Destino Postgres: {pg_rows}")
    assert csv_rows == pg_rows and pg_rows > 0, f"Divergencia em {table_name}!"

def summarize_ingestion():
    print("Todas as 7 tabelas do BanVic foram ingeridas e validadas quantitativamente com sucesso!")

with DAG(
    "banvic_elt_ingestion",
    default_args=default_args,
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["banvic", "elt", "meltano", "postgres"],
) as dag:

    unzip_task = PythonOperator(task_id="extract_banvic_zip", python_callable=extract_zip)
    summary_task = PythonOperator(task_id="summarize_ingestion", python_callable=summarize_ingestion)

    for tbl in TABLES:
        wait_task = FileSensor(
            task_id=f"wait_for_{tbl}",
            filepath=f"{EXTRACT_DIR}/{tbl}.csv",
            poke_interval=5,
            timeout=120,
        )
        ingest_task = BashOperator(
            task_id=f"ingest_{tbl}",
            bash_command=f"cd /opt/airflow/meltano && /opt/airflow/meltano_venv/bin/meltano select tap-csv {tbl} '*' && /opt/airflow/meltano_venv/bin/meltano run tap-csv target-postgres",
        )
        validate_task = PythonOperator(
            task_id=f"validate_{tbl}",
            python_callable=validate_table,
            op_args=[tbl],
        )
        unzip_task >> wait_task >> ingest_task >> validate_task >> summary_task
