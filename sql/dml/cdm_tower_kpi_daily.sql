BEGIN;

-- Очищаем витрину перед повторной загрузкой
DELETE FROM cdm.tower_kpi_daily;

-- Рассчитываем среднесуточные показатели каждой вышки
WITH daily_kpi AS (
    SELECT
        tower_id,
        measured_date,
        AVG(users_connected) AS avg_users_connected,
        AVG(download_speed) AS avg_download_speed,
        AVG(upload_speed) AS avg_upload_speed,
        AVG(latency) AS avg_latency,
        COUNT(*) FILTER (WHERE congestion) AS congestion_count,
        AVG(congestion::INTEGER) * 100 AS congestion_rate,
        COUNT(*) AS measurements_count
    FROM dds.fct_network_kpi_data
    GROUP BY tower_id, measured_date
)

-- Заполняем витрину и добавляем индекс Мосбиржи
INSERT INTO cdm.tower_kpi_daily (
    tower_id,
    measured_date,
    avg_users_connected,
    avg_download_speed,
    avg_upload_speed,
    avg_latency,
    congestion_count,
    congestion_rate,
    measurements_count,
    moex_close_level
)
SELECT
    k.tower_id,
    k.measured_date,
    k.avg_users_connected,
    k.avg_download_speed,
    k.avg_upload_speed,
    k.avg_latency,
    k.congestion_count,
    k.congestion_rate,
    k.measurements_count,
    m.close_level
FROM daily_kpi AS k
LEFT JOIN dds.fct_moex_index_daily AS m
    ON k.measured_date = m.trade_date
    AND m.secid = 'IMOEX'
    AND m.boardid = 'SNDX';

COMMIT;