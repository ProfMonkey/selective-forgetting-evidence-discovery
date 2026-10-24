"""Freeze every scientific choice before execution; reject unknown fields."""
from dataclasses import dataclass,field
from pathlib import Path
from .contracts.schemas import Model,IndexProtocol
from .contracts.constants import SCALES,VERSIONS,ProtocolError
from .util import digest,read_json,canonical
@dataclass
class ExperimentConfig(Model):
    experiment_id: str
    dataset_scales: list[int]
    open_budgets: list[int]
    seeds: list[int]
    task_split: str = 'heldout_test'
    experiment_type: str = 'search_only'
    timeout_ms: int = 5000
    query_limit_count: int = 100
    timeout_scoring: str = 'zero'
    aggregation: str = 'task_macro_mean_population_sd_seed_min_max'
    metric_version: str = VERSIONS['metric']
    method_name: str = 'DummySearchMethod'
    method_version: str = '1.0.0'
    method_parameters: dict[str,int] = field(default_factory=dict)
    dataset_purpose: str = 'interface_acceptance'
    dataset_mode: str = 'throughput'
    index_protocol: IndexProtocol = field(default_factory=IndexProtocol)
    def __post_init__(self):
        super().__post_init__()
        if not self.experiment_id or not self.dataset_scales or not set(self.dataset_scales)<=set(SCALES):raise ProtocolError('CONFIG_SCALES')
        for values in (self.dataset_scales,self.open_budgets,self.seeds):
            if not values or len(values)!=len(set(values)):raise ProtocolError('CONFIG_EMPTY_DUPLICATE')
        if min(self.open_budgets)<0 or self.timeout_ms<=0 or self.query_limit_count<=0:raise ProtocolError('CONFIG_LIMIT')
        if self.task_split not in ('development','validation','heldout_test') or self.experiment_type!='search_only':raise ProtocolError('CONFIG_SCOPE')
        from .methods.registry import resolve
        identity,_=resolve(self.method_name,self.method_version,self.method_parameters)
        self.method_parameters=identity.parameters
        if self.dataset_mode not in ('throughput','controlled_noise','mechanism_controlled_v1'):raise ProtocolError('DATASET_MODE')
        if self.dataset_purpose not in ('interface_acceptance','method_evaluation'):raise ProtocolError('DATASET_PURPOSE')
        if self.timeout_scoring!='zero' or self.aggregation!='task_macro_mean_population_sd_seed_min_max' or self.metric_version!=VERSIONS['metric']:raise ProtocolError('CONFIG_STATISTICS')

def freeze(config,filename):
    payload=config.to_dict(); envelope={'config':payload,'config_sha256':digest(payload)}
    with Path(filename).open('xb') as f:f.write(canonical(envelope))
    return envelope

def load_frozen(filename):
    value=read_json(filename)
    if set(value)!={'config','config_sha256'} or digest(value['config'])!=value['config_sha256']:raise ProtocolError('FROZEN_HASH')
    config=ExperimentConfig.from_dict(value['config'])
    return config,value['config_sha256']
