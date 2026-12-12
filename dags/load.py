import os
import json
import pandas as pd


from datetime import datetime
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook


postgres_conn_id = 'hackathon_de_db'

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data', 'raw_files')
SQL_DIR = os.path.join(BASE_DIR, 'sql')




def run_sql_file(relative_path):
    postgres_hook = PostgresHook(postgres_conn_id)
    with open(os.path.join(SQL_DIR, relative_path), encoding='utf-8') as f:
        postgres_hook.run(f.read())




# Наполнение витрины CDM и вывод количества записей
def load_cdm_table(relative_path, table_name):
    run_sql_file(relative_path)

    postgres_hook = PostgresHook(postgres_conn_id)
    row_count = postgres_hook.get_first(
        f'SELECT count(*) FROM {table_name}')[0]

    print(f'{table_name}: {row_count} rows')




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
        schedule=None,
        start_date=datetime(2025, 1, 1),
) as dag:
    setup = PythonOperator(
        task_id='setup',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'setup/setup.sql'})



    create_telecom_network_data = PythonOperator(
        task_id='create_telecom_network_data',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_telecom_network_data.sql'})



    create_weather_archiv = PythonOperator(
        task_id='create_weather_archiv',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_weather_archiv.sql'})



    create_moex = PythonOperator(
        task_id='create_moex',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/raw_moex.sql'})



    upload_telecom_network_data = PythonOperator(
        task_id='upload_telecom_network_data',
        python_callable=load_source1,
        op_kwargs={'filename': 'source1.csv',
                   'pg_table': 'telecom_network_data',
                   'pg_schema': 'raw'})



    upload_weather_archiv = PythonOperator(
        task_id='upload_weather_archiv',
        python_callable=load_source2,
        op_kwargs={'filename': 'source2.csv',
                   'pg_table': 'weather_archiv',
                   'pg_schema': 'raw'})



    upload_moex = PythonOperator(
        task_id='upload_moex',
        python_callable=load_source3,
        op_kwargs={'filename': 'source3_raw.json',
                   'pg_table': 'moex',
                   'pg_schema': 'raw'})

    create_dds_tables = PythonOperator(
        task_id='create_dds_tables',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/DDS_all_tables_create.sql'})

    load_dim_date = PythonOperator(
        task_id='DDS_load_dim_date',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'dml/DDS_dim_date.sql'})

    load_fct_network_kpi_data = PythonOperator(
        task_id='DDS_load_fct_network_kpi_data',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'dml/DDS_fct_network_kpi_data.sql'})

    load_fct_weather_observation = PythonOperator(
        task_id='DDS_load_fct_weather_observation',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'dml/DDS_fct_weather_observation.sql'})

    load_fct_moex_index_daily = PythonOperator(
        task_id='DDS_load_fct_moex_index_daily',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'dml/DDS_fct_moex_index_daily.sql'})

        
    generate_dq_report = PythonOperator(
        task_id='generate_dq_report',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'dml/DQ_report.sql'})



    # Создание аналитических витрин CDM

    create_cdm_tower_kpi_hourly = PythonOperator(
        task_id='CDM_create_tower_kpi_hourly',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/cdm_tower_kpi_hourly.sql'})

    create_cdm_tower_kpi_daily = PythonOperator(
        task_id='CDM_create_tower_kpi_daily',
        python_callable=run_sql_file,
        op_kwargs={'relative_path': 'ddl/cdm_tower_kpi_daily.sql'})



    # Наполнение аналитических витрин CDM

    load_cdm_tower_kpi_hourly = PythonOperator(
        task_id='CDM_load_tower_kpi_hourly',
        python_callable=load_cdm_table,
        op_kwargs={
            'relative_path': 'dml/cdm_tower_kpi_hourly.sql',
            'table_name': 'cdm.tower_kpi_hourly'})

    load_cdm_tower_kpi_daily = PythonOperator(
        task_id='CDM_load_tower_kpi_daily',
        python_callable=load_cdm_table,
        op_kwargs={
            'relative_path': 'dml/cdm_tower_kpi_daily.sql',
            'table_name': 'cdm.tower_kpi_daily'})




setup >> [create_telecom_network_data, create_weather_archiv, create_moex, create_dds_tables]

create_telecom_network_data >> upload_telecom_network_data
create_weather_archiv >> upload_weather_archiv
create_moex >> upload_moex

[upload_telecom_network_data, upload_weather_archiv, upload_moex] >> load_dim_date

load_dim_date >> [load_fct_network_kpi_data, load_fct_weather_observation, load_fct_moex_index_daily]

# Отчёт о качестве после загрузки всех фактовых таблиц
[load_fct_network_kpi_data,
 load_fct_weather_observation,
 load_fct_moex_index_daily] >> generate_dq_report

# Загрузка CDM после отчёта
generate_dq_report >> create_cdm_tower_kpi_hourly

create_cdm_tower_kpi_hourly >> create_cdm_tower_kpi_daily

create_cdm_tower_kpi_daily >> [load_cdm_tower_kpi_hourly, load_cdm_tower_kpi_daily]