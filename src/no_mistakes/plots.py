"""All plotted uncertainty resamples whole benchmark tasks."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .prompts import CONDITIONS
from .analyze import bootstrap_means, interval


def make_plots(summary,contrasts,samples,out,config):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    ids=[c.id for c in CONDITIONS if c.id in set(summary.condition_id)]
    n=len(ids)
    s=summary.set_index('condition_id').loc[ids]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'savefig.bbox':'tight','pdf.fonttype':42,'svg.fonttype':'none'})
    def save(fig,name):
        for ext in ('pdf','svg','png'):fig.savefig(out/f'{name}.{ext}',dpi=300)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    rates=s.pass_rate.to_numpy()*100
    ax.errorbar(range(n),rates,yerr=np.vstack([rates-s.ci_low.to_numpy()*100,s.ci_high.to_numpy()*100-rates]),
                fmt='o',color='#226b80',capsize=3)
    if 'B0' in ids:
        ax.scatter([ids.index('B0')],[rates[ids.index('B0')]],color='#c56a33',s=50,zorder=3,label='Baseline')
        ax.legend(frameon=False)
    ax.set(xticks=range(n),xticklabels=ids,ylabel='Functional success (%)',ylim=(-2,102),title='Pass rates by condition')
    ax.grid(axis='y',alpha=.2);save(fig,'fig1_pass_rates')
    fig,ax=plt.subplots(figsize=(5.8,3.8))
    heat=s.pass_rate.reindex([c.id for c in CONDITIONS[1:]]).to_numpy().reshape(3,3)*100
    im=ax.imshow(heat,vmin=0,vmax=100,cmap='Blues')
    for i in range(3):
        for j in range(3):ax.text(j,i,f'{heat[i,j]:.1f}%' if np.isfinite(heat[i,j]) else 'Not run',ha='center',va='center',color='white' if heat[i,j]>55 else '#172b36')
    ax.set(xticks=range(3),xticklabels=['None','Period','!!!'],yticks=range(3),
           yticklabels=['lowercase','Sentence case','UPPERCASE'],xlabel='Punctuation',title='Capitalization × punctuation')
    fig.colorbar(im,ax=ax,label='Functional success (%)',shrink=.85);save(fig,'fig2_factorial_heatmap')
    e=contrasts[contrasts.family=='exploratory_vs_baseline'].set_index('contrast')
    effect_ids=[i for i in ids if f'{i} - B0' in e.index]
    e=e.loc[[f'{i} - B0' for i in effect_ids]]
    fig,ax=plt.subplots(figsize=(6.5,4.5))
    if len(e):ax.errorbar(e.effect_pp,range(len(e)),xerr=np.vstack([e.effect_pp-e.ci_low_pp,e.ci_high_pp-e.effect_pp]),fmt='o',capsize=3,color='#226b80')
    else:ax.text(.5,.5,'No baseline contrast available',ha='center',transform=ax.transAxes)
    ax.axvline(0,color='#666666',linestyle='--',linewidth=1)
    ax.set(yticks=range(len(e)),yticklabels=effect_ids,xlabel='Difference from baseline (percentage points)',title='Paired effects, 95% task-clustered intervals')
    ax.invert_yaxis();save(fig,'fig3_baseline_effects')
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    tokens=samples.groupby(['task_id','condition_id']).output_tokens.mean().unstack().reindex(columns=ids)
    if tokens.notna().all().all():
        means=tokens.to_numpy().mean(axis=0)
        boot=bootstrap_means(tokens.to_numpy(),config['bootstrap_draws'],config['bootstrap_seed'])
        low,high=np.quantile(boot,[.025,.975],axis=0)
        ax.errorbar(range(n),means,yerr=np.vstack([means-low,high-means]),fmt='o',capsize=3,color='#226b80')
    else:
        ax.text(.5,.5,'Output-token metadata incomplete; no estimate plotted',ha='center',transform=ax.transAxes)
    ax.set(xticks=range(n),xticklabels=ids,ylabel='Mean generated tokens (API)',title='Generated tokens with task-clustered uncertainty')
    ax.grid(axis='y',alpha=.2);save(fig,'fig4_output_tokens')
