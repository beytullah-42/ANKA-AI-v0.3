import tempfile
import unittest
from pathlib import Path
from anka.agent import SecurityPolicy, PermissionLevel, CodingAgent, ToolRegistry, default_registry
from anka.jarvis import status as jarvis_status

class AgentAndToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tmp_dir.name).resolve()
        (self.workspace / "test.py").write_text("print('merhaba')", encoding="utf-8")
        (self.workspace / ".env").write_text("SECRET=123", encoding="utf-8")
        self.policy = SecurityPolicy(workspace_root=self.workspace)
        self.agent = CodingAgent(self.policy)
        self.registry = ToolRegistry(self.policy)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_security_policy_path_traversal(self):
        ok, msg, p = self.policy.check_file_path("../outside.txt")
        self.assertFalse(ok)
        self.assertIn("izin verilen çalışma alanının dışındadır", msg)

    def test_security_policy_forbidden_files(self):
        ok, msg, p = self.policy.check_file_path(".env")
        self.assertFalse(ok)
        self.assertIn("Hassas dosyalara erişim engellendi", msg)

    def test_tool_permission_levels(self):
        # Safe tools
        ok, level, _ = self.policy.check_tool_permission("inspect_code")
        self.assertTrue(ok)
        self.assertEqual(level, PermissionLevel.SAFE)

        # Arbitrary code remains blocked even when the UI sends confirmation.
        ok, level, reason = self.policy.check_tool_permission("run_python_snippet", confirmed=True)
        self.assertFalse(ok)
        self.assertEqual(level, PermissionLevel.BLOCKED)
        self.assertIn("izolasyon", reason)

    def test_coding_agent_analyze_valid(self):
        code = (
            "import os\n"
            "def selam(isim):\n"
            "    return f'Merhaba {isim}'\n"
            "class Asistan:\n"
            "    pass\n"
        )
        res = self.agent.analyze(code)
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["functions"]), 1)
        self.assertEqual(res["functions"][0]["name"], "selam")
        self.assertEqual(len(res["classes"]), 1)
        self.assertIn("os", res["imports"])

    def test_coding_agent_analyze_syntax_error(self):
        code = "def hatali(:\n    pass"
        res = self.agent.analyze(code)
        self.assertFalse(res["valid"])
        self.assertIn("Sözdizimi Hatası", res["error"])

    def test_coding_agent_breakdown(self):
        code = (
            "import math\n"
            "def kare(x):\n"
            "    return x * x\n"
            "sonuc = kare(5)\n"
        )
        res = self.agent.breakdown(code)
        self.assertTrue(res["valid"])
        self.assertGreaterEqual(res["step_count"], 3)
        self.assertEqual(res["steps"][0]["title"], "Modül ve Kütüphane Yükleme")

    def test_coding_agent_execution_is_disabled_even_when_confirmed(self):
        marker = self.workspace / "must_not_be_created.txt"
        code = f"from pathlib import Path; Path({str(marker)!r}).write_text('executed')"
        res = self.agent.execute_snippet(code, confirmed=True)
        self.assertFalse(res["ok"])
        self.assertFalse(res.get("requires_confirm"))
        self.assertEqual(res["permission"], PermissionLevel.BLOCKED.value)
        self.assertFalse(marker.exists())

    def test_tool_registry_execution(self):
        res = self.registry.execute("inspect_code", {"code": "x = 42"})
        self.assertTrue(res["ok"])
        self.assertTrue(res["data"]["valid"])

        # Unconfirmed dangerous tool
        res = self.registry.execute("run_python_snippet", {"code": "print('test')"}, confirmed=False)
        self.assertFalse(res["ok"])
        self.assertFalse(res.get("requires_confirm"))
        self.assertEqual(res["permission"], PermissionLevel.BLOCKED.value)

    def test_jarvis_status(self):
        st = jarvis_status()
        self.assertFalse(st["openjarvis_integration_enabled"])
        self.assertTrue(st["native_tools_enabled"])
        self.assertFalse(st["code_execution_enabled"])
        self.assertEqual(st["native_agent_engine"], "anka_static_tools")
        self.assertIn("coding_agent", st["active_agents"])
        self.assertTrue(st["upstream_archive_present"])

if __name__ == "__main__":
    unittest.main()
