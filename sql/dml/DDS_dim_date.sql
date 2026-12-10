--Диапазон дат для заполнения справочника берем из терх ичтосников: raw.moex, raw.weather_archiv, raw.telecom_network_data
--Время во всех трех источниках Московское, поэтому дата берется без сдвига часового пояса

--определяем все уникальные даты в трех источниках
WITH src_dates AS (
    SELECT NULLIF("timestamp"::text, '')::timestamp::date AS d
    FROM raw.telecom_network_data
    UNION 
    SELECT NULLIF(local_time_moscow::text, '')::timestamp::date
    FROM raw.weather_archiv
    UNION 
    SELECT NULLIF(tradedate::text, '')::timestamp::date
    FROM raw.moex
),
--определяем границы диапазона для загрузки в справочник
bounds AS (
    SELECT min(d) AS d_min, max(d) AS d_max
    FROM src_dates
    WHERE d IS NOT NULL
)
--загружаем диапазон в справочник
INSERT INTO dds.dim_date
    (date_id, year, quarter, month, day, week_of_year, day_of_week, is_weekend)
SELECT g.d::date,
       EXTRACT(year    FROM g.d)::smallint,
       EXTRACT(quarter FROM g.d)::smallint,
       EXTRACT(month   FROM g.d)::smallint,
       EXTRACT(day     FROM g.d)::smallint,
       EXTRACT(week    FROM g.d)::smallint,
       EXTRACT(isodow  FROM g.d)::smallint,
       EXTRACT(isodow  FROM g.d) IN (6, 7)
FROM bounds b
CROSS JOIN LATERAL generate_series(b.d_min, b.d_max, interval '1 day') AS g(d)
--если даты уже есть в справочнике, то такие строки просто оставляем и ничего с ними не делаем
ON CONFLICT (date_id) DO NOTHING;
