import os
import json
import pandas as pd


from datetime import datetime
from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook


postgres_conn_id = 'hackathon_de_db'

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data', 'raw_files')
SQL_DIR = os.path.join(BASE_DIR, 'sql')




def run_sql_file(relative_path):
    postgres_hook = PostgresHook(postgres_conn_id)
    with open(os.path.join(SQL_DIR, relative_path), encoding='utf-8') as f:
        postgres_hook.run(f.read())




def upload_static_to_raw(df, pg_table, pg_schema):
    postgres_hook = PostgresHook(postgres_conn_id)

    row_count = postgres_hook.get_first(
        f'SELECT count(*) FROM {pg_schema}.{pg_table}')[0]

    if row_count > 0:
        print('Table is not empty, skip')
        return

    engine = postgres_hook.get_sqlalchemy_engine()
    df.to_sql(pg_table, engine, schema=pg_schema, if_exists='append', index=False)




def load_source1(filename, pg_table, pg_schema):
    df = pd.read_csv(os.path.join(DATA_DIR, filename), encoding='utf-8', parse_dates=['timestamp'])
    upload_static_to_raw(df, pg_table, pg_schema)




def load_source2(filename, pg_table, pg_schema):
    df = pd.read_csv(os.path.join(DATA_DIR, filename), skiprows=6, sep=';', index_col=False)

    df.columns = [c.lower() for c in df.columns]
    df = df.rename(columns={'local time in moscow': 'local_time_moscow', "e'": 'e_prime'})
    df['local_time_moscow'] = pd.to_datetime(df['local_time_moscow'], format='%d.%m.%Y %H:%M')

    upload_static_to_raw(df, pg_table, pg_schema)




def load_source3(filename, pg_table, pg_schema):
    with open(os.path.join(DATA_DIR, filename), encoding='utf-8') as f:
        payload = json.load(f)

    pages = payload if isinstance(payload, list) else [payload]
    columns, rows = None, []
    for page in pages:
        history = page['history']
        columns = history['columns']
        rows.extend(history['data'])

    df = pd.DataFrame(rows, columns=columns)
    df.columns = [c.lower() for c in df.columns]
    for col in ['tradedate', 'trade_session_date', 'recalc_date']:
        df[col] = pd.to_datetime(df[col])

    upload_static_to_raw(df, pg_table, pg_schema)




with DAG(
        'load_raw',
        catchup=False,
        schedule_interval=None,
        start_date=datetime(2025, 1, 1),
) as dag:
    setup = PythonOperator(
        task_id='setup',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'setup/setup.sql'})



    create_source1 = PythonOperator(
        task_id='create_source1',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_source1.sql'})



    create_source2 = PythonOperator(
        task_id='create_source2',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_source2.sql'})



    create_source3 = PythonOperator(
        task_id='create_source3',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_source3.sql'})



    upload_source1 = PythonOperator(
        task_id='upload_source1',
        python_callable=load_source1,
        op_kwargs={'filename': 'source1.csv',
                   'pg_table': 'source1',
                   'pg_schema': 'raw'})



    upload_source2 = PythonOperator(
        task_id='upload_source2',
        python_callable=load_source2,
        op_kwargs={'filename': 'source2.csv',
                   'pg_table': 'source2',
                   'pg_schema': 'raw'})



    upload_source3 = PythonOperator(
        task_id='upload_source3',
        python_callable=load_source3,
        op_kwargs={'filename': 'source3_raw.json',
                   'pg_table': 'source3',
                   'pg_schema': 'raw'})



setup >> [create_source1, create_source2, create_source3]

create_source1 >> upload_source1
create_source2 >> upload_source2
create_source3 >> upload_source3


#[upload_source1, upload_source2, upload_source3] >> update_next_layer    НА БУДУЩЕЕ