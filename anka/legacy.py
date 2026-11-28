"""Legacy database is never modified by this adapter."""
import sqlite3
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parent.parent
LEGACY_DB=ROOT/'legacy_backups'/'anka_memory.db'
def inspect():
    uri='file:'+quote(str(LEGACY_DB.resolve()),safe='/')+'?mode=ro'
    db=sqlite3.connect(uri,uri=True)
    try:
        status=db.execute('PRAGMA integrity_check').fetchone()[0]
        counts={n:db.execute('SELECT COUNT(*) FROM "'+n+'"').fetchone()[0] for (n,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    finally:
        db.close()
    return {'integrity':status,'counts':counts}
