import unittest,sqlite3,json,copy
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,assemble
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.provenance_metrics import source_metrics,negative_output_bounds
from evidence_platform.protocol_r3.reliability import score_run as _score_run,Phase,audit_stage_logs

def score_run(*a,**kw):
    kw.setdefault("phase1_seal_independently_trusted",True) # explicit test fixture evidence
    return _score_run(*a,**kw)

def gate(records):
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    for mid,fs in records.items():
        text=encode(fs);db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text));db.execute('INSERT INTO docs VALUES(?,?)',(mid,text))
    g=ExposureGate(db,64);g.authorized.update(records);return g

class ProvenanceReliabilityTests(unittest.TestCase):
    def setUp(self):self.a=Fact('A','r','B');self.z=Fact('Z','noise','Y');self.rules=Rules()
    def score(self,g,records,proofs=(),groups=None,complete=True):
        if proofs:g.submit(proofs)
        return source_metrics(g,proofs,[self.a],self.rules,set(records),{self.a.key},groups or {'m1':{'g1'},'m2':{'g2'}},record_truth=records,truth_complete=complete)
    def test_source_unrelated_fragment_not_visible_reference(self):
        rec={'m1':[self.z,self.a],'m2':[self.a]};g=gate(rec)
        g.expose_many([('m1',0,len(encode([self.z])))]);g.seal(['m1']);m=self.score(g,rec)
        self.assertEqual(m['SC_id_open'],.5);self.assertEqual(m['SC_visible_open'],0);self.assertEqual(m['SC_visible_proof'],0)
    def test_multigroup_and_same_group_dedup(self):
        rec={'m1':[self.a],'m2':[self.a]};g=gate(rec);g.open('m1');g.seal(['m1'])
        m=self.score(g,rec,groups={'m1':['g1','shared'],'m2':['g2','shared']})
        self.assertAlmostEqual(m['SC_id_open'],2/3);self.assertIsNone(m['SC_visible_open']) # multigroup attribution now required
        m=self.score(g,rec,groups={'m1':'same','m2':'same'});self.assertEqual(m['SC_id_open'],1)
    def test_source_empty_incomplete_missing_mapping(self):
        rec={'m1':[self.a]};g=gate(rec);g.open('m1');g.seal(['m1'])
        m=self.score(g,rec,complete=False);self.assertEqual(m['SC_visible_open'],1);self.assertEqual(m['reference_scope'],'ANNOTATED_ONLY');self.assertFalse(m['formal_complete_reference'])
        m=source_metrics(g,[],[self.a],self.rules,set(),set(),{});self.assertIsNone(m['SC_id_open'])
        m=self.score(g,rec,groups={'m1':[]});self.assertEqual(m['status'],'NA_SOURCE_GROUPS')
    def test_pool_excludes_opened_not_selected(self):
        rec={'m1':[self.a],'m2':[self.a]};g=gate(rec);g.open('m1');g.open('m2');g.seal(['m1']);m=self.score(g,rec)
        self.assertEqual(m['SC_visible_open'],1);self.assertEqual(m['SC_visible_pool'],.5)
    def test_proof_minimality_separate_and_no_salvage(self):
        rec={'m1':[self.a,self.z]};g=gate(rec);g.open('m1');g.seal(['m1'])
        p=assemble([self.a],g.candidate_facts(),g.source_map(),self.rules)[0][0]
        m=self.score(g,rec,[p]);self.assertEqual(m['SC_visible_proof'],1)
        bad=replace(p,premises=p.premises+(self.z,),source_for_fact={**p.source_for_fact,self.z.key:'m1'})
        m=self.score(g,rec,[bad]);self.assertEqual(m['SC_visible_proof'],0)
        # Record-level proof still has a minimal source set; fact-level redundancy stays separate.
        self.assertEqual(m['SC_id_proof'],1)
    def test_wrong_target_and_unverifiable_log(self):
        rec={'m1':[self.a]};g=gate(rec);g.open('m1');g.seal(['m1']);p=assemble([self.a],g.candidate_facts(),g.source_map(),self.rules)[0][0]
        wrong=replace(p,goals=(self.z,));self.assertEqual(self.score(g,rec,[wrong])['SC_visible_proof'],0)
        g.events[0]['kind']='corrupt';self.assertEqual(self.score(g,rec)['status'],'NA_UNVERIFIABLE_LOG')
    def test_positive_negative_not_merged(self):
        n=replace(self.a,polarity=-1);rec={'m1':[self.a],'m2':[n]};g=gate(rec);g.open('m2');g.seal(['m2']);p=assemble([n],g.candidate_facts(),g.source_map(),self.rules)[0][0]
        pos=self.score(g,rec,[p]);self.assertEqual(pos['SC_visible_open'],0);self.assertEqual(pos['SC_visible_proof'],0)
        neg=source_metrics(g,[p],[n],self.rules,{'m2'},{n.key},{'m2':{'negative-origin'}},record_truth=rec)
        # score() above persisted this proof even though it was a wrong positive target.
        self.assertEqual(neg['SC_visible_proof'],1)
    def test_unsubmitted_proof_cannot_gain_source_score(self):
        rec={'m1':[self.a]};g=gate(rec);g.open('m1');g.seal(['m1']);p=assemble([self.a],g.candidate_facts(),g.source_map(),self.rules)[0][0]
        m=source_metrics(g,[p],[self.a],self.rules,{'m1'},{self.a.key},{'m1':'g'},record_truth=rec)
        self.assertEqual(m['SC_visible_proof'],0);self.assertEqual(m['proof_verdicts'][0]['reason'],'NOT_ACTUALLY_SUBMITTED')
    def test_stage_log_damage_and_tail_loss(self):
        g=gate({'m1':[self.a]});g.open('m1');g.seal(['m1']);seal={'count':len(g.events),'hash':g.sealed};g.event('assembly_diagnostic',observed=True)
        end={'count':len(g.events),'hash':g.events[-1]['hash']}
        self.assertTrue(audit_stage_logs(g.events,seal,end)['assembly_log_trusted'])
        corrupted=copy.deepcopy(g.events);corrupted[-1]['observed']=False
        a=audit_stage_logs(corrupted,seal,end);self.assertTrue(a['acquisition_log_trusted']);self.assertFalse(a['assembly_log_trusted'])
        a=audit_stage_logs(g.events[:-1],seal,end);self.assertTrue(a['acquisition_log_trusted']);self.assertFalse(a['assembly_log_trusted'])
        corrupted[0]['kind']='tamper';self.assertFalse(audit_stage_logs(corrupted,seal,end)['acquisition_log_trusted'])
    def test_unknown_fpr_and_observed_false_claim_before_crash(self):
        rows=[{'task_id':'a','truth_complete':True,'reference_state':'NEITHER','positive_claim_observed':True,'output_complete_trusted':False},
              {'task_id':'b','truth_complete':True,'reference_state':'REFUTE_ONLY','positive_claim_observed':False,'output_complete_trusted':True},
              {'task_id':'c','truth_complete':True,'reference_state':'NEITHER','positive_claim_observed':False,'output_complete_trusted':False},
              {'task_id':'d','truth_complete':True,'reference_state':'AMBIGUOUS','positive_claim_observed':True},
              {'task_id':'e','truth_complete':True,'reference_state':'CONFLICT','positive_claim_observed':True}]
        b=negative_output_bounds(rows);self.assertEqual((b['n'],b['f'],b['u']),(3,1,1));self.assertEqual(b['interval'],[1/3,2/3]);self.assertIsNone(negative_output_bounds([])['interval'])
        with self.assertRaises(ValueError):negative_output_bounds(rows+[rows[0]])
    def test_raw_zero_and_controlled_memory(self):
        x=score_run(0,0);self.assertEqual(x['raw'],x['adjusted']);self.assertEqual(x['status']['search'],'VALID')
        x=score_run(.5,.25,phase1=Phase('MEMORY_LIMIT'));self.assertEqual(x['adjusted']['search'],.5)
    def test_phase1_oom_keeps_diagnostic_but_zeroes_delivery(self):
        x=score_run(.5,.25,phase1=Phase('TECH_ERROR_OOM'));self.assertEqual(x['raw']['search'],.5);self.assertEqual(x['adjusted'],{'search':0.,'proof':0.})
    def test_phase2_oom_retains_sealed_search(self):
        x=score_run(.5,.25,phase2=Phase('TECH_ERROR_OOM'));self.assertEqual(x['adjusted'],{'search':.5,'proof':0.});self.assertEqual(x['raw']['proof'],.25)
        with self.assertRaises(ValueError):score_run(.5,.25,phase2=Phase('TECH_ERROR_OOM'),phase1_seal_independently_trusted=False)
    def test_phase2_log_loss_preserves_phase1_and_unknown_is_na(self):
        x=score_run(.5,.25,phase2=Phase(log_trusted=False,attribution='unknown'));self.assertEqual(x['raw']['search'],.5);self.assertIsNone(x['raw']['proof']);self.assertIsNone(x['adjusted']['proof']);self.assertFalse(x['adjusted_values_available'])
        x=score_run(.5,.25,phase2=Phase(log_trusted=False));self.assertEqual(x['adjusted']['proof'],0)
    def test_infrastructure_failure_propagates_without_algorithm_penalty(self):
        x=score_run(.5,.25,phase1=Phase('TECH_ERROR',attribution='infrastructure'));self.assertIsNone(x['adjusted']['search']);self.assertIsNone(x['adjusted']['proof']);self.assertEqual(x['status']['proof'],'SCHEDULER_INVALID')
    def test_unknown_pollution_scope_uses_clean_evidence(self):
        x=score_run(1,1,violation_proven=True,pollution_scope_known=False);self.assertEqual(x['polluted_phases'],['proof','search']);self.assertIsNone(x['raw']['search']);self.assertEqual(x['adjusted']['search'],0)
        x=score_run(1,1,violation_proven=True,pollution_scope_known=False,independently_clean_phases=['search']);self.assertEqual(x['raw']['search'],1);self.assertEqual(x['adjusted']['proof'],0)
        with self.assertRaises(ValueError):score_run(1,1,violation_proven=True,pollution_scope_known=False,independently_clean_phases=['search'],phase1_seal_independently_trusted=False)
    def test_access_stop_cannot_keep_untrusted_raw(self):
        x=score_run(1,1,phase2=Phase('ACCESS_VIOLATION'));self.assertEqual(x['adjusted']['search'],1);self.assertIsNone(x['raw']['proof']);self.assertEqual(x['adjusted']['proof'],0)
        x=score_run(1,1,phase1=Phase('ACCESS_VIOLATION'));self.assertEqual(x['adjusted']['search'],0)
    def test_na_truth_and_invalid_stop_not_silently_scored(self):
        x=score_run(1,1,truth_applicable=False);self.assertFalse(x['in_planned_denominator']);self.assertIsNone(x['raw']['search'])
        with self.assertRaises(ValueError):score_run(1,1,phase1=Phase('made-up-stop'))

if __name__=='__main__':unittest.main()
