CREATE TABLE dial_analyses (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id bigint NOT NULL REFERENCES dial_sessions(id),
    revision integer NOT NULL,
    job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
    state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued', 'usable', 'needs_adjustment')),
    peak_hysteresis_deg double precision CHECK (peak_hysteresis_deg >= 0),
    max_rmse_deg double precision CHECK (max_rmse_deg >= 0),
    issue text,
    UNIQUE (session_id, revision)
);

CREATE TABLE fitted_steps (
    analysis_id bigint NOT NULL REFERENCES dial_analyses(id),
    direction text NOT NULL CHECK (direction IN ('up', 'down')),
    rpm integer NOT NULL CHECK (rpm >= 0),
    source_deg double precision NOT NULL CHECK (source_deg BETWEEN 0 AND 330),
    fitted_deg double precision NOT NULL CHECK (fitted_deg BETWEEN 0 AND 330),
    PRIMARY KEY (analysis_id, direction, rpm)
);
