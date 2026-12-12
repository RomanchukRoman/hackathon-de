-- Создание аналитического слоя
CREATE SCHEMA IF NOT EXISTS cdm;

-- Витрина часовых показателей сети и погоды
CREATE TABLE IF NOT EXISTS cdm.tower_kpi_hourly (
    tower_id SMALLINT,
    measured_at TIMESTAMP,
    measured_date DATE,
    users_connected INTEGER,
    download_speed DOUBLE PRECISION,
    upload_speed DOUBLE PRECISION,
    latency DOUBLE PRECISION,
    congestion BOOLEAN,
    weather_observed_at TIMESTAMP,
    temperature NUMERIC,
    humidity NUMERIC,
    wind_speed NUMERIC,
    precipitation_mm NUMERIC,
    PRIMARY KEY (tower_id, measured_at)
);