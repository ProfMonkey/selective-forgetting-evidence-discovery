"""Whole local test suite, isolated temporary synthetic fixtures, no research heldout.
Small pytest dependency is installed in a separate task directory; no models.
"""
import os,sys,time,json,resource,signal
from pathlib import Path
def main():
 out=Path(sys.argv[1] if len(sys.argv)>1 else 'artifacts/p0-p1-followup-20261023/full-suite-v2')
 if out.exists():raise RuntimeError('NO_OVERWRITE')
 out.mkdir(parents=True);os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(600,600));os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
 sys.path[:0]=[str(Path('.').resolve()),str(Path('src').resolve()),str(Path('../followup-test-deps').resolve())]
 import pytest
 start=time.monotonic();runs=[]
 def guard(event,args):
  if event=='socket.connect':
   address=args[1]
   if isinstance(address,tuple) and address[0] not in ('127.0.0.1','::1','localhost'):raise RuntimeError('NETWORK_DISABLED_IN_TESTS')
 sys.addaudithook(guard)
 class Recorder:
  def pytest_runtest_logreport(self,report):
   runs.append({'nodeid':report.nodeid,'when':report.when,'outcome':report.outcome,'seconds':report.duration,'longrepr':str(report.longrepr) if report.failed else None})
  def pytest_runtest_setup(self,item):
   if len(runs)%60==0 and sum(p.stat().st_size for p in out.rglob('*') if p.is_file())>2*1024**3:pytest.exit('DEVELOPMENT_DISK_MONITOR_LIMIT',returncode=4)
  def pytest_sessionfinish(self,session,exitstatus):
   (out/'result.json').write_text(json.dumps({'exit_status':int(exitstatus),'collected':session.testscollected,'failed':session.testsfailed,'seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'fixtures':'temporary test fixtures; no project formal catalog or retained test results','formal_experiment':False,'pytest_version':pytest.__version__},indent=2))
 signal.signal(signal.SIGALRM,lambda *_:pytest.exit('DEVELOPMENT_WALL_LIMIT',returncode=4));signal.alarm(550)
 with (out/'pytest.txt').open('x') as f:
  import contextlib
  with contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):code=pytest.main(['tests','-q','--basetemp',str((out/'fixture-temp').resolve()),'--tb=short'],plugins=[Recorder()])
 signal.alarm(0);(out/'test-events.json').write_text(json.dumps(runs,indent=2));print((out/'result.json').read_text());raise SystemExit(code)

if __name__=='__main__':main()
