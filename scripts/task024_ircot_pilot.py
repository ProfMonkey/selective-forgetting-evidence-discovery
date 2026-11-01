"""Real pinned-model/official-participant development execution, not full paper reproduction."""
import argparse
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import resource
import sqlite3
import sys
import time
import traceback
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts'), str(ROOT / 'research/task-024')]
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', OMP_NUM_THREADS='2')
from evidence_platform.protocol_r3.core import Fact, digest
from evidence_platform.protocol_r3.baselines import PublicInput, ObservedGraphSearch, Port
from evidence_platform.protocol_r3.native_ircot import NativeBudgetedIRCoT
from evidence_platform.protocol_r3.structured_scope import rules_for, execute_in_scope
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.witness import RunnerWitness
from current_matrix import replay
import cell_oracle


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def build_data(path):
    def entity(name):
        return 'Entity' + hashlib.sha256(('task024-' + name).encode()).hexdigest()[:16]
    tasks, records = [], {}
    for kind in ['direct', 'two_route']:
        a, b, x, y = [entity(kind + '-' + role) for role in 'abxy']
        atoms = [Fact(a, 'link', b, end=1)] if kind == 'direct' else [
            Fact(a, 'link', x, end=1), Fact(x, 'link', b, end=1),
            Fact(a, 'edge', y, end=1), Fact(y, 'link', b, end=1)]
        # Distractors are authored before any method result and remain in every denominator.
        atoms += [Fact(a, 'link', entity(kind + '-decoy-' + str(i)), end=1) for i in range(4)]
        for i, fact in enumerate(atoms):
            records['m' + digest([kind, i])[:24]] = [fact]
        goal = Fact(a, 'link', b, end=1)
        tasks.append({'id': 'task024-' + kind, 'kind': kind, 'goal': asdict(goal), 'query': a + ' reaches ' + b, 'endpoints': [a, b]})
    while len(records) < 10000:
        i = len(records)
        records['m' + digest(['noise', i])[:24]] = [Fact(entity('noise-a-' + str(i)), 'link', entity('noise-b-' + str(i)), end=1)]
    texts = {mid: ''.join(json.dumps(asdict(f), sort_keys=True) + '\n' for f in fs) for mid, fs in records.items()}
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)')
    db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    db.executemany('INSERT INTO bodies VALUES(?,?)', texts.items())
    db.executemany('INSERT INTO docs VALUES(?,?)', texts.items())
    db.commit()
    return db, tasks, records, texts


def reference(records, goal):
    # Independent connected-component selection; no declared gold IDs are used.
    entities = {goal.subject, goal.object}
    while True:
        expanded = entities | {v for fs in records.values() for f in fs
                               if f.subject in entities or f.object in entities for v in (f.subject, f.object)}
        if expanded == entities:
            break
        entities = expanded
    selected = {mid: fs for mid, fs in records.items() if any(f.subject in entities or f.object in entities for f in fs)}
    wire = {mid: [asdict(f) for f in fs] for mid, fs in selected.items()}
    result = {'split': 'development', 'records': records, 'groups': {mid: mid for mid in records}}
    for label, target in [('positive', goal), ('negative', replace(goal, polarity=-1))]:
        supports = cell_oracle.minimal_supports(wire, [asdict(target)])
        routes = {frozenset(f.key for mid in support for f in selected[mid]) for support in supports}
        result[label] = {'complete': True, 'routes': routes, 'ids': set().union(*supports) if supports else set()}
    return result


def main(model_dir, output):
    if output.exists():
        raise FileExistsError('NO_OVERWRITE')
    output.mkdir(parents=True)
    started = time.monotonic()
    try:
        import torch
        import transformers
        import spacy
        from transformers import AutoTokenizer, T5ForConditionalGeneration
        torch.set_num_threads(2)
        torch.set_num_interop_threads(1)
        os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:2])
        assert sha(model_dir / 'model.safetensors') == '1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8'
        vendor = (ROOT / 'vendor/ircot/ircot.py').read_bytes()
        assert hashlib.sha1(b'blob ' + str(len(vendor)).encode() + b'\0' + vendor).hexdigest() == 'a7afac56aac53f9f1ae66a9a5a315e6263bcc4e1'
        catalog = json.loads((ROOT / 'configs/structured-finite-v1/CATALOG.json').read_text())
        rules = rules_for(catalog)
        db, tasks, records, texts = build_data(output / 'development.sqlite')
        execution_id = uuid.uuid4().hex
        plan = {'status': 'FROZEN_BEFORE_MODEL_RESULTS', 'execution_id': execution_id, 'scope': 'DEVELOPMENT_MECHANISM_ADMISSION_NOT_CONFIRMATION',
                'N': len(records), 'tasks': tasks, 'K': [4, 8, 16, 32, 64], 'seed': 0,
                'methods': ['official_participants_flan_base_budgeted', 'rank_best'],
                'model': 'google/flan-t5-base', 'revision': '7bcac572ce56db69c1ea7c8af255c5d7c9672fc2',
                'weights_sha256': sha(model_dir / 'model.safetensors'), 'official_commit': NativeBudgetedIRCoT.official_commit,
                'vendor_sha256': hashlib.sha256(vendor).hexdigest(), 'torch': torch.__version__, 'transformers': transformers.__version__,
                'spacy': spacy.__version__, 'spacy_model': spacy.load('en_core_web_sm').meta['version'],
                'context_limit_tokens': 4096, 'max_new_tokens': 128, 'temperature': 0,
                'native_sentence_cap': 10, 'native_paragraph_cap': 15, 'retrieval_per_step': 6,
                'dataset_content_hash': digest(texts), 'sqlite_sha256': sha(output / 'development.sqlite'),
                'catalog_hash': digest(catalog), 'rule_fingerprint': rules.fingerprint,
                'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in sorted((ROOT / 'src').rglob('*.py'))},
                'adaptations': ['SQLite FTS instead of Elasticsearch', 'two authored structured tasks, not official benchmark',
                                'one fixed official demonstration rather than full few-shot set', 'paid-body rendering to explicit text',
                                'local greedy FLAN base backend, 4096 input/128 output caps', 'unique-body cap can stop before generation',
                                'same common method-side proof assembler for both methods'],
                'full_native_paper_reproduction': False, 'formal_admission': False}
        write(output / 'FROZEN_PLAN.json', plan)
        tok = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        model = T5ForConditionalGeneration.from_pretrained(model_dir, local_files_only=True, use_safetensors=True).eval()
        calls, results, holder = [], [], {}
        def generate(*, prompt, source_ids, seed, identity, port):
            if not set(source_ids) <= set(port.opened):
                raise ValueError('MODEL_INPUT_WITHOUT_PAID_BODY')
            tokens = tok(prompt, return_tensors='pt')
            n = int(tokens.input_ids.shape[1])
            if n > plan['context_limit_tokens']:
                raise ValueError('NO_SILENT_TRUNCATION')
            before = time.monotonic()
            torch.manual_seed(seed)
            with torch.inference_mode():
                output_ids = model.generate(**tokens, max_new_tokens=plan['max_new_tokens'], do_sample=False)
            text = tok.decode(output_ids[0], skip_special_tokens=True)
            row = {'run_id': holder['run_id'], 'source_ids': source_ids, 'prompt': prompt, 'prompt_hash': digest(prompt),
                   'input_tokens': n, 'output_tokens': int(output_ids.shape[1]), 'generated_text': text,
                   'seconds': time.monotonic() - before, 'seed': seed}
            calls.append(row)
            with (output / 'generations.jsonl').open('a') as f:
                f.write(json.dumps(row) + '\n'); f.flush(); os.fsync(f.fileno())
            return text
        class ModelMethod(NativeBudgetedIRCoT):
            def run(self, task, port, K, seed=0):
                holder['port'] = port
                return super().run(task, port, K, seed)
        def official_generator(*, prompt, source_ids, seed, identity, port):
            if port is not holder['port']:
                raise ValueError('MODEL_PORT_BINDING')
            return generate(prompt=prompt, source_ids=source_ids, seed=seed, identity=identity, port=port)
        annotation = {'version': 'structured-annotation-1', 'completeness': 'DECLARED_SCHEMA_ONLY', 'origin': 'AUTHORED_STRUCTURED_INPUT'}
        for task in tasks:
            goal = Fact(**task['goal'])
            ref = reference(records, goal)
            interpretations = {'version': 'public-interpretations-1', 'parser_version': 'authored-structured-1',
                               'adjudication_reason': 'Fixed canonical target before method execution',
                               'alternatives': [{'id': 'canonical', 'goals': [asdict(goal)]}]}
            task_hash = digest({'catalog_hash': digest(catalog), 'goals': [asdict(goal)],
                                'records': {mid: [asdict(f) for f in fs] for mid, fs in records.items()},
                                'source_texts': texts, 'interpretations': interpretations, 'annotation': annotation})
            reg = {'version': 'public-refutations-1', 'target_hash': digest([asdict(goal)]), 'rule_fingerprint': rules.fingerprint,
                   'claims': [{'id': 'negative-point', 'scope': 'point', 'goals': [asdict(replace(goal, polarity=-1))]}]}
            for K in plan['K']:
                for name in plan['methods']:
                    rid = 'task024-' + execution_id + '-' + task['id'] + '-' + name + '-K' + str(K)
                    case = output / rid; case.mkdir()
                    holder['run_id'] = rid
                    identity = dict(run_id=rid, task_id=task['id'], method=name, config_hash=digest(plan),
                                    data_hash=digest(texts), protocol_hash=digest(catalog))
                    method = ModelMethod(official_generator, plan) if name == plan['methods'][0] else ObservedGraphSearch('rank_best')
                    before_calls = len(calls)
                    report = execute_in_scope(db, PublicInput(task['id'], task['query'], tuple(task['endpoints'])), [goal], method,
                                              K, 0, identity, ref, str(case / 'report.jsonl'), catalog=catalog,
                                              trusted_catalog_hash=digest(catalog), annotation=annotation, task_hash=task_hash,
                                              interpretations=interpretations, registry_path=case / 'registry.json',
                                              public_refutations=reg, trusted_refutation_hash=digest(reg))
                    commit_delivery(case / 'report.jsonl', case / 'report.json', report)
                    checked = replay(case / 'report.json', db, ref, case / 'registry.json')
                    row = {'run_id': rid, 'kind': task['kind'], 'method': name, 'K': K, 'opened': report['opened'],
                           'queries': report['retrieval_calls'], 'model_calls': len(calls) - before_calls,
                           'phase1_stop': report['phase1_stop'], 'phase2_stop': report['phase2_stop'],
                           'SR_open': report['metrics']['positive']['SR_route_open'], 'SR_proof': report['metrics']['positive']['SR_route_proof'],
                           'independent_replay': checked, 'formal_admission': False}
                    results.append(row)
                    with (output / 'PROGRESS.jsonl').open('a') as f:
                        f.write(json.dumps(row) + '\n'); f.flush(); os.fsync(f.fileno())
                    print(json.dumps(row), flush=True)
        db.close()
        write(output / 'RESULTS.json', results)
        summary = {'status': 'COMPLETED_DEVELOPMENT', 'planned_cells': 20, 'executed_cells': len(results),
                   'model_calls': len(calls), 'seconds': time.monotonic() - started,
                   'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                   'phase_failures': sum(r['phase1_stop'] != 'COMPLETED' or r['phase2_stop'] != 'COMPLETED' for r in results),
                   'full_native_paper_reproduction': False, 'formal_admission': False, 'superiority_claim': False}
        write(output / 'SUMMARY.json', summary)
        print(json.dumps(summary), flush=True)
    except BaseException:
        (output / 'FAILURE.txt').write_text(traceback.format_exc())
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.model_dir.resolve(), args.output.resolve())
