"""Static guardrail, not a sandbox or proof of arbitrary-code safety."""
import ast
from pathlib import Path
FORBIDDEN={'verification_success','evidence_recall_at_k','gold_memory_ids','HiddenTaskTruth','BudgetLedger','AccessGate','StructuralVerifier'}
def check(root):
    errors=[]
    for p in Path(root).glob('*.py'):
        for n in ast.walk(ast.parse(p.read_text())):
            if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in FORBIDDEN:errors.append(f'{p}:{n.lineno}:{n.name}')
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id in FORBIDDEN:errors.append(f'{p}:{n.lineno}:{n.id}')
            if isinstance(n,ast.ImportFrom) and any(a.name in FORBIDDEN for a in n.names):errors.append(f'{p}:{n.lineno}:forbidden import')
            if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value in FORBIDDEN:errors.append(f'{p}:{n.lineno}:forbidden field')
    return errors
if __name__=='__main__':
    errors=check('src/evidence_platform/methods')
    if errors:raise SystemExit('\n'.join(errors))
