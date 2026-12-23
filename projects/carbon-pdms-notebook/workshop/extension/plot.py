"""Compare matched estimates and stationarity checks without counting windows as replicas."""
from extend import dest,R,seeds
from drive import table
from figures import plt,ink,teal,rust,gray,line,paper
import numpy as np
old=table(R/'distance/summary.csv')
windows=table(dest/'windows.csv')
keys=[*seeds,'pooled']
def row(seed,mode,a,b):
    return next(v for v in (old if a==20 else windows) if v['seed']==str(seed) and v['mode']==mode and int(v['start_ps'])==a and int(v['stop_ps'])==b)
def value(v,k):return float(v[k]) if v[k] else np.nan
def trajectories():
    f,axes=plt.subplots(1,2,figsize=(11.4,5.6))
    f.subplots_adjust(left=.09,right=.96,bottom=.215,top=.72,wspace=.32)
    f.text(.038,.91,'Does a longer wait change the estimate?',size=18,weight='bold')
    f.text(.039,.845,'Each point spans 80 ps. Thin lines follow the three preparations. Bold lines pool heat and temperature integrals.',size=10.5,color=gray)
    for ax,(k,unit,label) in zip(axes,[('G_local','Apparent G (MW m⁻² K⁻¹)','A    PDMS within 5 Å'),('stored_pct','Energy stored in PDMS (%)','B    Polymer heat storage')]):
        ax.grid(axis='y',color=line)
        if k=='stored_pct':
            ax.axhspan(-10,10,color='#e4eee6')
            ax.axhline(0,color=gray,lw=.75)
        for mode,c,off in [('near',rust,-.045),('far',teal,.045)]:
            for s in keys:
                heavy=s=='pooled'
                data=[value(row(s,mode,t,t+80),k) for t in (20,200,280)]
                ax.plot(np.arange(3)+off,data,color=c,alpha=1. if heavy else .34,lw=2.9 if heavy else 1.,marker='o' if mode=='near' else 's',ms=6 if heavy else 3.6,label=mode.capitalize()+' sink' if heavy else None,zorder=5 if heavy else 2)
        ax.set(xticks=range(3),xticklabels=['20–100','200–280','280–360'],xlim=(-.22,2.22),xlabel='Measurement window (ps)',ylabel=unit)
        ax.set_title(label,loc='left')
    f.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,.006))
    f.savefig(dest/'stability.png',dpi=150)
    plt.close(f)
def checks():
    from matplotlib.patches import Rectangle
    f=plt.figure(figsize=(11.4,5.45))
    f.text(.038,.91,'Which checks passed in each trajectory?',size=18,weight='bold')
    f.text(.039,.842,'Numbers show absolute differences. Green meets the threshold. Orange exceeds it.',color=gray)
    for j,t in enumerate((200,280)):
        a=f.add_axes([.15+.445*j,.095,.38,.61])
        a.set(xlim=(0,4),ylim=(6,0));a.axis('off')
        a.text(2,-.96,f'{t}–{t+80} ps',ha='center',weight='bold',size=13)
        for col,(what,bound) in enumerate([('Storage','≤10%'),('Energy','≤5%'),('G halves','≤10%'),('Temp.','≤2 K')]):
            a.text(col+.5,-.15,what+'\n'+bound,va='bottom',ha='center',size=10)
        for i,(s,m) in enumerate((s,m) for s in seeds for m in ['near','far']):
            r=row(s,m,t,t+80)
            if j==0:a.text(-.1,i+.5,f'{s}  {m}',va='center',ha='right',size=11,color=rust if m=='near' else teal)
            vals=[abs(value(r,'stored_pct')),max(abs(value(r,k)) for k in ('hot_error_pct','cold_error_pct')),value(r,'half_change_pct'),value(r,'max_drift_K')]
            for col,(val,lim) in enumerate(zip(vals,[10,5,10,2])):
                ok=val<=lim
                a.add_patch(Rectangle((col+.015,i+.025),.97,.95,fc='#e1f0e8' if ok else '#f8dfd0'))
                decimals=2 if col==1 or abs(val-lim)<.05 else 1
                a.text(col+.5,i+.5,(f'{val:.{decimals}f}'+(' K' if col==3 else '%')) if np.isfinite(val) else '—',ha='center',va='center',size=10.6,color=ink if ok else '#8b361d')
    f.savefig(dest/'checks.png',dpi=150)
    plt.close(f)
if __name__=='__main__':trajectories();checks()
