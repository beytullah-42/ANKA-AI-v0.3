import sqlite3
import tempfile
import unittest
from pathlib import Path
from anka.legacy import LEGACY_DB
from anka.migration import migrate,source_report
from anka.storage import connect,conversations,messages
from anka.records import collection,collection_counts

class MigrationTests(unittest.TestCase):
    def test_dry_run_does_not_create_target(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'never.db'
            result=migrate(LEGACY_DB,dest,dry_run=True)
            self.assertFalse(dest.exists())
            self.assertEqual(result['counts']['messages'],29)
    def test_import_idempotent_and_complete(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'new.db'
            result=migrate(LEGACY_DB,dest,dry_run=False)
            self.assertEqual(result['mode'],'imported')
            self.assertEqual(migrate(LEGACY_DB,dest,False)['mode'],'already-imported')
            with connect(dest) as db:
                self.assertEqual(sum(len(messages(db,c['id'])) for c in conversations(db)),29)
                for name,num in result['counts'].items():
                    self.assertEqual(db.execute(f'SELECT COUNT(*) FROM legacy_{name}').fetchone()[0],num)
                self.assertEqual(len(collection(db,'memories')),4)
                self.assertEqual(len(collection(db,'tasks')),1)
                self.assertEqual(collection_counts(db)['memories'],4)
    def test_source_is_unchanged(self):
        before=source_report()
        with tempfile.TemporaryDirectory() as d:migrate(LEGACY_DB,Path(d)/'out.db',False)
        self.assertEqual(before,source_report())
    def test_reject_same_path(self):
        with self.assertRaises(ValueError):migrate(LEGACY_DB,LEGACY_DB,False)

if __name__=='__main__':unittest.main()
