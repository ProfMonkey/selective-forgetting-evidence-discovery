"""Compare preregistered repeat families without contaminating comparison denominators."""
from pathlib import Path
import json,zipfile
R=Path(__file__).resolve().parents[1];A=R/'artifacts/spindle-three-v3-20261026'

def main():
    repeats=A/'reproduction-after-matrix';n=0
    for p in sorted((repeats/'raw').glob('*.zip')):
        with zipfile.ZipFile(p) as rz,zipfile.ZipFile(A/'raw'/p.name) as oz:
            rr=json.loads(rz.read('ROWS.json'));old={r['run_id']:r for r in json.loads(oz.read('ROWS.json'))}
            for r in rr:
                base=old[r['run_id']]
                for k in ['status','SR','ER','proof_SR','opened','queries','phase1_stop','phase2_stop','native_stop','reference_state','positive_metrics','negative_metrics','source_metrics','reliability']:
                    assert r.get(k)==base.get(k),(r['run_id'],k)
                if r['status']=='EXECUTED_REPLAYED':
                    a=json.loads(rz.read(r['run_id']+'/report.json'));b=json.loads(oz.read(r['run_id']+'/report.json'))
                    for k in ['candidate_ids','submitted_proofs','metrics','source_metrics','observed_support_state']:
                        assert a[k]==b[k],(r['run_id'],k)
                n+=1
    assert n==180,n
    out=dict(cells=n,same_candidates_actual_proofs_metrics_budgets_queries=True,excluded_main=True,signature_timestamps_and_elapsed_times_not_expected_identical=True)
    (A/'REPRODUCTION_VALIDATION.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
