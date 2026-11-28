"""Tool permission levels and security policy for ANKA's native tools."""
from enum import Enum
from pathlib import Path
import re

class PermissionLevel(str, Enum):
    SAFE = "safe"                      # Read-only, inspection, memory search (allowed automatically)
    CONFIRM_REQUIRED = "confirm_required"  # File write, code execution, shell commands (explicit user consent)
    BLOCKED = "blocked"                # Deleting system files, exposing secrets, forbidden paths

SECRET_PATTERN = re.compile(
    r"(api[_\- ]?key|apikey|secret|password|parola|şifre|token|bearer|"
    r"sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{20,})", re.I
)

FORBIDDEN_EXTENSIONS = {".key", ".pem", ".pfx", ".env"}

class SecurityPolicy:
    """Controls tool permissions and constrains project-file access."""
    
    def __init__(self, workspace_root=None, auto_confirm=False):
        self.workspace_root = Path(workspace_root or Path(__file__).resolve().parent.parent.parent).resolve()
        self.auto_confirm = auto_confirm

    def check_file_path(self, target_path: str | Path) -> tuple[bool, str, Path | None]:
        """Verify that a file path is safely within the allowed workspace directory."""
        try:
            resolved = (self.workspace_root / target_path).resolve()
            if not resolved.is_relative_to(self.workspace_root):
                return False, f"Güvenlik ihlali: Dosya yolu izin verilen çalışma alanının dışındadır ({target_path}).", None
            if resolved.suffix.lower() in FORBIDDEN_EXTENSIONS or resolved.name.startswith(".env"):
                return False, f"Güvenlik kısıtlaması: Hassas dosyalara erişim engellendi ({resolved.name}).", None
            return True, "Yol geçerli", resolved
        except Exception as e:
            return False, f"Geçersiz dosya yolu: {e}", None

    def check_tool_permission(self, tool_name: str, args: dict | None = None, confirmed: bool = False) -> tuple[bool, PermissionLevel, str]:
        """Check whether a tool call is safe, requires confirmation, or is blocked."""
        args = args or {}
        
        # Safe read-only tools
        if tool_name in ("read_memory", "inspect_code", "explain_code_steps", "list_project_files", "system_status"):
            return True, PermissionLevel.SAFE, "Güvenli araç: doğrudan çalıştırılabilir."

        if tool_name == "read_project_file":
            path = args.get("path", "")
            ok, msg, _ = self.check_file_path(path)
            if not ok:
                return False, PermissionLevel.BLOCKED, msg
            return True, PermissionLevel.SAFE, "Güvenli dosya okuma işlemi."

        if tool_name == "run_python_snippet":
            return False, PermissionLevel.BLOCKED, (
                "Kod çalıştırma devre dışı: işletim sistemi düzeyinde güvenli izolasyon "
                "henüz sağlanmıyor."
            )

        # Risky tools require explicit confirmation.
        if tool_name in ("write_project_file", "shell_exec"):
            if self.auto_confirm or confirmed:
                return True, PermissionLevel.CONFIRM_REQUIRED, "Kullanıcı onayı alındı: işlem yürütülüyor."
            return False, PermissionLevel.CONFIRM_REQUIRED, f"Onay gerekli: '{tool_name}' işlemi sistemde değişiklik veya kod yürütme içerdiğinden açık kullanıcı onayı bekliyor."

        return False, PermissionLevel.BLOCKED, f"Bilinmeyen veya yetkilendirilmemiş araç: {tool_name}"
