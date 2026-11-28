"""ANKA Coding Agent — First intelligent coding assistant for Uzundal.

Tailored for:
- "Python projelerinde kodları küçük parçalara bölerek öğrenmek"
- "kodların adım adım açıklanmasını tercih ediyorum"
"""
import ast
from typing import Any

from .permissions import SecurityPolicy, PermissionLevel

class CodingAgent:
    """Native coding assistant for static analysis and educational code breakdown."""

    def __init__(self, policy: SecurityPolicy | None = None):
        self.policy = policy or SecurityPolicy()

    def analyze(self, code: str) -> dict[str, Any]:
        """Perform static syntax and structural AST inspection on Python code."""
        if not code or not code.strip():
            return {"valid": False, "error": "Boş kod parçası gönderilemez."}

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {
                "valid": False,
                "error": f"Sözdizimi Hatası (Satır {e.lineno}, Sütun {e.offset}): {e.msg}",
                "line": e.lineno,
                "offset": e.offset,
                "text": e.text.strip() if e.text else ""
            }

        functions = []
        classes = []
        imports = []
        variables = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                args = [a.arg for a in node.args.args]
                functions.append({"name": node.name, "line": node.lineno, "args": args})
            elif isinstance(node, ast.ClassDef):
                classes.append({"name": node.name, "line": node.lineno})
            elif isinstance(node, ast.Import):
                for n in node.names:
                    imports.append(n.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for n in node.names:
                    imports.append(f"{mod}.{n.name}")
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                variables.add(node.id)

        line_count = len(code.strip().splitlines())
        return {
            "valid": True,
            "line_count": line_count,
            "functions": functions,
            "classes": classes,
            "imports": sorted(imports),
            "variables": sorted(list(variables))[:20],
            "message": f"Kod başarıyla incelendi: {len(functions)} fonksiyon, {len(classes)} sınıf, {len(imports)} kütüphane çağrısı."
        }

    def breakdown(self, code: str) -> dict[str, Any]:
        """Break down code into educational, digestible small steps tailored for learning."""
        analysis = self.analyze(code)
        if not analysis["valid"]:
            return analysis

        lines = code.splitlines()
        steps = []
        step_idx = 1

        try:
            tree = ast.parse(code)
            for node in tree.body:
                start = node.lineno - 1
                end = getattr(node, "end_lineno", node.lineno)
                snippet = "\n".join(lines[start:end])
                
                if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                    title = "Modül ve Kütüphane Yükleme"
                    desc = "Programın ihtiyaç duyduğu harici fonksiyon ve araçları çalışma ortamına dahil eder."
                elif isinstance(node, ast.FunctionDef):
                    title = f"Fonksiyon Tanımı: '{node.name}()'"
                    arg_str = ", ".join(a.arg for a in node.args.args) or "parametresiz"
                    desc = f"Belirli bir görevi yerine getiren tekrar kullanılabilir kod bloğu. Aldığı argümanlar: ({arg_str})."
                elif isinstance(node, ast.ClassDef):
                    title = f"Sınıf Tanımı: '{node.name}'"
                    desc = "Nesne yönelimli programlama (OOP) yapısında durum ve davranışları kapsülleyen sınıf şablonu."
                elif isinstance(node, ast.Assign):
                    title = "Değişken Ataması ve Veri Hazırlığı"
                    desc = "Hesaplanan veya alınan verileri hafızada tutmak için değişken oluşturur."
                elif isinstance(node, ast.For) or isinstance(node, ast.While):
                    title = "Döngü Yapısı (Tekrarlama Bloğu)"
                    desc = "Belirli bir koşul sağlandığı sürece veya bir liste üzerinde adım adım gezinerek kodu tekrar eder."
                elif isinstance(node, ast.If):
                    title = "Koşullu Karar Yapısı (if / elif / else)"
                    desc = "Verilen mantıksal şarta göre farklı kod dallarının çalışmasını sağlar."
                else:
                    title = f"İşlem Bloğu ({type(node).__name__})"
                    desc = "Çalıştırılabilir kod adımı veya çağrısı."

                steps.append({
                    "step": step_idx,
                    "title": title,
                    "description": desc,
                    "lines": f"{start + 1}-{end}",
                    "code": snippet
                })
                step_idx += 1
        except Exception:
            # Fallback block splitting
            for idx, line in enumerate(lines, 1):
                if line.strip():
                    steps.append({
                        "step": step_idx,
                        "title": f"Adım {step_idx}",
                        "description": "Satır analizi",
                        "lines": str(idx),
                        "code": line
                    })
                    step_idx += 1

        return {
            "valid": True,
            "step_count": len(steps),
            "steps": steps,
            "summary": f"Kod {len(steps)} küçük ve anlaşılır mantıksal adıma bölündü."
        }

    def execute_snippet(self, code: str, confirmed: bool = False, timeout_sec: int = 5) -> dict[str, Any]:
        """Reject code execution until an OS-level isolation backend is available."""
        allowed, level, reason = self.policy.check_tool_permission("run_python_snippet", confirmed=confirmed)
        return {
            "ok": False,
            "permission": level.value,
            "requires_confirm": False,
            "error": reason
        }
