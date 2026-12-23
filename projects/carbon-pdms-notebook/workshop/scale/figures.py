"""Figures from the archived measurements. No fitting or external assets."""
from cure import save,OUT
from pathlib import Path
import numpy as np,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mp
from matplotlib.colors import LinearSegmentedColormap
ink='#163339';green='#006d64';rust='#ba5028';blue='#40649c';muted='#52676b';light='#fffefa'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11.5,'text.color':ink,'axes.labelcolor':ink,
    'axes.titlecolor':ink,'xtick.color':muted,'ytick.color':muted,'axes.edgecolor':'#abbbb8',
    'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':light,'axes.facecolor':light,
    'axes.titleweight':'bold','axes.titlepad':12,'axes.titlesize':13,'axes.axisbelow':True})
def read(fn):
    with (OUT/fn).open() as stream:return list(csv.DictReader(stream))
def v(x,k):return np.array([float(r[k]) for r in x])
def finish(f,name):
    f.savefig(OUT/name,dpi=150)
    plt.close(f)
def board(title,subtitle):
    f,axes=plt.subplots(1,2,figsize=(11,5.5))
    f.subplots_adjust(left=.09,right=.972,wspace=.30,bottom=.19,top=.72)
    f.text(.037,.916,title,size=18,weight='bold')
    f.text(.038,.848,subtitle,color=muted,size=11.5)
    for ax in axes:ax.grid(axis='y',color='#dce5df')
    return f,*axes
trace=read('film_traces.csv')
def case(beam,k):return [x for x in trace if x['case']==k and x['beam']==beam]
def film():
    f,a,b=board('Heat loss to the support matters most during a long exposure',
        '35% of incident power absorbed in a 200 µm film. Each curve tracks one point at the beam centerline.')
    for ax,mode,title in [(a,'stationary','A    Stationary spot  ·  3.5 W/cm²'),(b,'scan','B    Moving spot  ·  18 W/cm²')]:
        ax.set_title(title,loc='left')
        for name,color,lab,ls in [('weak_sink',rust,'Weak loss','-'),('reference',green,'Moderate loss','-'),('fixed_back',blue,'Back fixed at 25 °C','--')]:
            t=case(mode,name)
            ax.plot(v(t,'t_s'),v(t,'surface_C'),color=color,label=lab,lw=2.6,ls=ls)
        ax.set_ylim(20,103)
        ax.set_xlim(0,90 if mode=='stationary' else 5)
        ax.axvline(60 if mode=='stationary' else 1.5,c=muted,ls=':',lw=1)
        ax.set(xlabel='Time (s)',ylabel='Surface temperature (°C)')
    a.text(61,97,'Beam off',size=10,color=muted)
    b.text(1.56,97,'Center passes',size=10,color=muted)
    f.legend(*a.get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False)
    finish(f,'film.png')
    f,a,b=board('Two cure indicators give different thresholds','Left, a replay of the seven neat-Sylgard programs. Right, a 60 s laser exposure in the film model.')
    rows=read('gel_check.csv')
    a.set_title('A    Gel times in the reference study',loc='left')
    a.plot([0,2800],[0,2800],ls=':',lw=1.3,c=muted)
    for subset,color,sym,l in [(rows[:4],green,'o','Ramp'),(rows[4:],rust,'s','Ramp and hold')]:
        a.errorbar(v(subset,'observed_gel_s'),v(subset,'model_gel_s'),xerr=v(subset,'sd_s'),ls='',marker=sym,color=color,markersize=6.5,label=l,capsize=3)
    a.set(xlabel='Published gel time (s)',ylabel='Calculated gel time (s)',xlim=(300,2800),ylim=(300,2800))
    a.legend(loc='upper left',frameon=False,fontsize=10)
    b.set_title('B    Which absorbed fraction?',loc='left')
    rows=read('thresholds.csv')[1::2]
    for i,row in enumerate(rows[:2]):
        for k,y,c,l in [('thermal_30pct_fraction',1-i+.15,blue,'30% heat release'),('required_absorption',1-i-.15,rust,'Gel criterion')]:
            x=100*float(row[k])
            b.barh(y,x,height=.215,color=c,label=l if i==0 else None)
            b.text(x+1.5,y,f'{x:.1f}%',va='center',fontsize=10)
    b.set(yticks=[1,0],yticklabels=['Weak','Moderate'],xlabel='Film absorptance (%)',xlim=(0,101),ylim=(-.5,1.87))
    b.legend(loc='upper left',frameon=False,fontsize=10)
    finish(f,'gel.png')
    for name,wh in [('abstract.png',(1363,500)),('toc.png',(1500,615))]:
        f=plt.figure(figsize=(wh[0]/150,wh[1]/150))
        a=f.add_axes([.025,.09,.44,.83]);b=f.add_axes([.575,.21,.39,.61])
        a.set(xlim=(-5,5),ylim=(-2.6,3.7));a.axis('off')
        a.add_patch(mp.Rectangle((-4.5,-1.95),9,1.6,color='#cbdce3'))
        a.add_patch(mp.Rectangle((-4.5,-.35),9,1.55,color='#f6cc9d'))
        for x in np.arange(-3.9,4.2,.53):
            a.add_patch(mp.Circle((x,.91-.9*(.5+.5*np.sin(3.7*x))),.094,color=ink))
        for x in np.linspace(-2.7,2.7,11):
            a.annotate('',(x,1.27),(x,1.52+1.63*np.exp(-2*(x/2.5)**2)),arrowprops={'arrowstyle':'->','color':rust,'lw':1.8})
        a.text(-4.4,3.39,'808 nm',color=rust,weight='bold',fontsize=13)
        a.text(0,.42,'Carbon black in PDMS',ha='center',va='center',color=ink,fontsize=11,weight='bold',
               bbox=dict(facecolor='#f6cc9d',pad=1,edgecolor='none'))
        a.text(0,-1.1,'Silica support',ha='center',va='center',color=ink,fontsize=11)
        a.text(0,-2.46,'35% absorbed  ·  variable heat loss',ha='center',color=green,fontsize=10)
        b.set_title('Surface over 60 s',loc='left',size=13)
        for key,c,label in [('weak_sink',rust,'96°'),('reference',green,'60°'),('fixed_back',blue,'41°')]:
            r=case('stationary',key)[:1201]
            b.plot(v(r,'t_s'),v(r,'surface_C'),lw=2.6,c=c)
            b.text(62,float(r[1200]['surface_C']),label,color=c,va='center',size=10,weight='bold')
        b.set(xticks=[0,20,40,60],yticks=[25,50,75,100],xlabel='Time (s)',ylabel='°C',xlim=(0,74),ylim=(22,104))
        b.set_ylabel('°C',rotation=0,labelpad=12);b.tick_params(labelsize=10)
        b.grid(axis='y',color='#dce5df')
        finish(f,name)
def validation():
    data=read('bulk_series.csv')
    f,a,b=board('A density test and a force test answer different questions','Left, bulk melt after a volume change. Right, rigid separation of two independently displaced fragments.')
    a.set_title('A    Bulk density at 300 K',loc='left')
    for key,c,label in [('1.02',rust,'COMPASS expanded'),('0.98',green,'COMPASS compressed'),('OPLS',blue,'OPLS native box')]:
        r=[x for x in data if x['group']==key]
        a.plot(v(r,'time_ps'),v(r,'density'),c=c,label=label,lw=1.7)
    a.set(xlabel='Time (ps)',ylabel='Density (g/cm³)',xlim=(0,16))
    a.legend(loc='center right',frameon=False,fontsize=9)
    b.set_title('B    Normal force at the new tilt',loc='left')
    r=read('forces.csv')
    vals=v(r,'ref')
    for mode,c,m,label in [('ref',ink,'o','DFT'),('fit',rust,'^','Fit'),('MACE_D3',green,'D','MACE + D3'),('UFF',blue,'s','UFF')]:
        b.scatter(np.arange(4),v(r,mode),color=c,marker=m,label=label,s=40,zorder=3)
    b.axhline(0,color=muted,lw=.8)
    b.set(xticks=range(4),xticklabels=['Benzene\n2.4 Å','Benzene\n2.9 Å','Naphth.\n2.4 Å','Naphth.\n2.9 Å'],ylabel='Force (kJ mol⁻¹ Å⁻¹)',xlim=(-.45,3.45))
    b.tick_params(axis='x',labelsize=9)
    f.legend(*b.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.75,-.006),frameon=False,ncol=4,fontsize=9,columnspacing=.8)
    finish(f,'validation.png')
def joint():
    r=read('../joint/factorial.csv')
    f,a,b=board('Does the hot thermostat effect depend on the cold setting?','Lines join estimates from the same starts. Parallel lines indicate an additive response on the conductance scale.')
    a.set_title('A    All 12 starts, 0–80 ps',loc='left')
    p=r[-1]
    for L,c,label in [(['drive','weak'],green,'Cold 100 fs'),(['cold','joint'],rust,'Cold 500 fs')]:
        y=[float(p['G_'+k]) for k in L]
        a.plot([0,1],y,color=c,marker='o',lw=2.8,ms=8,label=label)
    a.set(xticks=[0,1],xticklabels=['100 fs','500 fs'],xlabel='Hot damping time',ylabel='G (MW m⁻² K⁻¹)',xlim=(-.26,1.26))
    a.margins(y=.24)
    f.legend(*a.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.26,-.006),frameon=False,ncol=2,fontsize=10)
    b.set_title('B    Interaction in each cell',loc='left')
    for start,stop,c,m,label in [(0,40,blue,'^','First half'),(40,80,rust,'s','Last half'),(0,80,ink,'o','Full')]:
        rr=[x for x in r if int(x['start_ps'])==start and int(x['stop_ps'])==stop]
        b.scatter(v(rr,'G_interaction'),[3,2,1,0],s=52,color=c,marker=m,label=label,zorder=3)
    b.axvline(0,color=muted,lw=1.2,ls=':')
    b.set(yticks=[3,2,1,0],yticklabels=['94603','39317','50021','Pooled'],xlabel='Interaction (MW m⁻² K⁻¹)',ylim=(-.5,3.5))
    f.legend(*b.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.745,-.006),frameon=False,ncol=3,fontsize=10,columnspacing=.65)
    finish(f,'joint.png')
if __name__=='__main__':
    film()
    if (OUT/'bulk_series.csv').exists() and (OUT/'forces.csv').exists():validation()
    if (OUT.parent/'joint/factorial.csv').exists():joint()
