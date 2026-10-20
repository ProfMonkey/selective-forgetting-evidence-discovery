import argparse
import json
from pathlib import Path
from .generator import generate,validate,plan
from .index import build_index
from .config import ExperimentConfig,freeze
from .execution import run_experiment
from .reporting import report
from .util import read_json

def main(argv=None):
    p=argparse.ArgumentParser(description='Evidence discovery platform and offline research tools')
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('generate','plan'):
        q=sub.add_parser(name);q.add_argument('size',type=int);q.add_argument('--seed',type=int,default=20261020);q.add_argument('--shard-size',type=int,default=257);q.add_argument('--mode',choices=['throughput','controlled_noise'],default='throughput');q.add_argument('--purpose',choices=['interface_acceptance','method_evaluation'],default='interface_acceptance')
        if name=='generate':
            q.add_argument('--output',type=Path,required=True);q.add_argument('--stop-after-shards',type=int)
            q.add_argument('--identifier-key-file',type=Path,help='private key file for exact regeneration; never include it in a public dataset bundle')
    for name in ('validate','index','report'):
        q=sub.add_parser(name);q.add_argument('folder',type=Path)
    q=sub.add_parser('replay');q.add_argument('folder',type=Path);q.add_argument('--datasets',type=Path,required=True)
    q=sub.add_parser('freeze');q.add_argument('config',type=Path);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('run');q.add_argument('frozen',type=Path);q.add_argument('--datasets',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('summarize');q.add_argument('folder',type=Path)
    q=sub.add_parser('diagnose');q.add_argument('folder',type=Path);q.add_argument('--output',type=Path,required=True);q.add_argument('--split',choices=['development','validation'],default='development');q.add_argument('--component-cap',type=int,default=18)
    args=p.parse_args(argv)
    if args.command=='generate':
        key=args.identifier_key_file.read_text().strip() if args.identifier_key_file else None
        value=generate(args.output,args.size,args.seed,args.shard_size,args.stop_after_shards,args.mode,args.purpose,key)
    elif args.command=='plan':value=plan(args.size,args.seed,args.shard_size,args.mode,args.purpose)
    elif args.command=='validate':value=validate(args.folder)
    elif args.command=='index':value=build_index(args.folder)
    elif args.command=='freeze':value=freeze(ExperimentConfig.from_dict(read_json(args.config)),args.output)
    elif args.command=='run':value={'run_directory':str(run_experiment(args.frozen,args.datasets,args.output))}
    elif args.command=='summarize':
        from .research_reporting import export_run
        value=export_run(args.folder)
    elif args.command=='diagnose':
        from .diagnostics import diagnose_dataset
        value=diagnose_dataset(args.folder,args.output,args.split,args.component_cap)
    elif args.command=='replay':
        from .replay import replay_verification
        value=replay_verification(args.folder,args.datasets)
    else:value=report(args.folder)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True))
    return 0
if __name__=='__main__':raise SystemExit(main())

