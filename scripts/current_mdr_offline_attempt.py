"""Real author encoder init attempt, offline only, no untrained proxy scoring."""
import os,sys,importlib.util
from pathlib import Path
from types import SimpleNamespace
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
p=Path(__file__).resolve().parents[1]/'evidence/recovery-current-20261024/mdr_model.py';spec=importlib.util.spec_from_file_location('official_mdr',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from transformers import RobertaConfig
m.RobertaRetriever(RobertaConfig(),SimpleNamespace(model_name='roberta-base'))
raise RuntimeError('NO_TRAINED_MDR_CHECKPOINT_WAS_ADMITTED')
