#!/usr/bin/env python3
"""Exploratory pilot review from saved scores; never calls a model or executes code."""
import argparse
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from matplotlib.figure import Figure
from no_mistakes.analyze import analyze,collect
from no_mistakes.environment import now
from no_mistakes.prompts import CONDITIONS
from no_mistakes.storage import read_json,write_json,sha_file
from technical_report import report as technical_report


def review(run,evaluation,out):
    run=Path(run);out=Path(out)
    manifest,tasks,rows=collect(run,evaluation)
    if manifest['stage']!='pilot':raise ValueError('This review is restricted to pilot data')
    if len(rows)!=100 or len(tasks)!=10 or any(r['correct'] is None for r in rows):
        raise ValueError('All 100 pilot scores from 10 tasks must be present')
    original_save=Figure.savefig
    def save_with_stage(figure,*args,**kwargs):
        if not getattr(figure,'_pilot_review_label',False):
            figure.suptitle('EXPLORATORY PILOT: 10 tasks, one response per condition',fontsize=9,color='#7a2525',y=1.02)
            figure._pilot_review_label=True
        return original_save(figure,*args,**kwargs)
    with patch.object(Figure,'savefig',save_with_stage):
        result=analyze(run,evaluation,out)
    if result['status']!='complete':raise RuntimeError('Pilot analysis unexpectedly incomplete')
    frame=pd.DataFrame(rows)
    summary=pd.read_csv(out/'summary.csv');contrasts=pd.read_csv(out/'contrasts.csv')
    matrix=frame.pivot(index='task_id',columns='condition_id',values='correct').reindex(columns=[c.id for c in CONDITIONS])
    matrix.to_csv(out/'task_outcomes.csv')
    by_task=pd.DataFrame({'successful_conditions':matrix.sum(axis=1),
                          'conditions_disagree':matrix.nunique(axis=1)>1})
    by_task.to_csv(out/'task_diagnostics.csv')
    discordances=[]
    for first,second in [('C5','B0'),('C8','C5')]:
        discordances.append(dict(comparison=f'{first} - {second}',first_only_pass=int(((matrix[first]==1)&(matrix[second]==0)).sum()),
                                  second_only_pass=int(((matrix[first]==0)&(matrix[second]==1)).sum()),
                                  both_pass=int(((matrix[first]==1)&(matrix[second]==1)).sum()),
                                  both_fail=int(((matrix[first]==0)&(matrix[second]==0)).sum())))
    pd.DataFrame(discordances).to_csv(out/'paired_discordances.csv',index=False)
    tech=technical_report(run);write_json(out/'technical_summary.json',tech)
    evaluator_identity=read_json(run/'evaluations'/evaluation/'manifest.json')['identity']
    provenance=[run/'manifest.json',run/'model.json',run/'evaluations'/evaluation/'manifest.json',
                run/'pilot-outcome-review-authorization.json',run/'runtime-continuation/manifest.json',
                run/'runtime-continuation/completion.json',Path('protocol/preregistration.md'),
                Path('protocol/amendment-4-pilot-runtime-update.md')]
    versioned_validation=run/'evaluation-validations'/f'{evaluation}.json'
    if versioned_validation.exists():provenance.append(versioned_validation)
    if evaluator_identity.get('evalplus_patch'):provenance.append(Path('protocol/amendment-5-evaluator-bookkeeping.md'))
    review_manifest=dict(created_at=now(),stage='exploratory_pilot',run=str(run),evaluation=evaluation,
        script_sha256=sha_file(__file__),input_hashes={str(p):sha_file(p) for p in provenance},
        technical_report_source_sha256=sha_file(Path(__file__).with_name('technical_report.py')),
        independent_tasks=len(tasks),responses=len(rows),repetitions_per_task_condition=1,
        note='Generic contrast family names refer to the prespecified future main-study plan. All pilot comparisons are exploratory.',
        runtime_limitation='Pilot spans Ollama 0.40.10 and 0.40.11; per-request versions unavailable before continuation.',
        settings_selected_from_correctness=False,main_started=False)
    review_manifest['evalplus_patch']=evaluator_identity.get('evalplus_patch')
    write_json(out/'pilot_review_manifest.json',review_manifest)
    lines=['# Exploratory review of the 100-response pilot','',
           '**Pilot data only. No main-study or confirmatory conclusion.**','',
           f'Official Docker evaluation completed for all {len(rows)} saved responses from {len(tasks)} independently sampled benchmark tasks, ten conditions, and one response per task-condition. Success requires both original and extended HumanEval+ suites. The 100 responses are not 100 independent benchmark tasks.',
           '',f'Overall descriptive success: {int(frame.correct.sum())}/{len(frame)}. Tasks with any condition disagreement: {int(by_task.conditions_disagree.sum())}/{len(tasks)}. This pooled count is not used as an independent-sample inferential estimate.',
           '', '| Condition | Exact suffix | Both suites passed | Pass rate | Task bootstrap 95% CI |',
           '|---|---|---:|---:|---|']
    for condition in CONDITIONS:
        s=summary[summary.condition_id==condition.id].iloc[0]
        lines.append(f'| {condition.id} | `{condition.suffix}` | {int(s.correct)}/{int(s.n_generations)} | {s.pass_rate*100:.0f}% | [{s.ci_low*100:.0f}%, {s.ci_high*100:.0f}%] |')
    lines+=['','## Exploratory versions of the two planned main comparisons','',
            'Task-paired percentile bootstrap intervals use 10,000 draws. Exact paired sign-flip tests use the prespecified symmetry/exchangeability assumption. Holm adjustment below covers the two planned comparisons only; these pilot results remain exploratory.',
            '', '| Comparison | Difference (pp) | 95% CI (pp) | Raw p | Holm p |', '|---|---:|---|---:|---:|']
    for row in contrasts[contrasts.family=='confirmatory'].itertuples():
        lines.append(f'| {row.contrast} | {row.effect_pp:.1f} | [{row.ci_low_pp:.1f}, {row.ci_high_pp:.1f}] | {row.p_raw:.4g} | {row.p_holm:.4g} |')
    lines+=['','## Limits on interpretation','',
            '- There are only ten independent tasks and one response per task-condition. A per-condition difference of one success is ten percentage points. Observed differences may be unstable.',
            '- These tasks were selected for infrastructure validation. This sample is not a substitute for the full 164-task, three-repetition design.',
            '- The pilot spans an intentional Ollama patch update, 0.40.10 to 0.40.11, with the same model digest. The transition and incomplete attempts are retained. It cannot establish a pure single-runtime treatment effect.',
            '- A zero-width bootstrap interval when no sampled task differs is a property of this small observed sample, not proof of population equivalence.',
            '- No prompts, decoding settings, benchmark tasks or repetitions were selected using these correctness comparisons. Pilot outcomes must remain excluded from main estimates.',
            '- Token use and latency are descriptive, not evidence of greater internal reasoning. No LLM judged correctness.',
            '', '## Reproduction','',
            f'Run `.venv/bin/python scripts/review_pilot.py --run {run} --evaluation {evaluation} --out NEW_DIRECTORY` after the saved evaluation is complete. This command contacts neither Ollama nor Docker and executes no candidate solutions. Evaluator, model, data and source identities are preserved in the linked manifests.',
            '', 'summary.csv, contrasts.csv, task_outcomes.csv, paired_discordances.csv, technical_summary.json and the stage-labeled figures preserve the detailed pilot results. The generic automated report also identifies its stage as pilot. No main generation or freeze is performed by this review.']
    (out/'pilot_review.md').write_text('\n'.join(lines)+'\n')
    if evaluator_identity.get('evalplus_patch'):
        with (out/'pilot_review.md').open('a') as report_file:
            report_file.write('\n## Evaluator correction and benchmark limitation\n\n'
                'These are corrected evaluation-version results. A hash-guarded two-line upstream bookkeeping backport records successful find_zero checks that unpatched EvalPlus 0.3.1 wrongly marked failed. All 100 outputs were reevaluated; no candidate, benchmark input, oracle assertion or tolerance was changed. The initial eval-v1 scores and analysis remain preserved as superseded diagnostics.\n\n'
                'The canonical HumanEval/32 reference itself also violates the unchanged extended polynomial-residual criterion on 7 of 788 inputs. This is recorded as a benchmark/reference limitation, separate from the bookkeeping bug. The task is retained, and every candidate still faces the official strict tests. Correct/wrong analytical root fixtures and official-reference/oracle-consistency checks validate the corrected evaluator. See protocol/amendment-5-evaluator-bookkeeping.md and the versioned sandbox evidence.\n')
    print({'out':str(out),'successes':int(frame.correct.sum()),'responses':len(frame),'tasks':len(tasks),
           'tasks_with_condition_disagreement':int(by_task.conditions_disagree.sum())})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True)
    p.add_argument('--evaluation',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();review(a.run,a.evaluation,a.out)
