from no_mistakes.prompts import CONDITIONS

def synthetic_rows(tasks=12,reps=3,changed=None):
    """Unit-test fixture only. Never written as empirical results."""
    rows=[]
    for t in range(tasks):
        for c in CONDITIONS:
            for r in range(reps):
                correct=int((t+r)%3!=0)
                if changed and c.id in changed:correct=changed[c.id]
                rows.append(dict(task_id=f'Synthetic/{t}',condition_id=c.id,repetition=r,correct=correct,
                    syntax_valid=True,extraction_status='raw_python',base_test_status='pass' if correct else 'fail',
                    plus_test_status='pass' if correct else 'fail',failure_category=None if correct else 'wrong_answer_or_runtime',
                    truncated=False,code_length=30,output_tokens=20+t,generation_duration=1.))
    return rows
