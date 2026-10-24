import unittest
from evidence_platform.protocol_r3.ircot_adapter import BudgetedIRCoT
from evidence_platform.protocol_r3.baselines import PublicInput
class P:
 def __init__(self):self.opened=[];self.events=[]
 def search(self,q,limit=20,offset=0):return [{'memory_id':str(i)} for i in range(30)][:limit]
 def open(self,m):self.opened.append(m);return 'A paid body'
 def trace(self,**x):self.events.append(x)
class IRCoTControlsTests(unittest.TestCase):
 def test_K_and_native_cap(self):
  for K in [4,8,16,32,64]:
   p=P();m=BudgetedIRCoT(lambda **kw:'Another search clue.',{'model_version':'pinned'},per_step=6,max_steps=3,native_paragraph_cap=15)
   r=m.run(PublicInput('t','q',()),p,K);self.assertLessEqual(len(p.opened),min(K,15));self.assertFalse(r['reference_complete_claim'])
 def test_answer_optional_colon(self):
  for text in ['So the answer is A.','So the answer is: A.']:
   p=P();r=BudgetedIRCoT(lambda **kw:text,{'model_version':'pinned'}).run(PublicInput('t','q',()),p,64)
   self.assertEqual(r['stop'],'NATIVE_ANSWER_STOP')
