"""Installs bundled upstream checkout as separate dependency in current venv."""
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile,subprocess,sys
root=Path(__file__).resolve().parent
if not (3,10)<=sys.version_info[:2]<(3,14):raise SystemExit('OpenJarvis requires Python 3.10-3.13 (3.12 önerilir)')
with TemporaryDirectory() as tmp:
    with zipfile.ZipFile(root/'vendor_openjarvis_source.zip') as z:
        for item in z.infolist():
            dest=(Path(tmp)/item.filename).resolve()
            if not dest.is_relative_to(Path(tmp).resolve()):raise ValueError('Unsafe ZIP entry')
        z.extractall(tmp)
    subprocess.check_call([sys.executable,'-m','pip','install',str(Path(tmp)/'OpenJarvis-main')])
print('OpenJarvis yüklendi. ANKA ajan çağrıları henüz etkin değildir.')
