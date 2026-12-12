-- Создание аналитического слоя
CREATE SCHEMA IF NOT EXISTS cdm;

-- Витрина дневных показателей сети и индекса Мосбиржи
CREATE TABLE IF NOT EXISTS cdm.tower_kpi_daily (
    tower_id SMALLINT,
    measured_date DATE,
    avg_users_connected NUMERIC,
    avg_download_speed DOUBLE PRECISION,
    avg_upload_speed DOUBLE PRECISION,
    avg_latency DOUBLE PRECISION,
    congestion_count BIGINT,
    congestion_rate NUMERIC,
    measurements_count BIGINT,
    moex_close_level NUMERIC,
    PRIMARY KEY (tower_id, measured_date)
);