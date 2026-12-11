-- Анализ динамики производительности сети
-- Расчёт скользящего среднего за три дня
-- Источник: дневная аналитическая витрина

WITH daily AS (
    SELECT
        measured_date,
        AVG(avg_download_speed) AS download_speed,
        AVG(avg_upload_speed) AS upload_speed
    FROM cdm.tower_kpi_daily
    WHERE measurements_count = 24
    GROUP BY measured_date
    HAVING COUNT(DISTINCT tower_id) = 5
)

SELECT
    measured_date,
    ROUND(download_speed::NUMERIC, 2) AS avg_download_speed,
    ROUND(upload_speed::NUMERIC, 2) AS avg_upload_speed,

    CASE
        WHEN ROW_NUMBER() OVER (ORDER BY measured_date) >= 3
        THEN ROUND(
            AVG(download_speed) OVER (
                ORDER BY measured_date
                ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
            )::NUMERIC, 2
        )
    END AS download_ma,

    CASE
        WHEN ROW_NUMBER() OVER (ORDER BY measured_date) >= 3
        THEN ROUND(
            AVG(upload_speed) OVER (
                ORDER BY measured_date
                ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
            )::NUMERIC, 2
        )
    END AS upload_ma

FROM daily
ORDER BY measured_date;