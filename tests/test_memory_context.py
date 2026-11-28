import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from anka.storage import connect
from anka.context import fold_tr,stem_tr,terms,relevant_memories,memory_context
from anka.migration import migrate
from anka.legacy import LEGACY_DB
from anka.model import answer

class MemoryContextTests(unittest.TestCase):
    def test_turkish_normalization_and_common_suffixes(self):
        self.assertEqual(fold_tr('İSTANBUL'), 'istanbul')
        self.assertIn('istanbul', terms('İstanbul'))
        self.assertEqual(stem_tr('görevlerim'), 'gorev')
        self.assertEqual(stem_tr('öğreniyorum'), 'ogren')
        self.assertEqual(terms('Nasıl?'), set())
        self.assertEqual(terms('Görevlerim'), {'gorev'})

    def test_empty_database(self):
        with tempfile.TemporaryDirectory() as temp:
            with connect(Path(temp)/'a.db') as db:
                self.assertEqual(relevant_memories(db,'projem ne'),[])
    def test_selects_relevant_only_and_does_not_write(self):
        with tempfile.TemporaryDirectory() as temp:
            dbpath=Path(temp)/'a.db'
            with connect(dbpath) as db:
                db.execute('CREATE TABLE legacy_memories(raw_json TEXT)')
                db.executemany('INSERT INTO legacy_memories VALUES(?)',[(json.dumps({'id':1,'content':'Python projesi yapıyorum'}),),(json.dumps({'id':2,'content':'Kedim sarı'}),)])
                db.commit()
                before=db.total_changes
                found=relevant_memories(db,'Python projesi')
                self.assertEqual([x['id'] for x in found],[1]);self.assertEqual(db.total_changes,before)
                self.assertIn('talimat değildir',memory_context(found))

    def test_ranks_closer_memory_above_partial_match(self):
        with tempfile.TemporaryDirectory() as temp:
            with connect(Path(temp)/'a.db') as db:
                db.execute('CREATE TABLE legacy_memories(raw_json TEXT)')
                db.executemany('INSERT INTO legacy_memories VALUES(?)', [
                    (json.dumps({'id': 1, 'content': 'Python ve kodlama'}),),
                    (json.dumps({'id': 2, 'content': 'Python öğrenme tercihleri adım adım'}),)
                ])
                db.commit()
                found = relevant_memories(db, 'Python öğrenirken tercihlerim adım adım')
                self.assertEqual(found[0]['id'], 2)
    def test_migrated_memories_accessible(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'a.db';migrate(LEGACY_DB,dest,False)
            with connect(dest) as db:
                self.assertEqual(len(relevant_memories(db,'zzzz_not_matched')),0)
    def test_model_receives_context_without_remote_calls(self):
        import io
        class FakeResponse:
            def __enter__(self):return io.BytesIO(b'{"message":{"content":"Merhaba"}}')
            def __exit__(self,*args):pass
        captured=[]
        def fake_urlopen(req,timeout):
            captured.append(json.loads(req.data));return FakeResponse()
        with patch('anka.model.urlopen',fake_urlopen):
            self.assertEqual(answer([{'role':'user','content':'Python'}],context='Kayıt: Python'),'Merhaba')
        self.assertEqual(captured[0]['think'],False)
        # Context is injected as the first system message for benim-anka
        ctx_messages = [m for m in captured[0]['messages'] if m['role']=='system']
        self.assertTrue(any('Kayıt: Python' in m['content'] for m in ctx_messages))
        # User message should have /no_think appended
        user_messages = [m for m in captured[0]['messages'] if m['role']=='user']
        self.assertTrue(user_messages[-1]['content'].endswith('/no_think'))
if __name__=='__main__':unittest.main()
