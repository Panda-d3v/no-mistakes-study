from pathlib import Path
import yaml

ROOT_KEYS = set('model benchmark benchmark_version ollama_url options think stream repetitions pilot_tasks pilot_seed order_seed bootstrap_seed bootstrap_draws permutation_seed permutation_draws request_timeout_seconds retry_delays_seconds sandbox'.split())

def load_config(path):
    c = yaml.safe_load(Path(path).read_text())
    validate(c)
    return c

def validate(c):
    if set(c) != ROOT_KEYS:
        raise ValueError(f"Configuration keys mismatch: {set(c) ^ ROOT_KEYS}")
    if not isinstance(c['model'], str) or ':' not in c['model'] or c['model'].endswith(':latest'):
        raise ValueError('Explicit non-latest model tag required')
    if c['benchmark'] not in ('humaneval', 'mbpp'):
        raise ValueError('Unsupported benchmark')
    if not c['ollama_url'].rstrip('/') in ('http://localhost:11434', 'http://127.0.0.1:11434'):
        raise ValueError('Primary protocol requires local Ollama')
    if type(c['think']) is not bool or c['stream'] is not False:
        raise ValueError('Explicit boolean think and stream:false required')
    if type(c['repetitions']) is not int or not 1 <= c['repetitions'] <= 3:
        raise ValueError('repetitions must be 1..3; reductions require a recorded pilot decision')
    if type(c['pilot_tasks']) is not int or not 8 <= c['pilot_tasks'] <= 12:
        raise ValueError('pilot_tasks must be 8..12')
    if set(c['options']) != {'temperature','top_p','num_ctx','num_predict'}:
        raise ValueError('Unexpected inference options')
    expected_options = dict(temperature=.2, top_p=.95,
        num_ctx=16384 if c['think'] else 8192, num_predict=8192 if c['think'] else 1024)
    if c['options'] != expected_options:
        raise ValueError('Inference settings must match the declared thinking/non-thinking protocol')
    for k in ['bootstrap_draws','permutation_draws','request_timeout_seconds']:
        if type(c[k]) is not int or c[k] <= 0:
            raise ValueError(f'{k} must be a positive integer')
    for k in ['pilot_seed','order_seed','bootstrap_seed','permutation_seed']:
        if type(c[k]) is not int or c[k] < 0:
            raise ValueError(f'{k} must be a nonnegative integer')
    if c['bootstrap_draws'] != 10000:
        raise ValueError('Protocol requires 10,000 bootstrap draws')
    if not isinstance(c['retry_delays_seconds'], list) or any(type(x) not in (int,float) or x < 0 or x > 60 for x in c['retry_delays_seconds']):
        raise ValueError('Invalid retry schedule')
    if set(c['sandbox']) != {'image','memory','cpus','pids','wall_seconds','min_time_limit','gt_time_limit_factor'}:
        raise ValueError('Unexpected sandbox settings')
    for k in ['cpus','pids','wall_seconds','min_time_limit','gt_time_limit_factor']:
        if c['sandbox'][k] <= 0:
            raise ValueError(f'Invalid sandbox {k}')
