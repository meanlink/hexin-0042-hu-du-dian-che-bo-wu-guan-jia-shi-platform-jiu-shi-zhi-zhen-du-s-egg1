-- Immutable gallery issuance tied to the exact blind card that passed.
-- The scale sheet is always read back from this snapshot; a later fit retry or
-- interruption must never rewrite an already issued scale or the card values.
ALTER TABLE blind_cards ADD COLUMN scale_snapshot jsonb;
ALTER TABLE blind_cards ADD COLUMN issued_at timestamptz;

-- A passed card is the single issuance record for its session's scale.
CREATE INDEX blind_cards_passed_issue
    ON blind_cards(analysis_id) WHERE state = 'passed';
