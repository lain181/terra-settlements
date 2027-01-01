"""Load packaged planner classes before the game adapters in an isolated JDK 21 test.
Only temporary test copies of supporting classes are lowered to version 65.
The distribution keeps their original bytes. This is not a Fabric boot.
"""
from pathlib import Path
import tempfile,subprocess,sys,zipfile,os
with tempfile.TemporaryDirectory() as output:
    with zipfile.ZipFile(sys.argv[1]) as z:
        for name in z.namelist():
            if not name.startswith(('dev/terrasettlements/SettlementPlan$Planner','dev/terrasettlements/PlainGrowth','dev/terrasettlements/Chronicle','dev/terrasettlements/SettlementPlan$3.')) or not name.endswith('.class'):continue
            data=z.read(name)
            if int.from_bytes(data[6:8],'big')>65:data=data[:6]+bytes([0,65])+data[8:]
            p=Path(output)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    subprocess.run(['java','-Xverify:all','-Xmx1650m','-cp',os.pathsep.join([output,'build/plains27',sys.argv[1]]),'dev.terrasettlements.Survey27',*sys.argv[2:]],check=True)
