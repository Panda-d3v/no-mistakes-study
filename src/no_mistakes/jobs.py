import random
from .prompts import CONDITIONS, seed_for, digest

def schedule(tasks, repetitions, order_seed):
    jobs = [dict(job_id=digest([t,c.id,r])[:24], task_id=t, condition_id=c.id,
                 capitalization=c.capitalization, punctuation=c.punctuation,
                 repetition=r, seed=seed_for(t,r))
            for t in sorted(tasks) for c in CONDITIONS for r in range(repetitions)]
    random.Random(order_seed).shuffle(jobs)
    validate_jobs(jobs, tasks, repetitions)
    return jobs

def validate_jobs(jobs, tasks, repetitions):
    expected = {(t,c.id,r) for t in tasks for c in CONDITIONS for r in range(repetitions)}
    keys = [(j['task_id'],j['condition_id'],j['repetition']) for j in jobs]
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError('Duplicate, missing, or unexpected experimental jobs')
    if len({j['job_id'] for j in jobs}) != len(jobs):
        raise ValueError('Job ID collision')
    for j in jobs:
        if j['seed'] != seed_for(j['task_id'],j['repetition']):
            raise ValueError('Seed mismatch')
        if j['job_id'] != digest([j['task_id'],j['condition_id'],j['repetition']])[:24]:
            raise ValueError('Job identifier mismatch')
