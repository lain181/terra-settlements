"""Generate the expanded skyline, street and port catalogue, keeping save IDs stable."""
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
for script in ('castle', 'curtain', 'grand', 'streets', 'waterfront'):
    subprocess.run([sys.executable, here / (script + '.py')], check=True)
subprocess.run([sys.executable, here.parent / 'architecture_v10/update_index.py'], check=True)
