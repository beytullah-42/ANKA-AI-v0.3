import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from contextlib import contextmanager

@contextmanager
def connect(path):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(str(p),timeout=15)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=15000')
    db.execute('CREATE TABLE IF NOT EXISTS conversations (id INTEGER PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, conversation_id INTEGER NOT NULL REFERENCES conversations(id), role TEXT NOT NULL CHECK(role IN ("user","assistant")), content TEXT NOT NULL, created_at TEXT NOT NULL)')
    db.commit()
    try:
        yield db
    finally:
        db.close()

def stamp():return datetime.now(timezone.utc).isoformat()
def create_chat(db):
    cur=db.execute('INSERT INTO conversations(title,created_at) VALUES(?,?)',('Yeni sohbet',stamp()))
    db.commit();return cur.lastrowid
def conversations(db):return [dict(x) for x in db.execute('SELECT * FROM conversations ORDER BY id DESC LIMIT 100')]
def messages(db,cid):return [dict(x) for x in db.execute('SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 80',(cid,))][::-1]
def add(db,cid,role,content):
    db.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',(cid,role,content,stamp()))
    db.commit()
