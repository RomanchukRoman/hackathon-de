-- Формируем отчёт о качестве данных
-- Каждый запуск добавляет новые записи 
WITH totals AS (
    SELECT 'fct_network_kpi_data' AS table_name,
           COUNT(*) AS total_records
    FROM raw.telecom_network_data
    UNION ALL
    SELECT 'fct_weather_observation',
           COUNT(*)
    FROM raw.weather_archiv
    UNION ALL
    SELECT 'fct_moex_index_daily',
           COUNT(*)
    FROM raw.moex
),
errors AS (
    SELECT table_name, error_type, COUNT(*) AS cnt
    FROM dds.dq_quarantine
    GROUP BY table_name, error_type
),
totals_with_errors AS (
    SELECT
        t.table_name,
        t.total_records,
        COALESCE(e.error_count, 0) AS failed_records,
        t.total_records - COALESCE(e.error_count, 0) AS passed_records
    FROM totals t
    LEFT JOIN (
        SELECT table_name, SUM(cnt) AS error_count
        FROM errors GROUP BY table_name
    ) e ON t.table_name = e.table_name
)
INSERT INTO dds.dq_report
    (table_name, total_records, passed_records, failed_records, error_type, error_count)
SELECT
    t.table_name,
    t.total_records,
    t.passed_records,
    t.failed_records,
    e.error_type,
    e.cnt AS error_count
FROM totals_with_errors t
LEFT JOIN errors e ON t.table_name = e.table_name;