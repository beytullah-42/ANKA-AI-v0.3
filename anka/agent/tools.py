"""Tool registry and dispatcher for ANKA's native tools."""
from typing import Any, Callable
from pathlib import Path
from .permissions import SecurityPolicy, PermissionLevel
from .coding_agent import CodingAgent

class ToolRegistry:
    """Manages available tools, their permissions, and execution routing."""

    def __init__(self, policy: SecurityPolicy | None = None):
        self.policy = policy or SecurityPolicy()
        self.coding_agent = CodingAgent(self.policy)
        self._tools: dict[str, dict[str, Any]] = {}
        self._register_default_tools()

    def register(self, name: str, description: str, permission: PermissionLevel, fn: Callable[..., Any]):
        self._tools[name] = {
            "name": name,
            "description": description,
            "permission": permission.value,
            "fn": fn
        }

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "permission": t["permission"]
            }
            for t in self._tools.values()
        ]

    def execute(self, name: str, args: dict[str, Any] | None = None, confirmed: bool = False) -> dict[str, Any]:
        args = args or {}
        if name not in self._tools:
            return {"ok": False, "error": f"Bilinmeyen araç: {name}"}

        tool_meta = self._tools[name]
        allowed, level, reason = self.policy.check_tool_permission(name, args, confirmed=confirmed)
        if not allowed:
            return {
                "ok": False,
                "permission": level.value,
                "requires_confirm": level == PermissionLevel.CONFIRM_REQUIRED,
                "error": reason
            }

        try:
            result = tool_meta["fn"](**args)
            return {"ok": True, "data": result}
        except Exception as e:
            return {"ok": False, "error": f"Araç çalıştırma hatası ({name}): {e}"}

    def _register_default_tools(self):
        # 1. Code inspection
        self.register(
            name="inspect_code",
            description="Python kodunun sözdizimini (syntax) ve AST yapısını (fonksiyonlar, sınıflar, importlar) inceler.",
            permission=PermissionLevel.SAFE,
            fn=lambda code: self.coding_agent.analyze(code)
        )

        # 2. Step-by-step code explanation
        self.register(
            name="explain_code_steps",
            description="Python kodunu öğrenme amaçlı küçük, anlaşılır mantıksal bloklara böler.",
            permission=PermissionLevel.SAFE,
            fn=lambda code: self.coding_agent.breakdown(code)
        )

        # 3. Arbitrary code execution is blocked until OS isolation exists.
        self.register(
            name="run_python_snippet",
            description="Devre dışı: OS düzeyinde kod izolasyonu henüz uygulanmadı.",
            permission=PermissionLevel.BLOCKED,
            fn=lambda code, timeout_sec=5: self.coding_agent.execute_snippet(code, confirmed=True, timeout_sec=timeout_sec)
        )

        # 4. List workspace project files
        self.register(
            name="list_project_files",
            description="Proje çalışma alanındaki dosyaları güvenli bir şekilde listeler.",
            permission=PermissionLevel.SAFE,
            fn=self._list_files
        )

        # 5. Read project file
        self.register(
            name="read_project_file",
            description="Proje dizinindeki güvenli bir dosyanın içeriğini okur.",
            permission=PermissionLevel.SAFE,
            fn=self._read_file
        )

    def _list_files(self, subpath: str = ".") -> list[str]:
        ok, msg, resolved = self.policy.check_file_path(subpath)
        if not ok or not resolved or not resolved.is_dir():
            return []
        items = []
        for p in sorted(resolved.iterdir()):
            if p.name.startswith((".", "__")) or p.name in ("node_modules", "vendor_openjarvis_source.zip"):
                continue
            items.append(f"{'[Dizin] ' if p.is_dir() else '[Dosya] '}{p.name}")
        return items[:50]

    def _read_file(self, path: str, max_chars: int = 4000) -> str:
        ok, msg, resolved = self.policy.check_file_path(path)
        if not ok or not resolved or not resolved.is_file():
            raise ValueError(msg)
        return resolved.read_text(encoding="utf-8", errors="replace")[:max_chars]

# Global default registry instance
default_registry = ToolRegistry()
