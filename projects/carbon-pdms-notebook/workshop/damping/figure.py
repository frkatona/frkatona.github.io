"""Draw the matched damping comparison from the archived tables."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from launch import SEEDS,DEST

ink='#1d383a'
colors={'100':'#b25023','500':'#006e72','off':'#68607f'}
def rows(name):
    with (DEST/name).open() as f:return list(csv.DictReader(f))
def plot():
    pairs=rows('pairs.csv')
    traces=rows('running.csv')
    plt.rcParams.update({'font.size':11.6,'axes.labelcolor':ink,'text.color':ink,'xtick.color':ink,
        'ytick.color':ink,'axes.edgecolor':'#99ada8','axes.spines.top':False,
        'axes.spines.right':False,'figure.facecolor':'#fffefa','axes.facecolor':'#fffefa'})
    fig,(left,right)=plt.subplots(1,2,figsize=(11.5,6.25))
    fig.subplots_adjust(left=.136,right=.97,wspace=.30,top=.754,bottom=.217)
    fig.text(.042,.915,'Holding the start fixed and weakening the hot bath',fontsize=18,weight='bold')
    fig.text(.043,.855,'Each pair starts from the same coordinates and velocities. Only the hot damping time changes.',color='#496364')
    left.set_title('A   Each pair over 80 ps',fontsize=14,weight='bold',loc='left',pad=14)
    right.set_title('B   All pairs, increasing duration',fontsize=14,weight='bold',loc='left',pad=14)
    ytick=[]; labels=[]
    for j,s in enumerate(SEEDS):
        for i in range(4):
            r=next(x for x in pairs if x['cell']==str(s) and int(x['split'])==i+1)
            y=13-(j*5+i)
            ytick.append(y)
            labels.append(f'{s}   ·   {i+1}')
            x=[float(r['G_phase_'+k]) for k in ('100','500')]
            left.plot(x,[y,y],color='#8da39c',lw=2,zorder=1)
            for a,c,m in zip(x,('100','500'),('o','D')):
                left.scatter(a,y,marker=m,c=colors[c],s=48,edgecolor='white',lw=.75,zorder=3)
    left.set_yticks(ytick,labels,fontsize=10.8)
    left.tick_params(axis='y',length=0,pad=9)
    left.spines['left'].set_visible(False)
    left.set_ylim(-.7,13.7)
    left.set_xlim(left=0)
    left.set_xlabel('G (MW m⁻² K⁻¹)',labelpad=9)
    left.grid(axis='x',color='#dae3df',lw=.7)
    for c in colors:
        selected=[r for r in traces if r['hot_fs']==c]
        t=np.array([float(r['stop_ps']) for r in selected])
        g=np.array([float(r['G']) if r['G'] else np.nan for r in selected])
        right.plot(t,g,color=colors[c],lw=2.3,ls='--' if c=='off' else '-')
        if c!='off':
            take=np.isin(t,[10,20,40,80])
            right.scatter(t[take],g[take],s=38,marker='o' if c=='100' else 'D',color=colors[c],zorder=3)
    right.set(xlim=(0,82),xticks=[0,10,20,40,60,80])
    right.set_ylim(bottom=min(0,right.get_ylim()[0]))
    right.grid(axis='y',color='#dae3df',lw=.7)
    right.set_ylabel('Cumulative G (MW m⁻² K⁻¹)',labelpad=8)
    right.set_xlabel('Time included since the split (ps)',labelpad=9)
    handles=[Line2D([],[],lw=2.1,marker=m,ls=ls,color=colors[k],label=l) for k,m,ls,l in
             [('100','o','-','100 fs  ·  original'),('500','D','-','500 fs  ·  weaker coupling'),('off',None,'--','Both baths off  ·  earlier reference')]]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.015),ncol=3,frameon=False,fontsize=11.1)
    fig.savefig(DEST/'damping.png',dpi=175)
    plt.close(fig)
if __name__=='__main__':plot()
