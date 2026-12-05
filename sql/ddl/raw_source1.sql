CREATE TABLE IF NOT EXISTS raw.source1 (
    "timestamp"       timestamp        NOT NULL,
    tower_id          smallint         NOT NULL,
    users_connected   integer,
    download_speed    double precision,
    upload_speed      double precision,
    latency           double precision,
    weather           varchar(50),
    congestion        smallint,
    loaded_at        timestamptz      NOT NULL DEFAULT now()
);