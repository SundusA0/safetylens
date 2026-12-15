PRAGMA foreign_keys=ON;
CREATE TABLE articles(pmid TEXT PRIMARY KEY, year INTEGER, title TEXT NOT NULL, abstract TEXT NOT NULL, text_hash TEXT NOT NULL, doi TEXT);
CREATE TABLE reports(pmid TEXT NOT NULL REFERENCES articles(pmid), report_id TEXT NOT NULL, version INTEGER NOT NULL, serious INTEGER CHECK(serious IN (0,1)), PRIMARY KEY(pmid,report_id,version));
CREATE INDEX reports_case_idx ON reports(report_id);
