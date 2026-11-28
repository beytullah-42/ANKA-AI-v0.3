import tempfile
import unittest
from pathlib import Path
from anka.storage import connect,create_chat,add,messages
from anka.legacy import inspect
from anka.jarvis import status
from anka.model import answer,ModelUnavailable
from unittest.mock import patch

class CoreTests(unittest.TestCase):
    def test_legacy_readonly(self):
        report=inspect()
        self.assertEqual(report['integrity'],'ok')
        self.assertGreaterEqual(report['counts']['messages'],1)
    def test_new_chat(self):
        with tempfile.TemporaryDirectory() as d:
            with connect(Path(d)/'data.db') as db:
                cid=create_chat(db);add(db,cid,'user','merhaba')
                self.assertEqual(messages(db,cid)[0]['content'],'merhaba')
    def test_jarvis_source_available(self):self.assertTrue(status()['upstream_archive_present'])
    def test_remote_ollama_blocked(self):
        with patch.dict('os.environ',{'ANKA_OLLAMA_URL':'https://example.org'}):
            with self.assertRaises(ModelUnavailable):answer([{'role':'user','content':'hi'}])
if __name__=='__main__':unittest.main()
