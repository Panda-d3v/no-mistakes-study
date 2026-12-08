"""Statistics from saved binary results only. No model calls or solution execution."""
from pathlib import Path
import itertools
import json
import numpy as np
import pandas as pd
from .prompts import CONDITIONS
from .storage import read_json, write_json

IDS=[c.id for c in CONDITIONS]


def holm(pvalues):
    p=np.asarray(pvalues,dtype=float)
    order=np.argsort(p)
    adjusted=np.empty(len(p));running=0.
    for rank,i in enumerate(order):
        running=max(running,(len(p)-rank)*p[i])
        adjusted[i]=min(1.,running)
    return adjusted


def signflip(differences, seed, draws=100000):
    """Sharp label-exchangeability/symmetric paired-difference null, not just E[d]=0."""
    d=np.asarray(differences,dtype=float)
    if d.ndim!=1 or not len(d) or not np.isfinite(d).all():raise ValueError('Finite task differences required')
    observed=abs(d.mean())
    d=d[d!=0]
    if not len(d):return 1.
    # Zeros cancel identically and may be dropped without changing the statistic.
    threshold=observed*len(differences)
    if len(d)<=16:
        sums=np.asarray([abs(np.dot(signs,d)) for signs in itertools.product((-1,1),repeat=len(d))])
        return float(np.mean(sums>=threshold-1e-12))
    rng=np.random.default_rng(seed); extreme=0
    for start in range(0,draws,1000):
        n=min(1000,draws-start)
        signs=rng.integers(0,2,size=(n,len(d)))*2-1
        extreme+=int(np.count_nonzero(np.abs(signs@d)>=threshold-1e-12))
    return (extreme+1)/(draws+1)


def task_matrix(rows, expected_tasks, repetitions, condition_ids=None):
    ids=IDS if condition_ids is None else condition_ids
    frame=pd.DataFrame(rows)
    keys=['task_id','condition_id','repetition']
    if frame.duplicated(keys).any():raise ValueError('Duplicate generation rows')
    expected=set(itertools.product(expected_tasks,ids,range(repetitions)))
    actual=set(map(tuple,frame[keys].itertuples(index=False,name=None)))
    if actual!=expected:raise ValueError('Missing or unexpected experimental rows')
    if not frame['correct'].isin([0,1]).all():raise ValueError('Incomplete evaluations; inferential analysis refused')
    means=frame.groupby(['task_id','condition_id'],sort=True)['correct'].mean().unstack()
    return frame,means.reindex(index=sorted(expected_tasks),columns=ids).to_numpy(dtype=float)


def bootstrap_means(matrix, draws, seed):
    rng=np.random.default_rng(seed)
    n=matrix.shape[0]
    return np.concatenate([matrix[rng.integers(n,size=(min(200,draws-start),n))].mean(axis=1)
                           for start in range(0,draws,200)],axis=0)


def interval(values):
    return tuple(float(x) for x in np.quantile(values,[.025,.975]))


def infer(rows, expected_tasks, repetitions, config, condition_ids=None, exploratory=False):
    ids=IDS if condition_ids is None else condition_ids
    if not ids or ids!=[cid for cid in IDS if cid in ids]:raise ValueError('Conditions must be known, unique and in canonical order')
    frame,matrix=task_matrix(rows,expected_tasks,repetitions,ids)
    boots=bootstrap_means(matrix,config['bootstrap_draws'],config['bootstrap_seed'])
    means=matrix.mean(axis=0)
    summary=[]
    for i,c in enumerate(c for c in CONDITIONS if c.id in ids):
        f=frame[frame.condition_id==c.id]
        low,high=interval(boots[:,i])
        summary.append(dict(condition_id=c.id,suffix=c.suffix or '(baseline)',capitalization=c.capitalization,
            punctuation=c.punctuation,n_tasks=len(matrix),n_generations=len(f),correct=int(f.correct.sum()),
            pass_rate=float(means[i]),ci_low=low,ci_high=high,
            syntax_valid_rate=float(f.syntax_valid.mean()),format_failure_rate=float((f.extraction_status=='invalid').mean()),
            base_pass_rate=float((f.base_test_status=='pass').mean()),plus_pass_rate=float((f.plus_test_status=='pass').mean()),
            timeout_rate=float((f.failure_category=='execution_timeout').mean()),
            runtime_error_rate=None, # Official evaluator merges runtime exceptions and wrong outputs.
            unresolved_wrong_or_runtime_rate=float((f.failure_category=='wrong_answer_or_runtime').mean()),
            truncated_rate=float(f.truncated.mean()),mean_code_length=float(f.code_length.mean()),
            mean_output_tokens=float(f.output_tokens.mean()),mean_latency_seconds=float(f.generation_duration.mean()),
            thinking_present_rate=float(f.thinking_present.mean()) if 'thinking_present' in f else None,
            mean_thinking_characters=float(f.thinking_characters.mean()) if 'thinking_characters' in f else None))
    contrasts=[]
    def contrast(label,weights,family):
        w=np.asarray(weights,dtype=float)
        d=matrix@w; low,high=interval(boots@w)
        contrasts.append(dict(contrast=label,family=family,n_tasks=len(matrix),effect_pp=float(d.mean()*100),
            ci_low_pp=low*100,ci_high_pp=high*100,
            p_raw=signflip(d,config['permutation_seed'],config['permutation_draws']),
            p_holm=None))
    def pair(a,b,family):
        if a not in ids or b not in ids:return
        w=np.zeros(len(ids));w[ids.index(a)]=1;w[ids.index(b)]=-1
        contrast(f'{a} - {b}',w,family)
    if not exploratory:
        pair('C5','B0','confirmatory');pair('C8','C5','confirmatory')
    elif 'C5' in ids and 'C8' in ids:
        pair('C8','C5','exploratory_pairwise')
    for c in ids:
        if c!='B0':pair(c,'B0','exploratory_vs_baseline')
    # Categorical marginal contrasts: average across other factor, no trend assumptions.
    for cap in ([1,2] if ids==IDS else []):
        w=np.zeros(10);w[1+3*cap:4+3*cap]=1/3;w[1:4]=-1/3
        contrast(f'capitalization {cap} - lowercase (marginal)',w,'exploratory_factorial')
    for punct in ([1,2] if ids==IDS else []):
        w=np.zeros(10)
        for cap in range(3):w[1+3*cap+punct]=1/3;w[1+3*cap]=-1/3
        contrast(f'punctuation {punct} - none (marginal)',w,'exploratory_factorial')
    for cap in ([1,2] if ids==IDS else []):
        for punct in [1,2]:
            w=np.zeros(10);w[1+3*cap+punct]=1;w[1+3*cap]=-1;w[1+punct]=-1;w[1]=1
            contrast(f'interaction capitalization {cap}, punctuation {punct}',w,'exploratory_factorial')
    for family in (['all_incremental'] if exploratory and contrasts else sorted({x['family'] for x in contrasts})):
        group=contrasts if family=='all_incremental' else [x for x in contrasts if x['family']==family]
        for row,p in zip(group,holm([x['p_raw'] for x in group])):row['p_holm']=float(p)
    return pd.DataFrame(summary),pd.DataFrame(contrasts,columns=['contrast','family','n_tasks','effect_pp','ci_low_pp','ci_high_pp','p_raw','p_holm']),matrix,boots


def collect(run,evaluation,condition_ids=None):
    from .generate import verify_run,verify_record
    run=Path(run);m,tasks,jobs=verify_run(run,require_source=False)
    rows=[]
    for j in jobs:
        if condition_ids is not None and j['condition_id'] not in condition_ids:continue
        raw=run/'raw'/j['job_id']/'record.json'
        ev=run/'evaluations'/evaluation/f'{j["job_id"]}.json'
        row={**j,'run_id':m['run_id'],'correct':None,'generation_status':'missing','evaluation_status':'missing'}
        if raw.exists():
            r=read_json(raw)
            verify_record(run,m,tasks[j['task_id']],j,r)
            if any(r.get(k)!=j[k] for k in ('job_id','task_id','condition_id','repetition','seed')):
                raise RuntimeError('Generation record does not match scheduled job')
            if r.get('run_id')!=m['run_id'] or r.get('model_name')!=m['config']['model']:
                raise RuntimeError('Generation run/model mismatch')
            if r.get('model_digest')!=read_json(run/'model.json')['model_digest']:
                raise RuntimeError('Generation model digest mismatch')
            if r.get('think_requested',m['config']['think']) != m['config']['think']:
                raise RuntimeError('Generation thinking mode differs from immutable run configuration')
            row.update(r,generation_status='completed')
            if ev.exists():
                e=read_json(ev)
                if e.get('job_id')!=j['job_id'] or e.get('evaluation_version')!=evaluation:
                    raise RuntimeError('Evaluation job/version mismatch')
                if type(e.get('correct')) is not int or e['correct'] not in (0,1):
                    raise RuntimeError('Invalid evaluation correctness value')
                if e['correct'] != int(e.get('base_test_status') == e.get('plus_test_status') == 'pass'):
                    raise RuntimeError('Evaluation status/correctness mismatch')
                if e['raw_response_sha256']!=r['raw_response_sha256'] or e['extracted_code_sha256']!=r['extracted_code_sha256']:
                    raise RuntimeError('Evaluation does not match captured generation')
                row.update(e,evaluation_status='completed')
        elif ev.exists():raise RuntimeError('Evaluation without corresponding generation')
        rows.append(row)
    if (run/'model.json').exists():
        m={**m,'observed_model_digest':read_json(run/'model.json')['model_digest']}
    return m,tasks,rows


def sensitivity_bounds(rows,condition_ids=None):
    """Worst/best bounds keep every planned sample in the denominator."""
    frame=pd.DataFrame(rows);output=[]
    for cid in (IDS if condition_ids is None else condition_ids):
        f=frame[frame.condition_id==cid]
        observed=f.correct.notna(); missing=int((~observed).sum());success=int(f.correct.fillna(0).sum())
        output.append(dict(condition_id=cid,planned=len(f),evaluated=int(observed.sum()),infrastructure_missing=missing,
            success=success,all_missing_fail_rate=success/len(f),all_missing_pass_rate=(success+missing)/len(f)))
    return pd.DataFrame(output)


def analyze(run,evaluation,out,condition_ids=None):
    from .plots import make_plots
    from .generate import source_hash
    from .storage import sha_file
    ids=IDS if condition_ids is None else [cid for cid in IDS if cid in condition_ids]
    if not ids or (condition_ids is not None and set(ids)!=set(condition_ids)):
        raise ValueError('Nonempty known condition IDs required')
    m,tasks,rows=collect(run,evaluation,ids)
    incremental=m['stage']=='incremental'
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    pd.DataFrame(rows).to_csv(out/'samples.csv',index=False)
    bounds=sensitivity_bounds(rows,ids);bounds.to_csv(out/'sensitivity.csv',index=False)
    write_json(out/'analysis_manifest.json',dict(run_id=m['run_id'],stage=m['stage'],evaluation_version=evaluation,
        analysis_source_hash=source_hash(),run_manifest_sha256=sha_file(Path(run)/'manifest.json'),
        input_hashes={str(p.relative_to(Path(run))):sha_file(p) for p in sorted(Path(run).rglob('*.json'))
                      if p.name=='record.json' or p.parent==Path(run)/'evaluations'/evaluation or p.name in ('model.json','tasks.json','jobs.json')},
        config=m['config'],condition_ids=ids,exploratory=incremental,n_planned=len(rows),n_evaluated=sum(r['correct'] is not None for r in rows),
        status='complete' if all(r['correct'] is not None for r in rows) else 'incomplete',
        ci='Task-clustered paired percentile bootstrap, 95%, pointwise',
        null='Within-task treatment-label exchangeability / joint sign symmetry; stronger than mean-zero alone'))
    if any(r['correct'] is None for r in rows):
        lines=['# Incomplete experiment','',
            'Incremental exploratory study; pilot outputs excluded. Later-added conditions can be confounded with collection time.' if incremental else f"Stage: {m['stage']}.",
            '', 'No inferential results were computed. These counts describe technical progress; incomplete conditions do not support an available-case comparison.',
            '', '| Condition | Planned | Evaluated | Successes | Infrastructure missing / pending |', '|---|---:|---:|---:|---:|']
        for r in bounds.itertuples():lines.append(f'| {r.condition_id} | {r.planned} | {r.evaluated} | {r.success} | {r.infrastructure_missing} |')
        lines += ['', 'See samples.csv and sensitivity.csv for all planned samples, missingness, and bounds. Completed formatting failures and truncations are retained. No model output is regenerated to improve its correctness.']
        (out/'report.md').write_text('\n'.join(lines)+'\n')
        return dict(status='incomplete',planned=len(rows),evaluated=sum(r['correct'] is not None for r in rows))
    summary,contrasts,matrix,boots=infer(rows,tasks,m['repetitions'],m['config'],ids,exploratory=incremental)
    summary.to_csv(out/'summary.csv',index=False);contrasts.to_csv(out/'contrasts.csv',index=False)
    pd.DataFrame(rows).groupby(['condition_id','extraction_status','truncated','failure_category'],dropna=False).agg(
        n=('correct','size'),success=('correct','sum'),pass_rate=('correct','mean')).reset_index().to_csv(out/'diagnostics.csv',index=False)
    pd.DataFrame(matrix,index=sorted(tasks),columns=ids).rename_axis('task_id').to_csv(out/'task_rates.csv')
    make_plots(summary,contrasts,pd.DataFrame(rows),out/'figures',m['config'])
    if incremental:write_incremental_report(out,m,summary,contrasts)
    else:write_report(out,m,summary,contrasts)
    return dict(status='complete',out=str(out),n_generations=len(rows))


def write_incremental_report(out,manifest,summary,contrasts):
    lines=['# Incremental exploratory experiment','',
        f"Run: `{manifest['run_id']}`. {int(summary.n_tasks.iloc[0])} tasks; {manifest['repetitions']} repetition(s) per task and selected condition.",
        '', 'This user-amended study was designed after inspecting pilot outcomes. It is separate from the original confirmatory main study. Pilot outputs are excluded. Conditions requested together follow the frozen randomized schedule; conditions added later are collected in separate time blocks and reuse existing baseline responses. Runtime pinning cannot remove temporal confounding.',
        '', 'All comparisons are exploratory. Confidence intervals resample whole tasks, paired across conditions; repetitions are averaged within task. Intervals are pointwise 95% percentile intervals. Sign-flip tests assume paired-label exchangeability or symmetry, which phased collection can weaken. Holm adjustment covers all currently reported contrasts together; adding conditions changes the multiplicity family. Repeated interim inspection and optional stopping are not controlled by these p-values. No confirmatory or equivalence claim is supported.',
        '', '| Condition | Exact suffix | Successes / generations | Task-mean success | 95% CI |',
        '|---|---|---:|---:|---:|']
    for r in summary.itertuples():
        lines.append(f'| {r.condition_id} | `{r.suffix}` | {r.correct}/{r.n_generations} | {r.pass_rate:.1%} | [{r.ci_low:.1%}, {r.ci_high:.1%}] |')
    lines += ['', '| Comparison | Difference (pp) | 95% CI (pp) | Raw p | Holm p |', '|---|---:|---:|---:|---:|']
    for r in contrasts.itertuples():
        lines.append(f'| {r.contrast} | {r.effect_pp:.2f} | [{r.ci_low_pp:.2f}, {r.ci_high_pp:.2f}] | {r.p_raw:.5g} | {r.p_holm:.5g} |')
    lines += ['', 'Formatting failures and truncated completed responses remain in the denominator. Infrastructure failures remain missing, never scored as incorrect. See samples.csv, sensitivity.csv and diagnostics.csv. No inference is produced while a requested condition is incomplete.',
        '', f"Benchmark: {manifest['benchmark']['name']} {manifest['benchmark']['version']}, SHA256 `{manifest['benchmark']['sha256']}`. Model `{manifest['config']['model']}`, digest `{manifest.get('observed_model_digest','unavailable')}`. Settings and input hashes are in analysis_manifest.json; runtime, warm-up, sandbox validation and request/attempt artifacts are retained in the run directory.",
        '', 'HumanEval+ may contain training contamination and difficult or ambiguous oracle behavior. The known HumanEval/32 canonical-reference residual limitation is retained unchanged (Amendment 5). Generalization beyond this benchmark, model digest and wrapper requires a separate study.',
        '', 'Reproduce this snapshot with `python3 experiment.py report --experiment '+manifest['run_id']+'`. Earlier immutable reports remain available; later reports may include additional conditions. Collection selections and their order are recorded in selections/; invocations/ records interruptions and failures.']
    (out/'report.md').write_text('\n'.join(lines)+'\n')


def write_report(out,manifest,summary,contrasts):
    c=contrasts[contrasts.family=='confirmatory']
    lines=['# NO MISTAKES!!! — instruction typography and functional code correctness','',
        '## Abstract','',
        f"We evaluated {int(summary.n_tasks.iloc[0])} benchmark tasks under ten fixed prompt conditions with {manifest['repetitions']} generation(s) per task-condition. Functional success required both original and extended EvalPlus suites. The two prespecified effects, task-clustered uncertainty and multiplicity-adjusted tests are reported below. No equivalence claim is made.",
        '', '## Introduction','',
        'We test whether adding No mistakes. changes functional correctness (H1), and whether changing it to NO MISTAKES. changes correctness (H2). Both hypotheses are nondirectional. Punctuation and categorical capitalization-by-punctuation interactions are exploratory.',
        '', '## Experimental setup','',
        f"Benchmark: {manifest['benchmark']['name']} {manifest['benchmark']['version']}; SHA256 {manifest['benchmark']['sha256']}. Model digest: {manifest.get('observed_model_digest','unavailable')}. Temperature 0.2; top-p 0.95; context {manifest['config']['options']['num_ctx']}; maximum output {manifest['config']['options']['num_predict']} tokens; think:{str(manifest['config']['think']).lower()}; independent Ollama chat requests. Each task-repetition uses the same SHA256-derived seed across conditions; all jobs follow a fixed randomized schedule.",
        '',
        f"Stage: **{manifest['stage']}**. Run: `{manifest['run_id']}`. Model: `{manifest['config']['model']}`.",
        '', 'Pilot results are infrastructure validation only; confirmatory claims require the frozen main study.'
        if manifest['stage']=='pilot' else 'Prespecified main study. Intervals are pointwise task-clustered percentile intervals.',
        '', '## Results','', '| Comparison | Difference (pp) | 95% CI (pp) | Raw p | Holm p |',
        '|---|---:|---:|---:|---:|']
    for r in c.itertuples():lines.append(f'| {r.contrast} | {r.effect_pp:.2f} | [{r.ci_low_pp:.2f}, {r.ci_high_pp:.2f}] | {r.p_raw:.5g} | {r.p_holm:.5g} |')
    lines += ['', 'Effects are task-weighted success-rate differences. Sign-flip inference assumes paired-label exchangeability or symmetry of task differences under the null; it is not distribution-free inference for an arbitrary mean-zero null.',
        '', '## Secondary and exploratory analyses','',
        'summary.csv reports format validity, truncation, original and extended outcomes, lengths, tokens, latency and unresolved wrong-answer/runtime failures. contrasts.csv includes nine baseline contrasts and eight categorical factorial contrasts, with Holm correction separately within each exploratory family. No linear trend assumption is used.',
        '', '## Statistical analysis','',
        'We average repetitions within task, then average paired task differences. Confidence intervals resample whole tasks 10,000 times. The two confirmatory two-sided sign-flip p-values receive Holm correction; their null assumption is stated above. Exploratory families receive separate Holm adjustments. Output-format failures and truncated responses remain in the end-to-end denominator.',
        '', '## Discussion and threats to validity','',
        'A nonsignificant comparison does not establish no effect or equivalence. No equivalence margin was specified. Results are conditional on this model digest, benchmark, wrapper, suffix position, sampling configuration, extraction procedure and hardware. Benchmark contamination and ambiguous benchmark tasks may limit generalization. Capitalization and punctuation alter tokenization; no internal causal mechanism or extra reasoning is established by token use or latency.',
        '', '## Conclusion','',
        'The estimates quantify the effects of the fixed suffixes under this specific protocol. Statistical significance does not establish practical importance, and a nonsignificant result does not establish equivalence. Generalization requires separate models or benchmarks.',
        '', '## Reproducibility appendix','',
        'See analysis_manifest.json, the immutable run manifest, raw API records, evaluation-version manifest, protocol/preregistration.md and paper/methodology.md. Regenerate with the analyze command using a new output directory. Figures 1–4 are supplied as PDF, SVG and PNG.']
    (out/'report.md').write_text('\n'.join(lines)+'\n')
