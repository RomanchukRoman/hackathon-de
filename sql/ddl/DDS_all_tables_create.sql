-- Создаем схему DDS для первого запуска
CREATE SCHEMA IF NOT EXISTS dds;

-- Создаем Календарный справочник
CREATE TABLE IF NOT EXISTS dds.dim_date (
    date_id      date PRIMARY KEY,
    year         smallint  NOT NULL,
    quarter      smallint  NOT NULL,
    month        smallint  NOT NULL,
    day          smallint  NOT NULL,
    week_of_year smallint  NOT NULL,
    day_of_week  smallint  NOT NULL,  
    is_weekend   boolean   NOT NULL,
    load_dt      timestamp NOT NULL DEFAULT now()
);

-- Данные телеметрии
CREATE TABLE IF NOT EXISTS dds.fct_network_kpi_data (
    tower_id        smallint       NOT NULL,
    measured_at     timestamp   NOT NULL,
    users_connected integer,
    download_speed  double precision,
    upload_speed    double precision,
    latency         double precision,
    weather         varchar(50),
    congestion      boolean,
    load_dt         timestamp     NOT NULL DEFAULT now(),
    measured_date   date GENERATED ALWAYS AS (measured_at::date) STORED NULL,
    PRIMARY KEY (tower_id, measured_at),
    CONSTRAINT fct_network_kpi_data_date_fkey FOREIGN KEY (measured_date) REFERENCES dds.dim_date(date_id)
);

-- Поневные данные погоды
CREATE TABLE IF NOT EXISTS dds.fct_weather_observation (
    city                varchar(100) NOT NULL,
    observed_at         timestamp  NOT NULL,
    temperature         numeric(5,1),
    pressure_station    numeric(6,1),
    pressure_sea        numeric(6,1),
    humidity            numeric(5,1),
    wind_direction      varchar(100),
    wind_speed          numeric(5,1),
    cloud_cover         varchar(100),
    visibility_km       numeric(5,1),
    dew_point           numeric(5,1),
    precipitation_mm    numeric(6,1),
    precipitation_hours numeric(4,1),
    snow_depth_cm       numeric(5,1),
    weather_text        varchar(255),
    load_dt             timestamp    NOT NULL DEFAULT now(),
    observed_date date GENERATED ALWAYS AS (observed_at::date) STORED NULL,
    PRIMARY KEY (city, observed_at),
    CONSTRAINT fct_weather_observation_date_fkey FOREIGN KEY (observed_date) REFERENCES dds.dim_date(date_id)
);

-- Индекс MOEX по дням
CREATE TABLE IF NOT EXISTS dds.fct_moex_index_daily (
    boardid        varchar(16)   NOT NULL, --код площадки
    secid          varchar(50)   NOT NULL, --код инструмента
    trade_date     date          NOT NULL REFERENCES dds.dim_date (date_id), --торговый день за который имеем значения на источнике
    shortname      varchar(200), --Короткое название индекса
    open_level     numeric(18,4), -- Значение индекса на открытие торгов
    close_level    numeric(18,4), -- Значение индекса на закрытии
    high_level     numeric(18,4), -- максимальное значение индекса за день
    low_level      numeric(18,4), -- минимальное значение индекса за день
    value          numeric(24,2), -- Л=Объем торгов за день в денежном выражении
    capitalization numeric(24,2), -- суммарная рыночная капитализация бумаг, входящих в индекс на дату расчета
    currencyid     varchar(10), -- Код валюты
    load_dt        timestamp     NOT NULL DEFAULT now(), --дата загрузки данных в витрину
    PRIMARY KEY (boardid, secid, trade_date)
);

--Таблица для записей не прошедших валидацию для загрузки в DDS для последующего разбора
CREATE TABLE IF NOT EXISTS dds.dq_quarantine (
	quarantine_id   serial      NOT NULL primary key,
	table_name      text        NOT NULL,
	reason          text        NOT NULL,
	row_data        jsonb       NOT NULL,
	load_dt         timestamp   NOT NULL DEFAULT now()
	);

-- Типизация ошибок для карантина
ALTER TABLE dds.dq_quarantine
ADD COLUMN IF NOT EXISTS error_type VARCHAR(50);

-- Отчёт о качестве данных
CREATE TABLE IF NOT EXISTS dds.dq_report (
    report_id       SERIAL      PRIMARY KEY,
    report_dt       TIMESTAMP   NOT NULL DEFAULT now(),
    table_name      TEXT        NOT NULL,
    total_records   INT         NOT NULL,
    passed_records  INT         NOT NULL,
    failed_records  INT         NOT NULL,
    error_type      TEXT,
    error_count     INT
);