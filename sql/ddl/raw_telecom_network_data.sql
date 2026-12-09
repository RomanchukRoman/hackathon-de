CREATE TABLE IF NOT EXISTS raw.telecom_network_data (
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