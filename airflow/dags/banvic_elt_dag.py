from datetime import datetime, timedelta
import os, zipfile, psycopg2
from airflow import DAG
from airflow.sensors.filesystem import FileSensor
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

ZIP_PATH = "/opt/airflow/data/input/banvic_data.zip"
EXTRACT_DIR = "/tmp/banvic_extracted"
TABLES = ["agencias","clientes","colaborador_agencia","colaboradores","contas","propostas_credito","transacoes"]
default_args = {"owner": "banvic_de", "depends_on_past": False, "retries": 3, "retry_delay": timedelta(minutes=1)}

def extract_zip():
    os.makedirs(EXTRACT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        zf.extractall(EXTRACT_DIR)

def validate_pg():
    conn = psycopg2.connect(
        host=os.environ["TARGET_POSTGRES_HOST"], port=os.environ["TARGET_POSTGRES_PORT"],
        dbname=os.environ["TARGET_POSTGRES_DATABASE"], user=os.environ["TARGET_POSTGRES_USER"],
        password=os.environ["TARGET_POSTGRES_PASSWORD"]
    )
    cur = conn.cursor()
    for t in TABLES:
        with open(f"{EXTRACT_DIR}/{t}.csv", "r", encoding="utf-8") as f:
            csv_rows = sum(1 for _ in f) - 1
        cur.execute(f"SELECT COUNT(*) FROM raw_banvic.{t};")
        pg_rows = cur.fetchone()[0]
        print(f"Tabela {t}: CSV={csv_rows} | Postgres={pg_rows}")
        assert csv_rows == pg_rows and pg_rows > 0, f"Divergencia em {t}!"
    cur.close(); conn.close()

with DAG("banvic_elt_ingestion", default_args=default_args, schedule="@daily", start_date=datetime(2026,1,1), catchup=False, tags=["banvic","elt"]) as dag:
    t1 = FileSensor(task_id="wait_for_banvic_zip", filepath=ZIP_PATH, poke_interval=5, timeout=120)
    t2 = PythonOperator(task_id="unzip_banvic_data", python_callable=extract_zip)
    t3 = BashOperator(task_id="run_meltano_elt", bash_command="cd /opt/airflow/meltano && /opt/airflow/meltano_venv/bin/meltano run tap-csv target-postgres")
    t4 = PythonOperator(task_id="validate_postgres_tables", python_callable=validate_pg)
    t1 >> t2 >> t3 >> t4
