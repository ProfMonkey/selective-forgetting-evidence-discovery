"""Read-only preflight: never starts data generation or a formal experiment."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evidence_platform.protocol_r3.preparation import require_formal_ready

if __name__=='__main__':
    p=Path(__file__).resolve().parents[1]/'configs/formal-preparation/FORMAL_READINESS.json'
    try:require_formal_ready(json.loads(p.read_text()))
    except PermissionError as e:print(e);sys.exit(2)
    print('Recorded gates satisfied; this check itself grants no authorization and starts nothing.')
