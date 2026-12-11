-- Корреляция внешних и сетевых показателей
-- Расчёт коэффициентов корреляции Пирсона
-- Источники: часовая и дневная аналитические витрины

-- Дневные показатели сети и IMOEX
WITH daily AS (
    SELECT
        measured_date,
        AVG(avg_users_connected) AS users_connected,
        AVG(avg_download_speed) AS download_speed,
        AVG(avg_upload_speed) AS upload_speed,
        AVG(avg_latency) AS latency,
        AVG(congestion_rate) AS congestion_rate,
        MAX(moex_close_level) AS moex_close_level
    FROM cdm.tower_kpi_daily
    WHERE measurements_count = 24
    GROUP BY measured_date
    HAVING COUNT(DISTINCT tower_id) = 5
),

-- Часовые показатели сети и погоды
hourly AS (
    SELECT
        measured_at,
        weather_observed_at,
        AVG(users_connected) AS users_connected,
        AVG(download_speed) AS download_speed,
        AVG(upload_speed) AS upload_speed,
        AVG(latency) AS latency,
        AVG(congestion::INTEGER) * 100 AS congestion_rate,
        AVG(temperature) AS temperature,
        AVG(humidity) AS humidity,
        AVG(wind_speed) AS wind_speed
    FROM cdm.tower_kpi_hourly
    WHERE measured_date IN (
        SELECT measured_date FROM daily
    )
    AND weather_observed_at IS NOT NULL
    GROUP BY measured_at, weather_observed_at
    HAVING COUNT(DISTINCT tower_id) = 5
),

-- Агрегирование по уникальным погодным наблюдениям
weather AS (
    SELECT
        weather_observed_at,
        AVG(users_connected) AS users_connected,
        AVG(download_speed) AS download_speed,
        AVG(upload_speed) AS upload_speed,
        AVG(latency) AS latency,
        AVG(congestion_rate) AS congestion_rate,
        AVG(temperature) AS temperature,
        AVG(humidity) AS humidity,
        AVG(wind_speed) AS wind_speed
    FROM hourly
    GROUP BY weather_observed_at
),

-- Подготавливаем внешние и сетевые показатели
external_data AS (
    SELECT
        'Weather' AS source,
        external_metric,
        external_value,
        users_connected,
        download_speed,
        upload_speed,
        latency,
        congestion_rate
    FROM weather
    CROSS JOIN LATERAL (
        VALUES
            ('temperature', temperature),
            ('humidity', humidity),
            ('wind_speed', wind_speed)
    ) AS w(external_metric, external_value)

    UNION ALL

    SELECT
        'IMOEX' AS source,
        'moex_close_level' AS external_metric,
        moex_close_level AS external_value,
        users_connected,
        download_speed,
        upload_speed,
        latency,
        congestion_rate
    FROM daily
    WHERE moex_close_level IS NOT NULL
)

-- Рассчитываем коэффициенты корреляции
SELECT
    source,
    network_metric,
    external_metric,
    ROUND(
        CORR(network_value, external_value)::NUMERIC,
        4
    ) AS correlation,
    COUNT(*) AS observations_count
FROM external_data
CROSS JOIN LATERAL (
    VALUES
        ('users_connected', users_connected),
        ('download_speed', download_speed),
        ('upload_speed', upload_speed),
        ('latency', latency),
        ('congestion_rate', congestion_rate)
) AS n(network_metric, network_value)
WHERE network_value IS NOT NULL
    AND external_value IS NOT NULL
GROUP BY
    source,
    network_metric,
    external_metric
ORDER BY
    source,
    network_metric,
    external_metric;