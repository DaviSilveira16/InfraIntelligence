BEGIN IMMEDIATE;
CREATE TABLE observations(
 id INTEGER PRIMARY KEY,
 run INTEGER NOT NULL REFERENCES runs,
 captured TEXT NOT NULL,
 passengers INTEGER NOT NULL CHECK(passengers BETWEEN 1 AND 10000),
 p95_seconds INTEGER NOT NULL CHECK(p95_seconds BETWEEN 0 AND 86400),
 origin TEXT NOT NULL CHECK(origin='synthetic/1'),
 UNIQUE(run,captured)
);
PRAGMA user_version=4;
COMMIT;
