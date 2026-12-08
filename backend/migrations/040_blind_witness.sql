CREATE TABLE blind_cards (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    analysis_id bigint NOT NULL UNIQUE REFERENCES dial_analyses(id),
    witness_id bigint NOT NULL REFERENCES users(id),
    state text NOT NULL DEFAULT 'issued' CHECK (state IN ('issued', 'failed', 'passed')),
    decided_at timestamptz,
    CHECK ((state = 'issued') = (decided_at IS NULL))
);

CREATE TABLE witness_points (
    card_id bigint NOT NULL REFERENCES blind_cards(id),
    rpm integer NOT NULL CHECK (rpm > 0),
    expected_up double precision NOT NULL,
    expected_down double precision NOT NULL,
    observed_up double precision,
    observed_down double precision,
    PRIMARY KEY (card_id, rpm),
    CHECK ((observed_up IS NULL) = (observed_down IS NULL))
);
