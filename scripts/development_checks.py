"""Resource-bounded development checks; no formal runner and no network."""
import os,sys,argparse,resource,runpy,unittest,contextlib
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('check',choices=['unit','bfr-example','pilot','p0-integration','p0-statistics','followup-statistics','followup-pipeline','followup-sensitivity']);p.add_argument('--output',required=True);p.add_argument('--fixture',default='artifacts/reference-r3');a=p.parse_args()
    os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(600,600))
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
    def audit(event,args):
        if event in ('socket.connect','subprocess.Popen'):raise RuntimeError('EXTERNAL_EXECUTION_DISABLED')
    sys.addaudithook(audit);sys.path.insert(0,str(Path('src').resolve()))
    target=Path(a.output)
    if a.check=='followup-sensitivity':
        os.environ['FOLLOWUP_OUTPUT_DIR']=str(target)
        runpy.run_path('scripts/followup_design_sensitivity.py',run_name='__main__');return
    if a.check=='followup-pipeline':
        os.environ['FOLLOWUP_OUTPUT_DIR']=str(target)
        runpy.run_path('scripts/followup_pipeline_smoke.py',run_name='__main__');return
    if a.check=='followup-statistics':
        os.environ['FOLLOWUP_OUTPUT_DIR']=str(target)
        runpy.run_path('scripts/followup_statistics.py',run_name='__main__');return
    if a.check=='p0-statistics':
        os.environ['P0_OUTPUT_DIR']=str(target)
        runpy.run_path('scripts/p0_statistics_simulation.py',run_name='__main__');return
    if a.check=='p0-integration':
        os.environ['P0_OUTPUT_DIR']=str(target)
        runpy.run_path('scripts/p0_integration_pilot.py',run_name='__main__');return
    if a.check=='pilot':
        os.environ['PILOT_OUTPUT_DIR']=str(target);os.environ['R3_FIXTURE_DIR']=a.fixture
        runpy.run_path('scripts/preparation_pilot.py',run_name='__main__');return
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
        if a.check=='bfr-example':runpy.run_path('vendor/bfr/examples/toy_bfr.py',run_name='__main__')
        else:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.discover('tests/r3'))
            if not result.wasSuccessful():raise SystemExit(1)

if __name__=='__main__':main()
