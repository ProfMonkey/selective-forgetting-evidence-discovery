"""Independently pinned exact structured quotation certificates.
No general natural-language entailment or newly invented rule derivations.
Source reader is evaluator-only, never given to the method Port.
"""
import json,copy
from .core import Fact,digest

class SummaryUnjudged(ValueError):pass

class SummaryRegistry:
    def __init__(self,certificates,*,trusted_hashes,source_reader,data_hash,ai_review_registry=None):
        self._certs=copy.deepcopy(certificates);self._pins=dict(trusted_hashes)
        self._read=source_reader;self.data_hash=data_hash;self.ai_review_registry=ai_review_registry
        self.fingerprint=digest({'pins':self._pins,'data_hash':data_hash,'version':'summary-quote-1',**({'ai_review_registry':ai_review_registry.fingerprint} if ai_review_registry is not None else {})})
    def receipt(self,fact,source,event):
        if event.get('kind')!='offline_summary_exposure':raise ValueError('NOT_SUMMARY_EXPOSURE')
        if source not in event.get('origins',{}).get(fact.key,[]):raise ValueError('SUMMARY_SOURCE_NOT_DECLARED')
        key=digest([event['summary_id'],fact.key,source]);cert=self._certs.get(key)
        if cert is None:raise SummaryUnjudged('MISSING_SUMMARY_SOURCE_CERTIFICATE')
        if self._pins.get(key)!=digest(cert):raise ValueError('UNTRUSTED_SUMMARY_CERTIFICATE')
        if cert.get('version')!='summary-quote-1' or cert.get('data_hash')!=self.data_hash:raise ValueError('SUMMARY_CERTIFICATE_VERSION_OR_DATA')
        if (cert.get('summary_id'),cert.get('fact_key'),cert.get('source_id'))!=(event['summary_id'],fact.key,source):raise ValueError('SUMMARY_CERTIFICATE_BINDING')
        semantic_kind=cert.get('semantic_kind')
        if semantic_kind not in ('exact_structured_quote','independently_adjudicated_entailment','ai_reviewed_entailment_v1'):raise SummaryUnjudged('GENERAL_SUMMARY_ENTAILMENT_NOT_IMPLEMENTED')
        text=self._read(source)
        if not isinstance(text,str) or digest(text)!=cert.get('source_hash'):raise ValueError('SOURCE_HASH_MISMATCH')
        lo,hi=cert.get('start'),cert.get('end')
        if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=len(text):raise ValueError('SOURCE_SPAN')
        quoted=text[lo:hi]
        if digest(quoted)!=cert.get('span_hash'):raise ValueError('SPAN_HASH_MISMATCH')
        review_evidence={}
        if semantic_kind=='exact_structured_quote':
            try:source_fact=Fact(**json.loads(quoted))
            except (TypeError,ValueError,json.JSONDecodeError) as e:raise SummaryUnjudged('NATURAL_LANGUAGE_ENTAILMENT_UNJUDGED') from e
            if source_fact.key!=fact.key:raise ValueError('SUMMARY_NOT_ENTAILED_BY_QUOTED_FACT')
        elif semantic_kind=='ai_reviewed_entailment_v1':
            if self.ai_review_registry is None:raise SummaryUnjudged('AI_REVIEW_REGISTRY_REQUIRED')
            checked=self.ai_review_registry.check(cert.get('ai_review_key'),expected_fact=fact,summary_content_hash=digest(event['content']),scope='development')
            if checked['source_id']!=source or checked['source_hash']!=cert['source_hash'] or not any(s['start']==lo and s['end']==hi and s['hash']==cert['span_hash'] for s in checked['support_spans']):raise ValueError('AI_SUMMARY_SOURCE_SPAN_BINDING')
            if not checked['semantic_verified']:raise SummaryUnjudged('AI_SEMANTIC_SUPPORT_UNJUDGED')
            review_evidence={'semantic_evidence':'AI_REVIEW_WITH_DETERMINISTIC_VERIFICATION','review_provenance_type':checked['review_provenance_type'],'ai_review_certificate_hash':checked['certificate_hash'],'ai_registry_fingerprint':checked['registry_fingerprint'],'real_annotation_evidence':False,'formal_eligible':checked['formal_eligible']}
        else:
            if self.ai_review_registry is not None:raise SummaryUnjudged('LEGACY_REVIEW_NOT_CURRENT_AI_POLICY_MIGRATE_EXPLICITLY')
            from .approved_operations import check_reviews
            review=cert.get('review')
            if not review:raise SummaryUnjudged('MISSING_INDEPENDENT_REVIEW')
            item=digest({'source_hash':cert['source_hash'],'span_hash':cert['span_hash'],'fact_key':fact.key,'summary_content_hash':digest(event['content'])})
            if review.get('item_hash')!=item:raise ValueError('REVIEW_ITEM_BINDING')
            # The enclosing externally pinned certificate binds the review record.
            # Reviewer identity authenticity still requires external annotation governance.
            checked=check_reviews(review,trusted_hash=digest(review))
            if checked['decision']!='SUPPORTED':raise SummaryUnjudged('INDEPENDENT_REVIEW_NOT_SUPPORTED')
            review_evidence={'semantic_evidence':'INDEPENDENT_REVIEW_RECORD','real_annotation_evidence':checked['real_annotation_evidence'],'annotation_version':review['annotation_version']}
        offset=0;found=None
        for line in event['content'].splitlines(keepends=True):
            try:match=Fact(**json.loads(line)).key==fact.key
            except (TypeError,ValueError,json.JSONDecodeError):match=False
            if match:found=(offset,offset+len(line));break
            offset+=len(line)
        if found is None:raise ValueError('FACT_NOT_ACTUALLY_VISIBLE_IN_SUMMARY')
        return {'kind':'summary_quote','source':source,'fact_key':fact.key,'summary_id':event['summary_id'],
                'event_id':event['seq'],'event_hash':event['hash'],'summary_start':found[0],'summary_end':found[1],
                'origin_start':lo,'origin_end':hi,'origin_content_hash':cert['span_hash'],
                'certificate_key':key,'certificate_hash':digest(cert),'registry_fingerprint':self.fingerprint,
                'component':'trusted_offline_summary','phase':event['phase'],**review_evidence}
