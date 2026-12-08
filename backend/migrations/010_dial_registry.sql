CREATE TABLE dial_instruments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    accession text NOT NULL UNIQUE,
    label text NOT NULL,
    top_rpm integer NOT NULL CHECK (top_rpm BETWEEN 20 AND 2000),
    sweep_deg double precision NOT NULL CHECK (sweep_deg BETWEEN 20 AND 330),
    allowed_hysteresis_deg double precision NOT NULL CHECK (allowed_hysteresis_deg BETWEEN 0.5 AND 20)
);

CREATE TABLE dial_sessions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dial_id bigint NOT NULL UNIQUE REFERENCES dial_instruments(id),
    assembler_id bigint NOT NULL REFERENCES users(id),
    revision integer NOT NULL DEFAULT 0 CHECK (revision >= 0),
    state text NOT NULL DEFAULT 'bench' CHECK (state IN ('bench', 'released'))
);
