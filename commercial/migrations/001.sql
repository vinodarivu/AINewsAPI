CREATE TABLE IF NOT EXISTS tenants (org TEXT PRIMARY KEY, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS records (
 org TEXT NOT NULL REFERENCES tenants(org), bucket TEXT NOT NULL, name TEXT NOT NULL,
 pos IDTYPE PRIMARY KEY, tag TEXT NOT NULL, at TEXT NOT NULL, body TEXT NOT NULL,
 UNIQUE(org,bucket,name));
CREATE INDEX IF NOT EXISTS chronology ON records(org,bucket,pos);
CREATE INDEX IF NOT EXISTS by_subject ON records(org,bucket,tag,pos);
CREATE INDEX IF NOT EXISTS aging ON records(org,bucket,at);
CREATE INDEX IF NOT EXISTS pending ON records(bucket,org,pos) WHERE bucket='outbox';
CREATE TABLE IF NOT EXISTS versions (name TEXT PRIMARY KEY);
INSERT INTO versions VALUES ('001') ON CONFLICT DO NOTHING;
