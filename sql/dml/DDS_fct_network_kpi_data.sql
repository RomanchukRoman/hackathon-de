--по условиям задачи витрина не предполагает инкрементального обновления, каждый раз выполняется полная перезагрузка
truncate table dds.fct_network_kpi_data;

--удаляем записи, попавшие на карантин при последнем обновлении витрины dds.fct_network_kpi_data
delete from dds.dq_quarantine where table_name = 'fct_network_kpi_data';

--отбираем все записи с источника raw 
WITH src AS (
    SELECT
        tower_id,
        "timestamp" AS measured_at,
        users_connected,
        download_speed,
        upload_speed,
        latency,
        COALESCE(trim(weather), '') AS weather,
        case when congestion = 0 then false 
             when congestion = 1 then true end AS congestion,
        count(*) OVER (PARTITION BY tower_id, "timestamp") AS dup_cnt
    FROM raw.telecom_network_data
),
--определяем записи не прошедшие валидацию, которые отправляем на карантин для дальнейшего ручного разбора
quarantined AS (
    INSERT INTO dds.dq_quarantine (table_name, reason, row_data)
    SELECT 
    	'fct_network_kpi_data',
    	'duplicate key (tower_id, measured_at)',       
    	to_jsonb(s)
    FROM src s
    	where s.dup_cnt > 1
    UNION all
    SELECT
    	'fct_network_kpi_data',
        'users_connected < 0',
        to_jsonb(s)
    FROM src s
    	WHERE s.users_connected < 0
    RETURNING 1
)
--Загрузка данных в целевую фактовую таблицу
INSERT INTO dds.fct_network_kpi_data
    (tower_id, measured_at, users_connected, download_speed,
     upload_speed, latency, weather, congestion)
SELECT s.tower_id,
       s.measured_at,
       s.users_connected,
       s.download_speed, 
       s.upload_speed, 
       s.latency, 
       s.weather, 
       s.congestion
FROM src s
WHERE s.dup_cnt = 1
  AND s.users_connected >= 0
