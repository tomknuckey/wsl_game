CREATE TABLE IF NOT EXISTS poc_users (
    subject TEXT PRIMARY KEY,
    email TEXT NOT NULL DEFAULT '',
    display_name TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS poc_teams (
    team_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_subject TEXT NOT NULL UNIQUE
        REFERENCES poc_users(subject) ON DELETE CASCADE,
    team_name TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS poc_transfer_rules (
    rule_id TEXT PRIMARY KEY,
    max_transfers_per_team INTEGER NOT NULL CHECK (
        max_transfers_per_team > 0
    )
);

INSERT INTO poc_transfer_rules (rule_id, max_transfers_per_team)
VALUES ('poc-rule', 1)
ON CONFLICT (rule_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS poc_transfers (
    transfer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL
        REFERENCES poc_teams(team_id) ON DELETE CASCADE,
    player_out_id TEXT NOT NULL,
    player_in_id TEXT NOT NULL,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (player_out_id <> player_in_id)
);

CREATE INDEX IF NOT EXISTS poc_transfers_team_id_idx
ON poc_transfers(team_id);
