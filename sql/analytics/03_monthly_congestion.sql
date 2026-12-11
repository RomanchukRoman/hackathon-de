-- Анализ перегрузок базовых станций за месяц
-- Источник: дневная аналитическая витрина
-- Сортировка по количеству измерений с перегрузкой

SELECT
    tower_id,
    SUM(measurements_count) AS measurements_count,
    SUM(congestion_count) AS congestion_count,
    ROUND(
        SUM(congestion_count) * 100.0
        / NULLIF(SUM(measurements_count), 0),
        2
    ) AS congestion_rate
FROM cdm.tower_kpi_daily
GROUP BY tower_id
ORDER BY congestion_count DESC, tower_id;