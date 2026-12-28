"""Export the playable catalogue alongside the matching street studies."""
from build15 import DESIGNS
from districts import export
from pathlib import Path
import json
import sys


if __name__=='__main__':
    out=Path(sys.argv[1])
    assert not out.exists() or not any(out.iterdir()), 'Choose an empty output folder'
    export(out)
    entries=json.loads((out/'manifest.json').read_text())
    assert len(entries)==159
    assert {i for i,e in enumerate(entries) if e.get('edition')=='0.15'}==set(DESIGNS)
    for src,dst in [('SCHEMATICS.txt','README.txt'),('references.md','references.md')]:
        (out/dst).write_bytes(Path(__file__).with_name(src).read_bytes())
