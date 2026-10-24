from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[1];O=R/'artifacts/closure-20261024/git-publication';O.mkdir(parents=True,exist_ok=True);entries=json.loads((R/'evidence/closure-20261024/GIT_PUBLICATION_INPUT.json').read_text())['entries'];groups=[];current=[];big=[];cache={};p=subprocess.Popen(['git','cat-file','--batch'],cwd=R,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for e in entries:
 if e['sha'] not in cache:
  p.stdin.write((e['sha']+'\n').encode());p.stdin.flush();header=p.stdout.readline().decode().split();b=p.stdout.read(int(header[2]));assert p.stdout.read(1)==b'\n';cache[e['sha']]=b
 b=cache[e['sha']]
 try:text=b.decode('utf-8');assert b'\0' not in b
 except (UnicodeError,AssertionError):big.append(e);continue
 value={'path':e['path'],'mode':e['mode'],'type':'blob','content':text}
 if len(json.dumps(value))>28000:big.append(e);continue
 if current and len(json.dumps(current+[value]))>28000:groups.append(current);current=[]
 current.append(value)
if current:groups.append(current)
p.stdin.close();p.wait()
for i,g in enumerate(groups):(O/f'group-{i}.json').write_text(json.dumps(g))
(O/'BIG.json').write_text(json.dumps(big));(O/'META.json').write_text(json.dumps({'groups':len(groups),'big_entries':len(big),'big_unique':len({e['sha'] for e in big}),'all_entries':len(entries)}));print((O/'META.json').read_text())
