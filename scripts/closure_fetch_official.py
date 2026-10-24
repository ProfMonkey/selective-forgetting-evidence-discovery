from pathlib import Path
import urllib.request,zipfile,hashlib,json
R=Path(__file__).resolve().parents[1];O=R.parent/'closure-official-ircot';O.mkdir(exist_ok=False);rev='3c1820f698eea5eeddb4fba3c56b64c961e063e4';url='https://codeload.github.com/StonyBrookNLP/ircot/zip/'+rev;b=urllib.request.urlopen(url,timeout=45).read();p=O/'source.zip';p.write_bytes(b)
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 for n in z.namelist():assert not Path(n).is_absolute() and '..' not in Path(n).parts
 z.extractall(O)
files=[]
for f in O.rglob('*.py'):
 if 'class StepByStepCOTGenParticipant' in f.read_text():files.append(str(f));(R/'evidence/closure-20261024/IRCOT_OFFICIAL_PARTICIPANTS.py').write_bytes(f.read_bytes())
(R/'evidence/closure-20261024/IRCOT_OFFICIAL_SOURCE.json').write_text(json.dumps({'repo':'StonyBrookNLP/ircot','commit':rev,'archive_sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'files':files},indent=2));print(files)
