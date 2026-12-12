--по условиям задачи витрина не предполагает инкрементального обновления, каждый раз выполняется полная перезагрузка
TRUNCATE dds.fct_moex_index_daily;

--удаляем записи, попавшие на карантин при последнем обновлении витрины dds.fct_moex_index_daily
DELETE FROM dds.dq_quarantine WHERE table_name = 'fct_moex_index_daily';

WITH src AS (
    SELECT
        boardid,
        secid,
        tradedate AS trade_date,
        shortname,
        round("open"::numeric, 4)  AS open_level,
        round("close"::numeric, 4) AS close_level,
        round(high::numeric, 4)    AS high_level,
        round(low::numeric, 4)     AS low_level,
        round(value::numeric, 2)          AS value,
        round(capitalization::numeric, 2) AS capitalization,
        currencyid,
        ROW_NUMBER() OVER (PARTITION BY boardid, secid, tradedate ORDER BY tradedate) AS rn
    FROM raw.moex
),
---определяем записи, которые не проходят логическую валидацию и записываем их в карантин
failed AS (
    SELECT s.boardid, s.secid, s.trade_date, s.rn, c.error_type, c.reason, to_jsonb(s) AS row_data
    FROM src s
    CROSS JOIN LATERAL (VALUES
        ('INVALID_RANGE', 'open_level <= 0',               s.open_level  <= 0),
        ('INVALID_RANGE', 'close_level <= 0',              s.close_level <= 0),
        ('INVALID_RANGE', 'high_level <= 0',               s.high_level  <= 0),
        ('INVALID_RANGE', 'low_level <= 0',                s.low_level   <= 0),
        ('INVALID_RANGE', 'high_level < low_level',        s.high_level < s.low_level),
        ('INVALID_RANGE', 'high_level < open or close',    s.high_level < GREATEST(s.open_level, s.close_level)),
        ('INVALID_RANGE', 'low_level > open or close',     s.low_level  > LEAST(s.open_level, s.close_level)),
        ('INVALID_RANGE', 'value < 0',                     s.value < 0),
        ('INVALID_RANGE', 'capitalization < 0',            s.capitalization < 0),
        ('DUPLICATE',     'duplicate key (boardid, secid, trade_date)', s.rn > 1),
        ('STALE_DATA',    'trade_date out of 2025-01 range', s.trade_date < '2025-01-01'::date OR s.trade_date >= '2025-02-01'::date),
        ('NULL_VALUE',    'boardid is NULL',               s.boardid IS NULL),
        ('NULL_VALUE',    'secid is NULL',                 s.secid IS NULL),
        ('NULL_VALUE',    'trade_date is NULL',            s.trade_date IS NULL),
        ('NULL_VALUE',    'open_level is NULL',            s.open_level IS NULL),
        ('NULL_VALUE',    'close_level is NULL',           s.close_level IS NULL)
    ) AS c(error_type, reason, is_bad)
    WHERE c.is_bad
),
---записи не прошедшие логическую проверку записываем в карантин для дальнейшего ручного рассмотрения и корректировки
quarantined AS (
    INSERT INTO dds.dq_quarantine (table_name, error_type, reason, row_data)
    SELECT 'fct_moex_index_daily', error_type, reason, row_data FROM failed
    RETURNING 1
)
INSERT INTO dds.fct_moex_index_daily (
    boardid, secid, trade_date, shortname,
    open_level, close_level, high_level, low_level,
    value, capitalization, currencyid
)
SELECT s.boardid, s.secid, s.trade_date, s.shortname,
       s.open_level, s.close_level, s.high_level, s.low_level,
       s.value, s.capitalization, s.currencyid
FROM src s
WHERE s.rn = 1                                 
  AND s.boardid IS NOT NULL                   
  AND s.secid IS NOT NULL
  AND s.trade_date IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM failed f
      WHERE f.boardid = s.boardid
        AND f.secid = s.secid
        AND f.trade_date = s.trade_date
        AND f.rn = s.rn                        
  )
  AND s.trade_date >= '2025-01-01'::date
  AND s.trade_date < '2025-02-01'::date;