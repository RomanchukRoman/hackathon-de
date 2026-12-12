--по условиям задачи витрина не предполагает инкрементального обновления, каждый раз выполняется полная перезагрузка
TRUNCATE dds.fct_weather_observation;

--удаляем записи, попавшие на карантин при последнем обновлении витрины dds.fct_weather_observation
DELETE FROM dds.dq_quarantine WHERE table_name = 'fct_weather_observation';

WITH src AS (
    SELECT
        'Москва' AS city, --Константа, т.к. на источнике в raw.weather_archiv данные только по Москве
        local_time_moscow                              AS observed_at,
        round(t::numeric, 1) 				    	   AS temperature,
        round(po::numeric, 1)		                   AS pressure_station,
        round(p::numeric, 1)			               AS pressure_sea,
        u                                              AS humidity,
        dd                                             AS wind_direction,
        ff                                             AS wind_speed,
        n                                              AS cloud_cover,
        round(vv::numeric, 1)                          AS visibility_km,
        round(td::numeric, 1)                          AS dew_point,
        ---No precipitation = 'Осадков нет' -> заменяем на 0
        ---Trace of precipitation = 'Следы осадков' -> заменяем на NULL
        CASE WHEN rrr = 'No precipitation' THEN 0
             when rrr = 'Trace of precipitation' then null 
        else round(rrr::numeric, 1)  
        	END 									   AS precipitation_mm,
        tr		              AS precipitation_hours,
        ---значения "less than 0.5" и "Snow cover, not continuous." заменяем на NULL, т.к. это и не отсутствие снега, но и точное значение сказать не возможно
        CASE WHEN sss ~ '^[0-9]+(\.[0-9]+)?$' THEN round(sss::numeric, 1) END AS snow_depth_cm,
        ww                    AS weather_text,
        ROW_NUMBER() OVER (PARTITION BY local_time_moscow ORDER BY local_time_moscow) AS rn
    FROM raw.weather_archiv
),
---определяем записи, которые не проходят логическую валидацию и записываем их в карантин
failed AS (
    SELECT s.observed_at, s.rn,                 -- ← rn тоже протаскиваем
           c.error_type, c.reason, to_jsonb(s) AS row_data
    FROM src s
    CROSS JOIN LATERAL (VALUES
        ('INVALID_RANGE', 'humidity not in 0..100',     s.humidity < 0 OR s.humidity > 100),
        ('INVALID_RANGE', 'wind_speed < 0',             s.wind_speed < 0),
        ('INVALID_RANGE', 'visibility_km < 0',          s.visibility_km < 0),
        ('INVALID_RANGE', 'precipitation_mm < 0',       s.precipitation_mm < 0),
        ('INVALID_RANGE', 'precipitation_hours <= 0',   s.precipitation_hours <= 0),
        ('INVALID_RANGE', 'snow_depth_cm < 0',          s.snow_depth_cm < 0),
        ('INVALID_RANGE', 'temperature not in -60..50', s.temperature < -60 OR s.temperature > 50),
        ('DUPLICATE',     'duplicate key (city, observed_at)', s.rn > 1),
        ('STALE_DATA',    'observed_at out of 2025-01 range',
                          s.observed_at < '2025-01-01'::timestamp OR s.observed_at >= '2025-02-01'::timestamp),
        ('NULL_VALUE',    'observed_at is NULL',        s.observed_at IS NULL),
        ('NULL_VALUE',    'temperature is NULL',        s.temperature IS NULL),
        ('NULL_VALUE',    'humidity is NULL',           s.humidity IS NULL),
        ('NULL_VALUE',    'wind_speed is NULL',         s.wind_speed IS NULL)
    ) AS c(error_type, reason, is_bad)
    WHERE c.is_bad
),    
---записи не прошедшие логическую проверку записываем в карантин для дальнейшего ручного рассмотрения и корректировки                                         
quarantined AS (
    INSERT INTO dds.dq_quarantine (table_name, error_type, reason, row_data)   
    SELECT 'fct_weather_observation', error_type, reason, row_data FROM failed
    RETURNING 1
)

INSERT INTO dds.fct_weather_observation (
    city, observed_at, temperature, pressure_station, pressure_sea,
    humidity, wind_direction, wind_speed, cloud_cover, visibility_km,
    dew_point, precipitation_mm, precipitation_hours, snow_depth_cm, weather_text
)
SELECT s.city, s.observed_at, s.temperature, s.pressure_station, s.pressure_sea,
       s.humidity, s.wind_direction, s.wind_speed, s.cloud_cover, s.visibility_km,
       s.dew_point, s.precipitation_mm, s.precipitation_hours, s.snow_depth_cm, s.weather_text
FROM src s
WHERE s.rn = 1
  AND s.observed_at IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM failed f
      WHERE f.observed_at = s.observed_at
        AND f.rn = s.rn
  )
  AND s.observed_at >= '2025-01-01'::timestamp
  AND s.observed_at < '2025-02-01'::timestamp;

