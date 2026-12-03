"""Single coordinator writer; immutable audit rows scoped to an audit configuration."""
import sqlite3, json
from dataclasses import asdict

class Storage:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS audits (call_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, revision TEXT NOT NULL, verdict TEXT NOT NULL CHECK(verdict IN (\'PASS\',\'REVIEW\',\'FAIL\')), result TEXT NOT NULL)')
        self.db.commit()
    def __enter__(self): return self
    def __exit__(self, *args): self.db.close()
    def lookup(self, call_id, fingerprint, revision):
        old = self.db.execute("SELECT fingerprint, revision FROM audits WHERE call_id=?", (call_id,)).fetchone()
        return None if old is None else "duplicate" if old == (fingerprint, revision) else "conflict"
    def save(self, result, fingerprint, revision):
        payload = json.dumps(asdict(result), allow_nan=False, sort_keys=True)
        with self.db:
            cursor = self.db.execute('INSERT INTO audits VALUES (?,?,?,?,?) ON CONFLICT(call_id) DO NOTHING', (result.call_id, fingerprint, revision, result.verdict.value, payload))
            if cursor.rowcount == 1: return 'stored'
            old = self.db.execute('SELECT fingerprint, revision FROM audits WHERE call_id=?', (result.call_id,)).fetchone()
            return 'duplicate' if old == (fingerprint, revision) else 'conflict'
    def counts(self):
        return dict(self.db.execute('SELECT verdict, COUNT(*) FROM audits GROUP BY verdict'))
