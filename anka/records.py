"""Read imported legacy records without mutating them."""
import json

COLLECTIONS={'memories','projects','tasks','reminders'}
def collection(db,name):
    if name not in COLLECTIONS:raise ValueError('Tanımsız koleksiyon')
    exists=db.execute('SELECT name FROM sqlite_master WHERE type="table" AND name=?',(f'legacy_{name}',)).fetchone()
    if not exists:return []
    rows=db.execute(f'SELECT raw_json FROM "legacy_{name}" ORDER BY rowid DESC LIMIT 200').fetchall()
    return [json.loads(r[0]) for r in rows]

def collection_counts(db):
    counts = {}
    for name in COLLECTIONS:
        exists = db.execute(
            'SELECT 1 FROM sqlite_master WHERE type="table" AND name=?',
            (f'legacy_{name}',)
        ).fetchone()
        counts[name] = db.execute(f'SELECT COUNT(*) FROM "legacy_{name}"').fetchone()[0] if exists else 0
    return counts
