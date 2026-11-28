import os
import sys
from pathlib import Path

def data_dir():
    if os.environ.get('ANKA_DATA_DIR'):
        return Path(os.environ['ANKA_DATA_DIR']).expanduser().resolve()
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local')))
        return base / 'ANKA-AI'
    return Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local' / 'share'))) / 'anka-ai'
