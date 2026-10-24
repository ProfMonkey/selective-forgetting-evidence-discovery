import unittest,sqlite3,json,copy
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,Step,Proof
from evidence_platform.protocol_r3.access import ExposureGate,encode,AccessViolation
from evidence_platform.protocol_r3.baselines import METHODS,PublicInput,Port,rrf,ObservedGraphSearch
from evidence_platform.protocol_r3.preparation import split_families,split_exact_task_quotas,validate_no_leak,paired_differences,require_formal_ready,make_run
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from evidence_platform.protocol_r3.oracle import entails,minimal_routes

def fixture(K=8):
    d=sqlite3.connect(':memory:');d.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');d.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    for mid,fs in [('a',[Fact('A','r','X')]),('b',[Fact('X','r','B')]),('z',[Fact('Z','noise','Y')])]:
        t=encode(fs);d.execute('INSERT INTO bodies VALUES(?,?)',(mid,t));d.execute('INSERT INTO docs VALUES(?,?)',(mid,t))
    return ExposureGate(d,K)

class PreparationTests(unittest.TestCase):
    def test_R00_wrong_rule_fingerprint(self):
        g=fixture();g.search('A B');g.open('a');g.open('b');g.seal(['a','b']);q=Fact('A','r','B');r=Rules(frozenset({'r'}))
        p=assemble([q],g.candidate_facts(),g.source_map(),r)[0][0];p.rule_fingerprint='unapproved'
        self.assertFalse(verify_submission(p,bind_receipts(p,g),g,[q],r).supported)
    def test_ircot_cannot_run_fake_default_generator(self):
        from evidence_platform.protocol_r3.ircot_adapter import IRCoTLAdapter,MissingGenerator
        with self.assertRaises(MissingGenerator):IRCoTLAdapter().run(PublicInput('dev','A reaches B',('A','B')),Port(fixture()),4)
    def test_R01_monotonic_finite_no_explosion(self):
        q=Fact('A','r','B');fs=[q,replace(q,polarity=-1)];r=Rules()
        self.assertTrue(entails(fs,[q],r));self.assertFalse(entails(fs,[Fact('Z','r','B')],r))
        self.assertTrue(entails(fs+[Fact('Y','noise','Z')],[q],r))
    def test_R02_missing_conjunct(self):
        q=Fact('A','r','B');self.assertFalse(entails([q],[q,Fact('A','s','B')],Rules()))
    def test_R07_second_domain_point_boundary(self):
        f=Fact('A','r','B',start=0,end=10)
        self.assertTrue(entails([f],[replace(f,start=9,end=10)],Rules()))
        self.assertFalse(entails([f],[replace(f,start=10,end=11)],Rules()))
    def test_R10_no_source_proof(self):
        g=fixture();g.seal([]);q=Fact('A','r','B');r=Rules()
        p=Proof((q,),(),{},(Step(q,'SOURCE'),),r.fingerprint)
        self.assertFalse(verify_submission(p,bind_receipts(p,g),g,[q],r).supported)
    def test_R11_cycle_has_no_arbitrary_support(self):
        fs=[Fact('A','r','X'),Fact('X','r','A')]
        self.assertFalse(entails(fs,[Fact('A','r','B')],Rules(frozenset({'r'}))))
    def test_R14_inclusion_minimal_not_shortest(self):
        q=Fact('A','r','B');fs=[q,Fact('A','r','X'),Fact('X','r','B')]
        self.assertEqual(sorted(map(len,minimal_routes(fs,[q],Rules(frozenset({'r'}))))),[1,2])
    def test_R16_receipt_exact_span_and_wrong_goal(self):
        g=fixture();g.search('A B');g.open('a');g.open('b');g.seal(['a','b']);q=Fact('A','r','B');r=Rules(frozenset({'r'}))
        ps,_=assemble([q],g.candidate_facts(),g.source_map(),r);p=ps[0];rc=bind_receipts(p,g)
        self.assertTrue(verify_submission(p,rc,g,[q],r).minimal_fact)
        bad=copy.deepcopy(rc);next(iter(bad['premises'].values()))['start']+=1
        with self.assertRaises(ValueError):verify_submission(p,bad,g,[q],r)
        with self.assertRaises(ValueError):verify_submission(p,rc,g,[Fact('A','other','B')],r)
    def test_five_baselines_budget_replay_and_trace(self):
        t=PublicInput('dev','A reaches B',('A','B'))
        for name,constructor in METHODS.items():
            signatures=[]
            for _ in range(2):
                g=fixture(2);p=Port(g);out=constructor().run(t,p,2)
                self.assertLessEqual(len(g.opened),2);self.assertEqual(set(out['candidates']),g.opened)
                self.assertTrue(g.verify_log());self.assertFalse(out['reference_complete_claim'])
                signatures.append((out,g.events))
                self.assertFalse(hasattr(p,'db'));self.assertFalse(hasattr(p,'facts'))
            self.assertEqual(*signatures,name)
    def test_rrf_handcheck_not_raw_score_comparison(self):
        order,scores=rrf([['a','b'],['b','c']]);self.assertEqual(order,['b','a','c'])
        self.assertAlmostEqual(scores['b'],1/62+1/61)
    def test_bfs_depth_order_and_multisource(self):
        t=PublicInput('dev','A reaches B',('A','B'))
        g=fixture(8);ObservedGraphSearch('multisource_bfs').run(t,Port(g),8)
        branches=[e for e in g.events if e['kind']=='method_action' and e.get('action')=='branch_created']
        self.assertEqual([(e['query'],e['depth']) for e in branches[:2]],[('A',0),('B',0)])
        depths=[e['depth'] for e in g.events if e.get('action')=='visit'];self.assertEqual(depths,sorted(depths))
    def test_query_limit_not_complete(self):
        g=fixture();o=METHODS['rrf_public']().run(PublicInput('dev','A reaches B',('A','B')),Port(g,max_queries=1),8)
        self.assertEqual(o['stop'],'QUERY_LIMIT');self.assertFalse(o['reference_complete_claim'])
    def test_proxy_rejects_unretrieved_and_stage2(self):
        g=fixture();p=Port(g)
        with self.assertRaises(AccessViolation):p.open('a')
        g=fixture();g.seal([])
        with self.assertRaises(AccessViolation):Port(g).search('A')
    def test_family_split_whole_variants_and_seed_stability(self):
        rows=[{'task_id':f'{h}-{f}-{i}','family_id':f'{h}-{f}','stratum':h} for h in ['h1','h2'] for f in range(8) for i in range(1+f%3)]
        a=split_families(rows);b=split_families(list(reversed(rows)))
        self.assertEqual({r['task_id']:r['split'] for r in a},{r['task_id']:r['split'] for r in b});self.assertTrue(validate_no_leak(a))
        a[-1]['split']='invalid_split'
        with self.assertRaises(ValueError):validate_no_leak(a)
    def test_family_cross_stratum_and_corpus_rejected(self):
        with self.assertRaises(ValueError):split_families([{'task_id':'a','family_id':'f','stratum':'h1'},{'task_id':'b','family_id':'f','stratum':'h2'}])
        with self.assertRaises(ValueError):validate_no_leak([{'family_id':'a','corpus_id':'c','split':'development'},{'family_id':'b','corpus_id':'c','split':'heldout'}])
    def test_exact_task_quotas_do_not_split_unequal_families(self):
        rows=[{'task_id':f'{f}-{i}','family_id':f} for f,n in [('a',1),('b',2),('c',3),('d',2)] for i in range(n)]
        out=split_exact_task_quotas(rows,(2,2,4));self.assertTrue(validate_no_leak(out))
        self.assertEqual([sum(r['split']==s for r in out) for s in ('development','validation','heldout')],[2,2,4])
        with self.assertRaises(ValueError):split_exact_task_quotas([{'task_id':str(i),'family_id':'f'} for i in range(4)],(1,1,2))
    def test_task_seed_mean_and_failure_in_denominator(self):
        rows=[{'task_id':'t','family_id':'f','stratum':'h','truth_complete':True,'K':16,'method':m,'algorithm_seed':s,'SR_route_proof_adjusted':v} for m,values in [('new',[1,0,1]),('old',[0,0,0])] for s,v in enumerate(values)]
        d=paired_differences(rows,'new','old',16,[0,1,2]);self.assertAlmostEqual(d[0]['difference'],2/3)
        with self.assertRaises(ValueError):paired_differences(rows[:-1],'new','old',16,[0,1,2])
        rows[0]['SR_route_proof_adjusted']=None
        with self.assertRaises(ValueError):paired_differences(rows,'new','old',16,[0,1,2])
    def test_formal_gate_and_manifest_hash(self):
        with self.assertRaises(PermissionError):require_formal_ready({'parameters_approved':True})
        t={'task_id':'dev','family_id':'f','split':'development'};a=make_run(t,{'method_id':'bm25'},4,0);b=make_run(t,{'method_id':'bm25'},8,0)
        self.assertNotEqual(a['experiment_id'],b['experiment_id']);self.assertIn('BLOCKED',a['status'])
    def test_heterogeneous_repetition_and_missing_whole_task(self):
        common={'task_id':'t','family_id':'f','stratum':'h','truth_complete':True,'K':16}
        rows=[{**common,'method':m,'algorithm_seed':s,'SR_route_proof_adjusted':v} for m,ss in [('new',[(13,1),(17,0),(29,1)]),('old',[(13,.5)])] for s,v in ss]
        plan=[{k:common[k] for k in ('task_id','family_id','stratum','truth_complete')}]
        d=paired_differences(rows,'new','old',16,{'new':[13,17,29],'old':[13]},planned_tasks=plan)
        self.assertAlmostEqual(d[0]['difference'],1/6)
        with self.assertRaises(ValueError):paired_differences(rows,'new','old',16,{'new':[13,17,29],'old':[13]},planned_tasks=plan+[{**plan[0],'task_id':'missing-both-methods'}])

if __name__=='__main__':unittest.main()
