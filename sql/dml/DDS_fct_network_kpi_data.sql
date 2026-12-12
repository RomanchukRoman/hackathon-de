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
        ROW_NUMBER() OVER (PARTITION BY tower_id, "timestamp" ORDER BY "timestamp") AS rn
    FROM raw.telecom_network_data
),
--определяем записи не прошедшие валидацию, которые отправляем на карантин для дальнейшего ручного разбора
quarantined AS (
    INSERT INTO dds.dq_quarantine (table_name, error_type, reason, row_data)
    -- по дубликатам оставляем первую запись (rn=1), остальные в карантин
    SELECT 
        'fct_network_kpi_data',
        'DUPLICATE',
        'duplicate key (tower_id, measured_at)',       
        to_jsonb(s)
    FROM src s
    WHERE s.rn > 1
    UNION ALL
    -- Отрицательное число пользователей
    SELECT
        'fct_network_kpi_data',
        'INVALID_RANGE',
        'users_connected < 0',
        to_jsonb(s)
    FROM src s
    WHERE s.users_connected < 0
    UNION ALL
    -- проверка на дату (только январь 2025)
    SELECT
        'fct_network_kpi_data',
        'STALE_DATA',
        'measured_at out of 2025-01 range',
        to_jsonb(s)
    FROM src s
    WHERE s.measured_at < '2025-01-01'::timestamp
       OR s.measured_at >= '2025-02-01'::timestamp
    UNION ALL
    -- проверка на полноту (NULL в любом поле)
    SELECT
        'fct_network_kpi_data',
        'NULL_VALUE',
        'has NULL in key fields',
        to_jsonb(s)
    FROM src s
    WHERE s.tower_id IS NULL
       OR s.measured_at IS NULL
       OR s.users_connected IS NULL
       OR s.download_speed IS NULL
       OR s.upload_speed IS NULL
       OR s.latency IS NULL
    UNION ALL
    -- проверка скорости загрузки
    SELECT
        'fct_network_kpi_data',
        'INVALID_RANGE',
        'download_speed <= 0',
        to_jsonb(s)
    FROM src s
    WHERE s.download_speed <= 0
    UNION ALL
    -- проверка скорости отдачи
    SELECT
        'fct_network_kpi_data',
        'INVALID_RANGE',
        'upload_speed <= 0',
        to_jsonb(s)
    FROM src s
    WHERE s.upload_speed <= 0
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
WHERE s.rn = 1                                 
  AND s.users_connected >= 0                     
  AND s.tower_id IS NOT NULL                      
  AND s.measured_at IS NOT NULL                  
  AND s.users_connected IS NOT NULL              
  AND s.download_speed IS NOT NULL                
  AND s.upload_speed IS NOT NULL                  
  AND s.latency IS NOT NULL                      
  AND s.download_speed > 0                        
  AND s.upload_speed > 0                          
  AND s.measured_at >= '2025-01-01'::timestamp   
  AND s.measured_at < '2025-02-01'::timestamp;    
