CREATE TABLE sweep_sets (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id bigint NOT NULL REFERENCES dial_sessions(id),
    revision integer NOT NULL CHECK (revision > 0),
    direction text NOT NULL CHECK (direction IN ('up', 'down')),
    asset_note text NOT NULL,
    UNIQUE (session_id, revision)
);

CREATE TABLE sweep_readings (
    set_id bigint NOT NULL REFERENCES sweep_sets(id),
    rpm integer NOT NULL CHECK (rpm >= 0),
    angle_deg double precision NOT NULL CHECK (angle_deg BETWEEN 0 AND 330),
    source text NOT NULL CHECK (source IN ('index_pin', 'photo')),
    PRIMARY KEY (set_id, rpm)
);
CREATE INDEX sweep_sets_latest ON sweep_sets(session_id, direction, revision DESC);
