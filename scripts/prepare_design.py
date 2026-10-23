"""Save planned schedules and prompt-only benchmark views. No inference or execution."""
from pathlib import Path
import random
from no_mistakes.benchmarks import load_benchmark
from no_mistakes.config import load_config
from no_mistakes.jobs import schedule
from no_mistakes.prompts import digest
from no_mistakes.storage import write_json

c=load_config('configs/main.yaml')
tasks,metadata,_=load_benchmark(c['benchmark'],c['benchmark_version'])
selected=random.Random(c['pilot_seed']).sample(sorted(tasks),c['pilot_tasks'])
write_json('data/manifests/humaneval-prompts.json',tasks)
write_json('data/manifests/design.json',dict(status='planned_only_no_generations',config_hash=digest(c),
    benchmark=metadata,main_jobs=schedule(tasks,c['repetitions'],c['order_seed']),
    pilot_task_ids=sorted(selected),pilot_jobs=schedule(selected,1,c['order_seed']),
    expected_main_generations=len(tasks)*10*c['repetitions']))
print('Saved design evidence only; no pilot or main run has started.')
