"""Figures for Study 16's matched branches. Reads published measurements only."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from analyze import DEST, SEEDS, ALL, BRANCHES

INK='#1e3c3b'
MUTED='#4a6464'
COL={'drive':'#ae5428','release':'#056e72'}
LABEL={'drive':'Heating continues','release':'Baths off'}
SEED_COLORS=['#087578','#b25831','#5c508e']
plt.rcParams.update({'font.size':11.5,'axes.titlesize':13.5,'axes.titleweight':650,
                     'axes.titlepad':12,'axes.titlelocation':'left','axes.labelcolor':INK,
                     'axes.edgecolor':'#97aba9','axes.spines.right':False,'axes.spines.top':False,
                     'text.color':INK,'xtick.color':MUTED,'ytick.color':MUTED,
                     'axes.labelpad':7,'legend.fontsize':10.5,'legend.frameon':False,
                     'axes.grid':False,'savefig.dpi':185,'figure.facecolor':'#fffefa','axes.facecolor':'#fffefa'})

def data(name):
    with (DEST/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def where(a,**kwargs):
    return [r for r in a if all(r[k]==str(v) for k,v in kwargs.items())]
def vec(a,key):
    return np.array([float(r[key]) if r[key] else np.nan for r in a])
def avg(a):return a.reshape(-1,10).mean(1)

def base(title,note):
    fig,axes=plt.subplots(1,2,figsize=(11.6,5.08))
    fig.subplots_adjust(left=.083,bottom=.192,top=.716,right=.974,wspace=.30)
    fig.text(.033,.915,title,fontsize=18,fontweight=650)
    fig.text(.034,.852,note,fontsize=11.7,color=MUTED)
    for ax in axes:
        ax.grid(axis='y',color='#d9e3df',zorder=0,lw=.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis='both',length=3,pad=5)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
    return fig,axes

def branches():
    traces=data('traces')
    fits=data('fits')
    fig,(gap,flow)=base('One starting state, two ways to move heat',
        'Averages across 12 paired starts in three cells. Temperature differences use the whole polymer.')
    gap.set_title('A   Carbon minus PDMS')
    flow.set_title('B   Energy transferred into PDMS')
    for b in BRANCHES:
        sub=where(traces,cell=ALL,branch=b)
        t=vec(sub,'t_ps')
        gap.plot(avg(t),avg(vec(sub,'drop_K')),lw=2.0,color=COL[b],label=LABEL[b])
        flow.plot(np.r_[0,t],np.r_[0,vec(sub,'Q')],lw=2.1,color=COL[b],label=LABEL[b])
        use=np.arange(99,800,100)
        flow.scatter(t[use],vec(sub,'Q_from_sheet')[use],s=36,zorder=3,
                     edgecolor=INK,lw=1.1,facecolor='#fffefa',label='Sheet energy check' if b=='release' else None)
    fit=where(fits,cell=ALL,origin='matched',stop_ps=80)[0]
    if fit['resolved']=='True':
        gap.plot(t,float(fit['amplitude'])*np.exp(-(t-.1)*float(fit['rate'])),ls='--',lw=1.7,color=INK,label='Release fit')
    for ax in (gap,flow):
        ax.set(xlabel='Time after split (ps)',xlim=(-1,81),xticks=[0,20,40,60,80])
        ax.axhline(0,c='#728884',lw=.8,zorder=1)
    gap.set_ylabel('Temperature difference (K)')
    flow.set_ylabel('Cumulative Q (kcal mol⁻¹)')
    a,b=gap.get_legend_handles_labels()
    c,d=flow.get_legend_handles_labels()
    fig.legend(a+c[-1:],b+d[-1:],ncol=4,loc='lower center',bbox_to_anchor=(.5,-.005),columnspacing=1.75)
    fig.savefig(DEST/'branches.png')
    plt.close(fig)

def windows():
    series=data('running')
    drift=data('drive_drift')
    fig,(run,checks)=base('Does the estimate settle as the window grows?',
          'Left, both branches measured from the split. Right, successive intervals of continued heating.')
    run.set_title('A   Cumulative conductance')
    checks.set_title('B   Four driven intervals per cell')
    for b in BRANCHES:
        sub=where(series,cell=ALL,branch=b)
        t=vec(sub,'stop_ps')
        g=vec(sub,'G_phase')
        run.plot(t,g,color=COL[b],lw=2.1,label=LABEL[b])
        use=np.array([9,19,39,79])
        run.scatter(t[use],g[use],s=40,color=COL[b],zorder=4)
    for s,c,marker in zip(SEEDS,SEED_COLORS,['o','D','^']):
        vals=[float(where(drift,cell=s,drive_start_ps=a,drive_end_ps=a+80)[0]['G_phase']) for a in [0,80,160,240]]
        checks.plot(np.arange(4),vals,color=c,marker=marker,markersize=6.0,lw=1.8,label=str(s))
    run.set(xticks=[0,10,20,40,60,80],xlim=(-1,82),xlabel='Time included after split (ps)')
    checks.set(xticks=range(4),xticklabels=['0–80','80–160','160–240','240–320'],xlim=(-.27,3.27),
               xlabel='Additional heating time (ps)')
    for ax in (run,checks):
        ax.set_ylabel('G (MW m⁻² K⁻¹)')
        ax.set_ylim(bottom=min(0.,ax.get_ylim()[0]))
        ax.legend(loc='upper center',ncol=3,bbox_to_anchor=(.5,-.218),columnspacing=1.2)
    fig.savefig(DEST/'windows.png')
    plt.close(fig)

if __name__=='__main__':
    branches()
    windows()
