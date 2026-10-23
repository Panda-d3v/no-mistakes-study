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
    ids=[c.id for c in CONDITIONS]
    s=summary.set_index('condition_id').loc[ids]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'savefig.bbox':'tight','pdf.fonttype':42,'svg.fonttype':'none'})
    def save(fig,name):
        for ext in ('pdf','svg','png'):fig.savefig(out/f'{name}.{ext}',dpi=300)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    rates=s.pass_rate.to_numpy()*100
    ax.errorbar(range(10),rates,yerr=np.vstack([rates-s.ci_low.to_numpy()*100,s.ci_high.to_numpy()*100-rates]),
                fmt='o',color='#226b80',capsize=3)
    ax.scatter([0],[rates[0]],color='#c56a33',s=50,zorder=3,label='Baseline')
    ax.set(xticks=range(10),xticklabels=ids,ylabel='Functional success (%)',ylim=(-2,102),title='Pass rates by condition')
    ax.legend(frameon=False);ax.grid(axis='y',alpha=.2);save(fig,'fig1_pass_rates')
    fig,ax=plt.subplots(figsize=(5.8,3.8))
    heat=s.loc[ids[1:],'pass_rate'].to_numpy().reshape(3,3)*100
    im=ax.imshow(heat,vmin=0,vmax=100,cmap='Blues')
    for i in range(3):
        for j in range(3):ax.text(j,i,f'{heat[i,j]:.1f}%',ha='center',va='center',color='white' if heat[i,j]>55 else '#172b36')
    ax.set(xticks=range(3),xticklabels=['None','Period','!!!'],yticks=range(3),
           yticklabels=['lowercase','Sentence case','UPPERCASE'],xlabel='Punctuation',title='Capitalization × punctuation')
    fig.colorbar(im,ax=ax,label='Functional success (%)',shrink=.85);save(fig,'fig2_factorial_heatmap')
    e=contrasts[contrasts.family=='exploratory_vs_baseline'].set_index('contrast').loc[[f'{i} - B0' for i in ids[1:]]]
    fig,ax=plt.subplots(figsize=(6.5,4.5))
    ax.errorbar(e.effect_pp,range(9),xerr=np.vstack([e.effect_pp-e.ci_low_pp,e.ci_high_pp-e.effect_pp]),fmt='o',capsize=3,color='#226b80')
    ax.axvline(0,color='#666666',linestyle='--',linewidth=1)
    ax.set(yticks=range(9),yticklabels=ids[1:],xlabel='Difference from baseline (percentage points)',title='Paired effects, 95% task-clustered intervals')
    ax.invert_yaxis();save(fig,'fig3_baseline_effects')
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    tokens=samples.groupby(['task_id','condition_id']).output_tokens.mean().unstack().reindex(columns=ids)
    if tokens.notna().all().all():
        means=tokens.to_numpy().mean(axis=0)
        boot=bootstrap_means(tokens.to_numpy(),config['bootstrap_draws'],config['bootstrap_seed'])
        low,high=np.quantile(boot,[.025,.975],axis=0)
        ax.errorbar(range(10),means,yerr=np.vstack([means-low,high-means]),fmt='o',capsize=3,color='#226b80')
    else:
        ax.text(.5,.5,'Output-token metadata incomplete; no estimate plotted',ha='center',transform=ax.transAxes)
    ax.set(xticks=range(10),xticklabels=ids,ylabel='Mean generated tokens (API)',title='Generated tokens with task-clustered uncertainty')
    ax.grid(axis='y',alpha=.2);save(fig,'fig4_output_tokens')
