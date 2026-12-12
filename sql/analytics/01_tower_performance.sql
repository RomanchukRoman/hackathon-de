-- Сравнение производительности базовых станций
-- Источник: часовая аналитическая витрина

SELECT
    tower_id,
    COUNT(*) AS measurements_count,
    ROUND(AVG(download_speed)::NUMERIC, 2) AS avg_download_speed,
    ROUND(AVG(upload_speed)::NUMERIC, 2) AS avg_upload_speed,
    ROUND(AVG(latency)::NUMERIC, 2) AS avg_latency,
    COUNT(*) FILTER (WHERE congestion) AS congestion_count,
    ROUND(AVG(congestion::INTEGER) * 100, 2) AS congestion_rate
FROM cdm.tower_kpi_hourly
GROUP BY tower_id
ORDER BY tower_id;