"""Rebuild Study 11 plots from archived numerical results."""
import csv
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'results/validation'
GREEN='#096c60'
RUST='#b34a26'
INK='#19353a'
GREY='#576785'
plt.rcParams.update({'font.size':10,'text.color':INK,'axes.labelcolor':INK,
                     'xtick.color':INK,'ytick.color':INK,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#adbdba'})

def rows(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))

def layout():
    fig,axes=plt.subplots(1,2,figsize=(10.8,4.25),layout='constrained')
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y',lw=.7,color='#e0e9e7')
        ax.tick_params(length=0,pad=6)
    return fig,axes

def energy():
    allrows=rows('predictions.csv')
    data=[r for r in allrows if r['split']=='test']
    def vals(key):
        return np.array([float(r[key]) for r in data])
    x=vals('gap_A')
    fig,ax=plt.subplots(figsize=(6.4,4.55),layout='constrained')
    ax.grid(axis='y',color='#e0e9e7')
    ax.set_axisbelow(True)
    ax.set_xticks(x)
    for group,label,c,m in [('fit','0° training',GREEN,'o'),('test','50° test',RUST,'s')]:
        ax.plot(x,[float(r['DFT']) for r in allrows if r['split']==group],
                marker=m,color=c,label=label,ms=7,mec='white',lw=1.8)
    ax.set_xlabel('Lowest atom above the benzene plane (Å)')
    ax.set_ylabel('DFT interaction energy (kJ/mol)')
    ax.legend(loc='lower right',frameon=False)
    fig.savefig(OUT.parents[1]/'concepts/11_validation_data.png',dpi=180)
    plt.close(fig)
    fig,(a,b)=layout()
    for ax in (a,b):
        ax.set_xticks(x)
        ax.set_xlim(2.26,5.64)
        ax.set_xlabel('Lowest atom above the benzene plane (Å)',labelpad=8)
        ax.axhline(0,color='#859694',lw=1)
    a.set_title('A    Energy at 50°',loc='left',pad=12,weight='bold')
    for key,label,c,marker,ls in [('DFT','DFT reference',GREEN,'o','-'),
            ('prediction','Fitted model',RUST,'s','--'),('copy_zero_deg','Copy of 0°',GREY,'^',':')]:
        a.plot(x,vals(key),marker=marker,ls=ls,color=c,label=label,lw=1.85,ms=6,mec='white',mew=.7)
    a.set_ylabel('Interaction energy (kJ/mol)')
    a.set_ylim(-13.6,2.2)
    a.legend(frameon=False,loc='lower right',fontsize=9)
    b.set_title('B    Signed errors at 50°',loc='left',pad=12,weight='bold')
    for dx,key,c,lab in [(-.06,'residual',RUST,'Fitted model'),(.06,'copy_residual',GREY,'Copy of 0°')]:
        b.bar(x+dx,vals(key),width=.11,color=c,label=lab,zorder=3)
    b.set_ylim(-2,7)
    b.set_ylabel('Prediction − DFT (kJ/mol)')
    b.text(x[0]-.06,6.2,'+5.98',ha='center',color=RUST,weight='bold',fontsize=9)
    b.legend(frameon=False,loc='upper right',fontsize=9)
    fig.savefig(OUT/'transfer.png',dpi=175)
    plt.close(fig)

def cooling():
    data=rows('resamples.csv')
    deleted=rows('omit_one.csv')
    info=json.loads((OUT/'cooling.json').read_text())
    weights=np.array([int(r['multiplicity']) for r in data])/info['draws']*100
    fig,axes=layout()
    for ax,key,title,xlab,null,step in zip(axes,['contact_change','ratio'],
        ['A    Change in close contacts','B    Conductance ratio'],
        ['1.2× minus 0.8× (atoms per nm²)','1.2× divided by 0.8×'],[0,1],[.16,.10]):
        value=np.array([float(r[key]) for r in data])
        lo,hi=info['limits'][key]
        xx=info['full'][key]
        ax.set_title(title,loc='left',pad=13,weight='bold')
        ax.set_xlabel(xlab,labelpad=8)
        ax.set_ylabel('Resamples per bin (%)')
        ax.axvspan(lo,hi,color='#def1ea',zorder=-2)
        ax.axvline(null,ls='--',color=INK,lw=1.4)
        ax.axvline(xx,lw=1.7,color=RUST,zorder=4)
        h,edges,_=ax.hist(value,bins=np.arange(0,value.max()+step*1.1,step),
                          weights=weights,color=GREEN,linewidth=.4,edgecolor='white')
        ax.set_ylim(-.14*h.max(),h.max()*1.27)
        ax.set_xlim(-.08,edges[-1])
        if key=='ratio':
            ax.set_xlim(0,3.5)
            ax.text(.98,.81,f'{weights[value>=3.5].sum():.2f}% at or above 3.5',
                    ha='right',va='top',transform=ax.transAxes,fontsize=9)
        ax.scatter([float(r[key]) for r in deleted],[-.071*h.max()]*8,s=23,
                   facecolors='none',edgecolors=RUST,linewidth=1.1)
        ax.text(.98,.95,f'{xx:.2f}   [{lo:.2f}, {hi:.2f}]',ha='right',va='top',
                transform=ax.transAxes,weight='bold',fontsize=10)
        ax.set_yticks([y for y in ax.get_yticks() if 0<=y<h.max()*1.15])
        ax.axhline(0,color=INK,lw=.6)
    fig.savefig(OUT/'paired.png',dpi=175)
    plt.close(fig)

# Newer figures follow the notebook's journal style, applied locally so the two plots above are unchanged.
OKABE_ITO=['#0072B2','#D55E00','#009E73','#CC79A7','#E69F00','#56B4E9','#000000']
JOURNAL={'font.family':'sans-serif','font.sans-serif':['Arial'],'mathtext.fontset':'dejavusans',
         'font.size':9,'lines.linewidth':1.25,'axes.linewidth':.8,'axes.spines.top':False,
         'axes.spines.right':False,'axes.spines.left':True,'axes.grid':False,'axes.edgecolor':'black',
         'text.color':'black','axes.labelcolor':'black','xtick.color':'black','ytick.color':'black',
         'xtick.direction':'out','ytick.direction':'out','xtick.top':False,'ytick.right':False,
         'xtick.minor.visible':False,'ytick.minor.visible':False,'legend.frameon':True,
         'savefig.dpi':300,'savefig.bbox':'tight'}

def mlip():
    data=rows('mlip.csv')
    gaps=[2.4,2.8,3.2,3.7,4.4,5.5]
    def series(tilt,key):
        return np.array([float(next(r[key] for r in data if int(r['tilt_deg'])==tilt and float(r['gap_A'])==g)) for g in gaps])
    with plt.rc_context(JOURNAL):
        fig,axes=plt.subplots(1,2,figsize=(7.0,2.7),sharey=True)
        fig.subplots_adjust(wspace=.12)
        for ax,tilt,tag in zip(axes,(0,50),('(a)','(b)')):
            dft=series(tilt,'DFT')
            ax.plot(gaps,dft,color='black',lw=.8)
            ax.plot(gaps,dft,'o',mfc='white',mec='black',mew=1.2,ms=5,label='DFT')
            ax.plot(gaps,series(tilt,'prediction'),'o-',color=OKABE_ITO[0],mfc='white',mec=OKABE_ITO[0],mew=1.2,ms=5,label='MACE-MP-0 + D3')
            fitlabel='Two-parameter fit'
            ax.plot(gaps,series(tilt,'two_parameter_fit'),'o-',color=OKABE_ITO[1],mfc='white',mec=OKABE_ITO[1],mew=1.2,ms=5,label=fitlabel)
            if tilt==50:
                corrected=series(50,'prediction')-series(0,'residual')
                ax.plot(gaps,corrected,'o--',color=OKABE_ITO[2],mfc='white',mec=OKABE_ITO[2],mew=1.2,ms=5,label='MACE + D3 − 0° error')
            ax.axhline(0,color='0.6',lw=.6)
            ax.set_xticks(gaps)
            ax.set_xlim(2.25,5.65)
            ax.set_xlabel(f'Lowest atom above the ring, {tilt}° tilt (Å)')
            ax.text(-.02,1.04,tag,transform=ax.transAxes,ha='right',va='bottom',fontweight='bold')
            ax.legend(loc='lower right',fontsize=7.5,handlelength=1.8,borderaxespad=.5)
        axes[0].set_ylabel('Interaction energy (kJ mol$^{-1}$)')
        axes[0].set_ylim(-25,2.5)
        fig.savefig(OUT/'mlip.png')
        plt.close(fig)

if __name__=='__main__':
    energy()
    cooling()
    if (OUT/'mlip.csv').exists():
        mlip()
