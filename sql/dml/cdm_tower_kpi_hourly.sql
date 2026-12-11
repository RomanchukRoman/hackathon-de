BEGIN;

-- Очищаем витрину перед повторной загрузкой
DELETE FROM cdm.tower_kpi_hourly;

-- Заполняем витрину показателями сети и погоды
INSERT INTO cdm.tower_kpi_hourly (
    tower_id,
    measured_at,
    measured_date,
    users_connected,
    download_speed,
    upload_speed,
    latency,
    congestion,
    weather_observed_at,
    temperature,
    humidity,
    wind_speed,
    precipitation_mm
)
SELECT
    k.tower_id,
    k.measured_at,
    k.measured_date,
    k.users_connected,
    k.download_speed,
    k.upload_speed,
    k.latency,
    k.congestion,
    w.observed_at,
    w.temperature,
    w.humidity,
    w.wind_speed,
    w.precipitation_mm
FROM dds.fct_network_kpi_data AS k
LEFT JOIN LATERAL (
    SELECT *
    FROM dds.fct_weather_observation
    WHERE city = 'Москва'
        AND observed_at <= k.measured_at
    ORDER BY observed_at DESC
    LIMIT 1
) AS w ON TRUE;

COMMIT;