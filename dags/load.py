import requests
import pandas as pd
import json

from datetime import datetime
from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

from config import S1_URL, S2_URL, S3_URL

postgres_conn_id = 'hackathon_de_db'



def download_source1(filename):
    url = S1_URL
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with open(filename, 'wb') as f:
        f.write(response.content)



def download_source2(filename):
    url = S2_URL
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with open(filename, 'wb') as f:
        f.write(response.content)



def download_source3(filename):
    url = S3_URL
    response = requests.get(url, timeout=60, verify=False)
    response.raise_for_status()
    with open(filename, 'wb') as f:
        f.write(response.content)



def upload_increment_to_raw(filename, pg_table, pg_schema):
    postgres_hook = PostgresHook(postgres_conn_id)


    last_ts = postgres_hook.get_first(
        f'SELECT max("timestamp") FROM {pg_schema}.{pg_table}')[0]


    df = pd.read_csv(filename, encoding='utf-8-sig', parse_dates=['timestamp'])


    if last_ts is not None:
        df = df[df['timestamp'] > last_ts]


    if df.empty:
        print('No new rows')
        return


    engine = postgres_hook.get_sqlalchemy_engine()
    row_count = df.to_sql(pg_table, engine, schema=pg_schema, if_exists='append', index=False)



def upload_increment_source2_to_raw(filename, pg_table, pg_schema):
    postgres_hook = PostgresHook(postgres_conn_id)


    last_ts = postgres_hook.get_first(
        f'SELECT max(local_time_moscow) FROM {pg_schema}.{pg_table}')[0]


    df = pd.read_csv(filename, skiprows=6, sep=';', index_col=False)


    df.columns = [c.lower() for c in df.columns]
    df = df.rename(columns={'local time in moscow': 'local_time_moscow', "e'": 'e_prime'})
    df['local_time_moscow'] = pd.to_datetime(df['local_time_moscow'], format='%d.%m.%Y %H:%M')


    if last_ts is not None:
        df = df[df['local_time_moscow'] > last_ts]


    if df.empty:
        print('No new rows')
        return


    engine = postgres_hook.get_sqlalchemy_engine()
    row_count = df.to_sql(pg_table, engine, schema=pg_schema, if_exists='append', index=False)



def upload_increment_source3_to_raw(filename, pg_table, pg_schema):
    postgres_hook = PostgresHook(postgres_conn_id)



    last_date = postgres_hook.get_first(
        f'SELECT max(tradedate) FROM {pg_schema}.{pg_table}')[0]



    with open(filename, encoding='utf-8') as f:
        history = json.load(f)['history']
    df = pd.DataFrame(history['data'], columns=history['columns'])



    df.columns = [c.lower() for c in df.columns]
    for col in ['tradedate', 'trade_session_date', 'recalc_date']:
        df[col] = pd.to_datetime(df[col])



    if last_date is not None:
        df = df[df['tradedate'] > pd.Timestamp(last_date)]



    if df.empty:
        print('No new rows')
        return



    engine = postgres_hook.get_sqlalchemy_engine()
    row_count = df.to_sql(pg_table, engine, schema=pg_schema, if_exists='append', index=False)



with DAG(
        'load_raw',
        catchup=False,
        schedule_interval='0 0 * * *',
        start_date=datetime(2025, 1, 1),
) as dag:
    download_source1 = PythonOperator(
        task_id='download_source1',
        python_callable=download_source1,
        op_kwargs={'filename': 'source1.csv'})


    upload_source1 = PythonOperator(
        task_id='upload_source1',
        python_callable=upload_increment_to_raw,
        op_kwargs={'filename': 'source1.csv',
                   'pg_table': 'source1',
                   'pg_schema': 'raw'})


    download_source2 = PythonOperator(
        task_id='download_source2',
        python_callable=download_source2,
        op_kwargs={'filename': 'source2.csv'})


    upload_source2 = PythonOperator(
        task_id='upload_source2',
        python_callable=upload_increment_source2_to_raw,
        op_kwargs={'filename': 'source2.csv',
                   'pg_table': 'source2',
                   'pg_schema': 'raw'})


    download_source3 = PythonOperator(
        task_id='download_source3',
        python_callable=download_source3,
        op_kwargs={'filename': 'source3.json'})


    upload_source3 = PythonOperator(
        task_id='upload_source3',
        python_callable=upload_increment_source3_to_raw,
        op_kwargs={'filename': 'source3.json',
                   'pg_table': 'source3',
                   'pg_schema': 'raw'})


(
    download_source1 >> upload_source1
)
(
    download_source2 >> upload_source2
)
(
    download_source3 >> upload_source3
)

#[upload_source1, upload_source2, upload_source3] >> update_next_layer    НА БУДУЩЕЕ