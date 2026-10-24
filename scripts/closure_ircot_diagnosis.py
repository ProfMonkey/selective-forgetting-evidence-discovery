"""Public-input rendering and step-limit interventions on fixed development data."""
from pathlib import Path
import os,sys
R=Path(__file__).resolve().parents[1]
s=(R/'scripts/resumed_development.py').read_text()
s=s.replace("O=R/'artifacts/restored-execution-20261024/paid-development'", "O=R/('artifacts/closure-20261024/ircot-'+os.environ['IRCOT_VARIANT'])")
s=s.replace("'K':[4,8,16,32,64]", "'K':[16]").replace("'max_steps':3", "'max_steps':int(os.environ['IRCOT_STEPS'])").replace("'comparators':['recursive','spindle','rank_best']", "'comparators':[]")
s=s.replace("'scope':'NEW_DEVELOPMENT_RUNS_AFTER_SNAPSHOT_RESTORE_NOT_CONFIRMATION'", "'scope':'CONTROLLED_DEVELOPMENT_INTERVENTION_NOT_CONFIRMATION','rendered':os.environ['IRCOT_RENDER']=='1'")
s=s.replace("modeldir=R.parent/'restored-flan-t5-base-7bcac572'", "modeldir=R.parent/'closure-flan-t5-base'")
s=s.replace("per_step=6,max_steps=3", "per_step=6,max_steps=cfg['max_steps']")
s=s.replace("rid='restored-dev-'", "rid='closure-'+os.environ['IRCOT_VARIANT']+'-'")
s=s.replace("'planned':80", "'planned':4")
s=s.replace("def run(self,task,port,K,seed=0):holder['port']=port;return super().run(task,port,K,seed)", "def run(self,task,port,K,seed=0):\n   holder['port']=port;holder['labels']={x:'entity_'+str(i+1) for i,x in enumerate(task.endpoints)};return super().run(task,port,K,seed)")
s=s.replace("prompt=demo+'\\n\\n'", "render=cfg['rendered']; labels=holder['labels']; original_documents=documents\n  if render:\n   rendered=[]\n   for d in documents:\n    fs=[json.loads(line) for line in d['text'].splitlines() if line.strip()]\n    for f in fs:\n     for entity in [f['subject'],f['object']]:\n      if entity not in labels:labels[entity]='entity_'+str(len(labels)+1)\n    text='\\n'.join(labels[f['subject']]+' '+f['relation']+' '+labels[f['object']]+'; polarity='+str(f['polarity'])+'; time=['+str(f['start'])+','+str(f['end'])+'); context='+f['context']+'; time_kind='+f['time_kind'] for f in fs)\n    rendered.append({'source_id':d['source_id'],'text':text})\n   documents=tuple(rendered)\n   def label_text(text):\n    for key,value in labels.items():text=text.replace(key,value)\n    return text\n   question=label_text(question);sentences=tuple(label_text(text) for text in sentences)\n  prompt=demo+'\\n\\n'")
s=s.replace("raw=tok(prompt,return_tensors='pt')", "\n  if render:prompt='Public rules: positive link is directed and transitive only within matching context and time; inverse_link(X,Y) means link(Y,X); alias must be explicitly supported; negative polarity is separate. Use only observed evidence. Do not invent entity IDs.\\n'+prompt\n  raw=tok(prompt,return_tensors='pt')")
s=s.replace("return text\n class ModelMethod", "if render:\n   import re\n   reverse={value:key for key,value in labels.items()}\n   text=re.sub(r'(?i)\\bentity[_ ](\\d+)\\b',lambda m:reverse.get('entity_'+m[1],m[0]),text)\n  return text\n class ModelMethod")
s=s.replace("'paid_source_ids':[d['source_id'] for d in documents]", "'paid_source_ids':[d['source_id'] for d in original_documents],'observed_alias_labels':dict(labels) if render else None")
s=s.replace('3step development cap','configuration-specific step cap')
# The wrapper executes a transparently saved derived driver, not an official source clone.
name='closure_ircot_driver_'+os.environ.get('IRCOT_VARIANT','unknown')+'.py'
(R/'evidence/closure-20261024'/name).write_text(s)
compiled=compile(s,str(R/'evidence/closure-20261024'/name),'exec')
if os.environ.get('DRY_COMPILE')=='1':print('derived driver compile OK');sys.exit(0)
exec(compiled,{'__name__':'__main__','__file__':str(R/'scripts/resumed_development.py')})
