-- Анализ средней нагрузки на сеть по часам суток
-- Источник: часовая аналитическая витрина
-- Учитываются только полные дни наблюдений

WITH complete_days AS (
    SELECT measured_date
    FROM cdm.tower_kpi_daily
    WHERE measurements_count = 24
    GROUP BY measured_date
    HAVING COUNT(DISTINCT tower_id) = 5
)

SELECT
    EXTRACT(HOUR FROM measured_at)::INTEGER AS hour,
    COUNT(*) AS measurements_count,
    ROUND(AVG(users_connected), 2) AS avg_users_connected
FROM cdm.tower_kpi_hourly
WHERE measured_date IN (
    SELECT measured_date
    FROM complete_days
)
GROUP BY hour
ORDER BY hour;