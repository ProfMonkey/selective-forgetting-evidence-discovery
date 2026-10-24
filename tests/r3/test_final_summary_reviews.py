import unittest,json
from dataclasses import asdict
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.summary_receipts import SummaryRegistry,SummaryUnjudged
class ReviewedSummaryTests(unittest.TestCase):
 def fixture(self,decision='SUPPORTED'):
  f=Fact('Alice','works_for','Acme');text='Alice works for Acme.';visible=json.dumps(asdict(f))
  cert={'version':'summary-quote-1','data_hash':'fixture','summary_id':'s','fact_key':f.key,'source_id':'m','source_hash':digest(text),'start':0,'end':len(text),'span_hash':digest(text),'semantic_kind':'independently_adjudicated_entailment'}
  item=digest({'source_hash':digest(text),'span_hash':digest(text),'fact_key':f.key,'summary_content_hash':digest(visible)})
  cert['review']={'version':'independent-review-1','item_hash':item,'annotation_version':'fixture-v1','fixture':True,'reviews':[{'reviewer_id':'fixture-a','decision':decision},{'reviewer_id':'fixture-b','decision':decision}]}
  key=digest(['s',f.key,'m']);ev={'kind':'offline_summary_exposure','origins':{f.key:['m']},'summary_id':'s','content':visible,'seq':1,'hash':'fixture-event','phase':'acquisition'}
  return f,text,cert,key,ev
 def test_reviewed_natural_span(self):
  f,t,c,k,e=self.fixture();r=SummaryRegistry({k:c},trusted_hashes={k:digest(c)},source_reader=lambda _:t,data_hash='fixture').receipt(f,'m',e)
  self.assertEqual(r['semantic_evidence'],'INDEPENDENT_REVIEW_RECORD');self.assertFalse(r['real_annotation_evidence'])
 def test_valid_hash_unsupported_does_not_entail(self):
  f,t,c,k,e=self.fixture('UNSUPPORTED')
  with self.assertRaises(SummaryUnjudged):SummaryRegistry({k:c},trusted_hashes={k:digest(c)},source_reader=lambda _:t,data_hash='fixture').receipt(f,'m',e)
 def test_review_cannot_transfer_to_different_fact_or_summary(self):
  f,t,c,k,e=self.fixture();e['content']+='changed'
  with self.assertRaisesRegex(ValueError,'REVIEW_ITEM'):SummaryRegistry({k:c},trusted_hashes={k:digest(c)},source_reader=lambda _:t,data_hash='fixture').receipt(f,'m',e)
