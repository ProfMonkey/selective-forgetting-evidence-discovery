"""Prospective finite structured-domain admission; never upgrades formal gates."""
from dataclasses import asdict
import json
from .core import Fact, Rules, digest
from .claims import check_interpretation

VERSION = 'structured-finite-v1'


def rules_for(catalog):
    if catalog.get('version') != VERSION:
        raise ValueError('STRUCTURED_SCOPE_VERSION')
    if catalog.get('timeless_relations') != [] or catalog.get('unbounded_relations') != []:
        raise ValueError('SCOPE_V1_FINITE_TIME_ONLY')
    if (catalog.get('fact_relations') != ['link', 'inverse_link', 'alias', 'edge']
            or catalog.get('goal_relations') != ['link']
            or catalog.get('time_domain') != 'UTC_INTEGER_SECOND_HALF_OPEN_FINITE'
            or type(catalog.get('alias')) is not bool):
        raise ValueError('STRUCTURED_RELATION_CATALOG')
    if (catalog.get('transitive'), catalog.get('inverse'), catalog.get('conversions'),
            catalog.get('alias'), catalog.get('interval_coverage')) != (
            ['link'], [['inverse_link', 'link']], [['edge', 'link']], True, ['link']):
        raise ValueError('STRUCTURED_RELATION_CATALOG')
    return Rules(frozenset({'link'}), (('inverse_link', 'link'),), (('edge', 'link'),),
                 True, frozenset({'link'}), version=VERSION)


def validate_fact(fact, *, goal=False):
    if not isinstance(fact, Fact):
        raise ValueError('CANONICAL_FACT_REQUIRED')
    if any(type(v) is not str or not v for v in (fact.subject, fact.relation, fact.object, fact.context)):
        raise ValueError('STRUCTURED_ENTITY_SCHEMA')
    if type(fact.polarity) is not int or fact.polarity not in (-1, 1):
        raise ValueError('STRUCTURED_POLARITY')
    if fact.relation not in ({'link'} if goal else {'link', 'inverse_link', 'alias', 'edge'}):
        raise ValueError('OUTSIDE_RELATION_CATALOG')
    if fact.time_kind == 'unknown':
        return 'UNKNOWN'
    if fact.time_kind != 'interval' or type(fact.start) is not int or type(fact.end) is not int or fact.start >= fact.end:
        raise ValueError('SCOPE_V1_FINITE_TIME_ONLY')
    return 'KNOWN'


def validate_task(catalog, *, trusted_catalog_hash, goals, records, source_texts,
                  interpretations, annotation, expected_task_hash):
    """Trusted preflight, not method-visible data and not an NLP truth oracle.

    Annotation completeness is an explicit input declaration relative to the
    grammar; this function does not establish completeness of natural language.
    """
    if digest(catalog) != trusted_catalog_hash:
        raise ValueError('STRUCTURED_CATALOG_PIN')
    rules = rules_for(catalog)
    if not goals:
        raise ValueError('EMPTY_GOALS')
    for goal in goals:
        validate_fact(goal, goal=True)
    if set(records) != set(source_texts):
        raise ValueError('SOURCE_RECORD_SET')
    if any(type(mid) is not str or not mid for mid in records):
        raise ValueError('SOURCE_ID_SCHEMA')
    spans = []
    for mid, facts in records.items():
        for fact in facts:
            validate_fact(fact)
        text = source_texts[mid]
        if type(text) is not str:
            raise ValueError('SOURCE_TEXT_SCHEMA')
        decoded = []
        offset = 0
        for line in text.splitlines(keepends=True):
            if not line.strip():
                offset += len(line)
                continue
            try:
                wire = json.loads(line)
                if set(wire) != set(Fact.__dataclass_fields__):
                    raise ValueError('EXPLICIT_FACT_FIELDS_REQUIRED')
                fact = Fact(**wire)
                validate_fact(fact)
            except (ValueError, TypeError) as exc:
                raise ValueError('SOURCE_STRUCTURED_DECODER') from exc
            decoded.append(fact)
            spans.append({'source': mid, 'start': offset, 'end': offset + len(line),
                          'fact_hash': fact.key, 'content_hash': digest(line)})
            offset += len(line)
        if decoded != list(facts):
            raise ValueError('SOURCE_FACT_BINDING')
    if annotation != {'version': 'structured-annotation-1',
                       'completeness': 'DECLARED_SCHEMA_ONLY',
                       'origin': 'AUTHORED_STRUCTURED_INPUT'}:
        raise ValueError('ANNOTATION_CONTRACT')
    if interpretations is None:
        raise ValueError('EXPLICIT_INTERPRETATION_REQUIRED')
    interpretation = check_interpretation(interpretations, goals)
    # Every alternative must be in the same declared domain, including unselected ones.
    for alternative in interpretations.get('alternatives', []):
        for wire in alternative['goals'] + (alternative.get('explicit_negative_goals') or []):
            validate_fact(Fact(**wire), goal=True)
    bound = {'catalog_hash': trusted_catalog_hash, 'goals': [asdict(g) for g in goals],
             'records': {mid: [asdict(f) for f in fs] for mid, fs in records.items()},
             'source_texts': source_texts, 'interpretations': interpretations, 'annotation': annotation}
    if digest(bound) != expected_task_hash:
        raise ValueError('STRUCTURED_TASK_PIN')
    status = ('BLOCKED_UNKNOWN_TIME' if any(g.time_kind == 'unknown' for g in goals)
              else 'BLOCKED_' + interpretation['status'] if interpretation['status'] != 'EXPLICIT_SINGLE'
              else 'ADMITTED_STRUCTURED_DOMAIN')
    return {'version': VERSION, 'status': status, 'task_hash': expected_task_hash,
            'catalog_hash': trusted_catalog_hash, 'rule_fingerprint': rules.fingerprint,
            'spans': spans, 'interpretation': interpretation,
            'natural_language_complete': False, 'formal_experiment_authorized': False}


def execute_in_scope(db, public, goals, method, K, seed, identity, reference, log_path,
                     *, catalog, trusted_catalog_hash, annotation, task_hash,
                     interpretations, **kwargs):
    """Evaluator-owned preflight followed by the unchanged budgeted runner.

    Reads here belong to trusted reference validation, never to the method Port.
    This API is development/domain validation, not confirmatory authorization.
    """
    from .pipeline import execute
    if kwargs.get('_formal_context') is not None:
        raise PermissionError('SCOPE_DOES_NOT_AUTHORIZE_FORMAL_EXPERIMENT')
    texts = dict(db.execute('SELECT mid,text FROM bodies').fetchall())
    admission = validate_task(catalog, trusted_catalog_hash=trusted_catalog_hash,
                              goals=goals, records=reference['records'], source_texts=texts,
                              interpretations=interpretations, annotation=annotation,
                              expected_task_hash=task_hash)
    if identity['protocol_hash'] != trusted_catalog_hash or identity['data_hash'] != digest(texts):
        raise ValueError('STRUCTURED_RUN_IDENTITY_BINDING')
    if admission['status'] != 'ADMITTED_STRUCTURED_DOMAIN':
        return {'status': admission['status'], 'structured_scope': admission,
                'metrics': None, 'formal_admission': False}
    # All v1 rules preserve entity endpoints. A record in a disjoint undirected
    # component cannot support or refute any target. This evaluator-only
    # reduction keeps a 10k noise corpus out of the bounded exhaustive oracle;
    # methods still search the full DB and pay for every body they actually open.
    entities = {v for g in goals for v in (g.subject, g.object)}
    while True:
        expanded = entities | {v for fs in reference['records'].values() for f in fs
                               if f.subject in entities or f.object in entities for v in (f.subject, f.object)}
        if expanded == entities:
            break
        entities = expanded
    selected = {mid: fs for mid, fs in reference['records'].items()
                if any(f.subject in entities or f.object in entities for f in fs)}
    bounded_reference = {**reference, 'records': selected}
    report = execute(db, public, goals, rules_for(catalog), method, K, seed, identity,
                     bounded_reference, log_path, public_interpretations=interpretations, **kwargs)
    report['structured_scope'] = {k: v for k, v in admission.items() if k != 'spans'}
    report['structured_scope']['reference_component'] = {'full_records': len(reference['records']),
                                                       'selected_records': len(selected),
                                                       'selected_id_hash': digest(sorted(selected)),
                                                       'method_corpus_restricted': False}
    return report
