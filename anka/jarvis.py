"""Report OpenJarvis availability and expose ANKA's native coding tools."""
import importlib.util
from pathlib import Path
from .agent import default_registry, CodingAgent

_coding_agent = CodingAgent()

def status():
    try:
        found = importlib.util.find_spec('openjarvis') is not None
    except (ValueError, ImportError):
        found = False
    
    archive_present = (Path(__file__).resolve().parent.parent / 'vendor_openjarvis_source.zip').is_file()
    
    return {
        'installed': found,
        'upstream_archive_present': archive_present,
        'openjarvis_integration_enabled': False,
        'native_tools_enabled': True,
        'code_execution_enabled': False,
        'native_agent_engine': 'anka_static_tools',
        'active_agents': ['coding_agent'],
        'tools_count': len(default_registry.list_tools()),
        'permission_model': 'workspace_path_checks; code_execution_disabled'
    }

def get_coding_agent():
    return _coding_agent

def execute_tool(name: str, args: dict | None = None, confirmed: bool = False):
    return default_registry.execute(name, args, confirmed=confirmed)
