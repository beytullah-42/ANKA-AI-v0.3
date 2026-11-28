"""Explicit, atomic and idempotent import from legacy ANKA SQLite.

The source is opened read-only; the destination is a distinct ANKA v0.2 DB.
Every imported legacy record is preserved in a namespaced snapshot table.
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from urllib.parse import quote
from .legacy import LEGACY_DB
from .platform import data_dir
from .storage import connect

TABLES=('conversations','messages','memories','projects','tasks','project_notes','reminders','tool_logs','settings')

from contextlib import contextmanager

@contextmanager
def ro_connect(path):
    p=Path(path).resolve()
    db=sqlite3.connect('file:'+quote(str(p),safe='/')+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    try:
        yield db
    finally:
        db.close()

def source_report(source=LEGACY_DB):
    with ro_connect(source) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Kaynak veritabanı bozuk')
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing=set(TABLES)-tables
        if missing:raise ValueError('Eksik tablolar: '+', '.join(sorted(missing)))
        counts={t:db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in TABLES}
        # sqlite backup to a temporary in-memory DB yields a consistent source fingerprint.
        snapshot=sqlite3.connect(':memory:')
        db.backup(snapshot)
        dump='\n'.join(snapshot.iterdump()).encode('utf-8')
        snapshot.close()
        return {'sha256':hashlib.sha256(dump).hexdigest(),'counts':counts,'source_integrity':'ok'}

def migrate(source=LEGACY_DB,destination=None,dry_run=True):
    source=Path(source)
    dest=Path(destination) if destination is not None else data_dir()/'anka.db'
    info=source_report(source)
    if dry_run:return {'mode':'dry-run','destination':str(dest),**info}
    if source.resolve()==dest.resolve():raise ValueError('Kaynak ve hedef aynı olamaz')
    with ro_connect(source) as src, connect(dest) as out:
        out.execute('CREATE TABLE IF NOT EXISTS legacy_imports (source_fingerprint TEXT PRIMARY KEY, imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
        if out.execute('SELECT 1 FROM legacy_imports WHERE source_fingerprint=?',(info['sha256'],)).fetchone():
            return {'mode':'already-imported','destination':str(dest),**info}
        try:
            out.execute('BEGIN IMMEDIATE')
            # Store every original field (including nulls) as canonical JSON; no records are dropped.
            for table in TABLES:
                out.execute(f'''CREATE TABLE IF NOT EXISTS "legacy_{table}" (
                    source_fingerprint TEXT NOT NULL, legacy_key TEXT NOT NULL,
                    raw_json TEXT NOT NULL, PRIMARY KEY(source_fingerprint,legacy_key))''')
                for row in src.execute(f'SELECT * FROM "{table}"'):
                    obj=dict(row)
                    key=str(obj.get('id',obj.get('key')))
                    out.execute(f'INSERT INTO "legacy_{table}" VALUES(?,?,?)',
                        (info['sha256'],key,json.dumps(obj,ensure_ascii=False,default=str)))
            chat_map={}
            for r in src.execute('SELECT * FROM conversations ORDER BY id'):
                c=dict(r)
                cur=out.execute('INSERT INTO conversations(title,created_at) VALUES(?,?)',
                    (c['title'],c['created_at']))
                chat_map[c['id']]=cur.lastrowid
            # Old standalone messages get their own recovered conversation rather than being discarded.
            for r in src.execute('SELECT * FROM messages ORDER BY id'):
                m=dict(r);cid=chat_map.get(m['conversation_id'])
                if cid is None:
                    cur=out.execute('INSERT INTO conversations(title,created_at) VALUES(?,?)',('Kurtarılan eski mesajlar',m['created_at'] or ''))
                    cid=cur.lastrowid
                    chat_map[m['conversation_id']]=cid
                out.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                    (cid,m['role'],m['content'],m['created_at']))
            out.execute('INSERT INTO legacy_imports(source_fingerprint) VALUES(?)',(info['sha256'],))
            out.commit()
        except Exception:
            out.rollback()
            raise
    return {'mode':'imported','destination':str(dest),'conversations_imported':len(chat_map),**info}

def main():
    p=argparse.ArgumentParser(description='ANKA legacy güvenli veri aktarma')
    p.add_argument('--source',type=Path,default=LEGACY_DB)
    p.add_argument('--destination',type=Path,default=None)
    p.add_argument('--apply',action='store_true',help='Kaynağa dokunmadan hedefe aktar')
    args=p.parse_args()
    print(json.dumps(migrate(args.source,args.destination,not args.apply),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
