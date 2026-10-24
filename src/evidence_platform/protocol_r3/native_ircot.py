"""Official IRCoT participants with explicit local generation/retrieval connectors.

Unchanged author AST: retriever -> CoT (disable_exit=True) -> exit controller.
This is a budget/task/backend adaptation, not the author's full ES benchmark.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import random
import re
import time
from functools import lru_cache
from types import SimpleNamespace
from typing import List


class Data(dict):
    def add_answer(self, value):
        self.setdefault('_answers', []).append(value)

    def get_last_answer(self):
        return self['_answers'][-1].answer


class State:
    def __init__(self, value):
        self.data = value
        self.next = 'retrieve'

    def copy(self):
        return copy.deepcopy(self)


class NativeBudgetedIRCoT:
    version = 'official-participants-budgeted-1'
    official_commit = '3c1820f698eea5eeddb4fba3c56b64c961e063e4'

    def __init__(self, generator, identity, *, render=True, root=None):
        import ftfy
        from rapidfuzz import fuzz
        self.root = Path(root) if root else Path(__file__).resolve().parents[3]
        self.generator = generator
        self.identity = identity
        self.render = render
        self.port = None
        self.K = None
        self.labels = {}
        self.bodies = {}
        self.model_sources = []
        self.seed = 0
        self.halted = False
        source = self.root / 'vendor/ircot/ircot.py'
        self.source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
        selected = []
        wanted = {'RetrieveAndResetParagraphsParticipant', 'StepByStepCOTGenParticipant', 'StepByStepExitControllerParticipant'}
        for node in ast.parse(source.read_text()).body:
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.ClassDef) and node.name in wanted:
                selected.append(node)
        adapter = self

        class LocalGenerator:
            def __init__(self, **kw):
                pass

            def generate_text_sequence(self, prompt):
                sources = tuple(adapter.model_sources)
                if not set(sources) <= set(adapter.port.opened):
                    raise ValueError('MODEL_INPUT_WITHOUT_PAID_EXPOSURE')
                return [(adapter.generator(prompt=prompt, source_ids=sources, seed=adapter.seed,
                                           identity=adapter.identity, port=adapter.port), 0)]

        class ForbiddenPaidBackend:
            def __init__(self, **kw):
                raise RuntimeError('PAID_API_DISABLED')

        ns = {'re':re, 'copy':copy, 'json':json, 'time':time, 'List':List,
              'lru_cache':lru_cache, 'random':random.Random(100), 'requests':None,
              'fuzz':fuzz, 'ftfy':ftfy, 'hashlib':hashlib, 'ParticipantModel':object,
              'GPT3Generator':ForbiddenPaidBackend, 'LLMClientGenerator':LocalGenerator,
              'QuestionAnsweringStep':SimpleNamespace, 'QuestionGenerationStep':SimpleNamespace,
              'Task':SimpleNamespace, 'read_prompt':lambda **kw:Path(kw['file_path']).read_text()}
        pid_source = self.root / 'vendor/ircot/dataset_readers.py'
        pid_node = next(n for n in ast.parse(pid_source.read_text()).body
                        if isinstance(n, ast.FunctionDef) and n.name == 'get_pid_for_title_paragraph_text')
        exec(compile(ast.Module(body=[pid_node], type_ignores=[]), str(pid_source), 'exec'), ns)
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(source), 'exec'), ns)
        ns['safe_post_request'] = self.retrieve
        self.ns = ns
        self.retriever = ns['RetrieveAndResetParagraphsParticipant'](
            retrieval_type='bm25', retriever_host='local', retriever_port=0,
            retrieval_count=6, query_source='question_or_last_generated_sentence',
            cumulate_titles=True, source_corpus_name='paid-local-corpus',
            document_type='title_paragraph_text', global_max_num_paras=15, next_model='cot')
        self.cot = ns['StepByStepCOTGenParticipant'](
            prompt_file=str(self.root/'configs/final-execution-20261023/official-one-demonstration.txt'),
            gen_model='llm_api', add_context=True, max_num_sentences=10,
            disable_exit=True, terminal_return_type=None, next_model='exit',
            question_prefix='Answer the following question by reasoning step-by-step.\n')
        self.exit = ns['StepByStepExitControllerParticipant'](
            answer_extractor_regex=r'.* answer is:? (.*)\.?', terminal_return_type='pids',
            max_num_sentences=10, global_max_num_paras=15, next_model='retrieve')

    def label_text(self, text):
        for raw, label in self.labels.items():
            text = text.replace(raw, label)
        return text

    def query_text(self, text):
        reverse = {v:k for k,v in self.labels.items()}
        return re.sub(r'(?i)\bentity[_ ](\d+)\b',
                      lambda m:reverse.get('entity_'+m[1], m[0]), text)

    def render_body(self, raw):
        if not self.render:
            return raw
        facts = [json.loads(line) for line in raw.splitlines() if line.strip()]
        for fact in facts:
            for entity in (fact['subject'], fact['object']):
                if entity not in self.labels:
                    self.labels[entity] = 'entity_' + str(len(self.labels)+1)
        return '\n'.join(
            self.labels[f['subject']]+' '+f['relation']+' '+self.labels[f['object']]
            +'; polarity='+str(f['polarity'])+'; time=['+str(f['start'])+','+str(f['end'])
            +'); context='+f['context']+'; time_kind='+f['time_kind'] for f in facts)

    def retrieve(self, url, params):
        query = self.query_text(params['query_text']) if self.render else params['query_text']
        hits = self.port.search(query, params['max_hits_count'], 0)
        returned = []
        for hit in hits:
            mid = hit['memory_id']
            if mid not in self.bodies:
                if len(self.port.opened) >= self.K:
                    continue
                self.bodies[mid] = self.render_body(self.port.open(mid))
            returned.append({'title':mid, 'paragraph_text':self.bodies[mid],
                             'corpus_name':'paid-local-corpus', 'id':mid})
        return SimpleNamespace(ok=True, json=lambda:{'retrieval':returned})

    def run(self, task, port, K, seed=0):
        self.port, self.K, self.seed = port, K, seed
        self.bodies = {}
        self.labels = {x:'entity_'+str(i+1) for i,x in enumerate(task.endpoints)}
        question = self.label_text(task.query) if self.render else task.query
        state = State(Data(question=question, titles=[], paras=[], metadata={}))
        port.trace(action='official_core_binding', official_commit=self.official_commit,
                   source_sha256=self.source_sha256, render=self.render,
                   budget_adapter='stop after acquisition when unique body budget exhausted')
        reason = 'NATIVE_REASONING_LIMIT'
        for step in range(11):
            state = self.retriever.query(state)
            self.model_sources = list(state.data['titles'])
            if len(port.opened) >= K:
                reason = 'BODY_BUDGET'
                break
            state = self.cot.query(state)
            state = self.exit.query(state)
            port.trace(action='official_core_step', step=step,
                       selected_sources=list(state.data['titles']),
                       generated_sentences=list(state.data.get('generated_sentences',[])),
                       native_next=state.next)
            if state.next == '[EOQ]':
                reason = 'NATIVE_EXIT_CONTROLLER'
                break
        port.trace(action='stop', reason=reason, reference_complete_claim=False,
                   native_paragraph_cap=15, native_sentences=10)
        return {'candidates':list(state.data['titles']), 'stop':reason,
                'reference_complete_claim':False}
