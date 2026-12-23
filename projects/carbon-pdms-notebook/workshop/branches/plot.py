"""Rebuild Study 20 figures using the published tables."""
from run_branches import out,parents
from drive import table
from figures import plt,ink,teal,rust,gray,line,paper,blue
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
modes=['near','far']
palette=[rust,teal]
keys=['flux_GW_m2','gap_local','G_local']
names=['Heat flux','Local temperature drop','Local conductance']
units=['GW m⁻²','K','MW m⁻² K⁻¹']
rows=[v for v in table(out/'windows.csv') if v['start_ps']=='1000' and v['stop_ps']=='1080']
components=table(out/'components.csv')
def num(x):return float(x) if x else np.nan
def comp(m,k,a=1000,b=1080):
    return next(r for r in components if r['mode']==m and r['metric']==k and r['start_ps']==str(a) and r['stop_ps']==str(b))
def save(f,name):
    f.savefig(out/name,dpi=150)
    plt.close(f)
def title(f,h,c):
    f.text(.038,.913,h,size=17,weight='bold')
    f.text(.039,.848,c,size=10.6,color=gray)
def intro():
    for file,(wd,ht) in [('abstract.png',(1363,500)),('toc.png',(1500,615))]:
        f=plt.figure(figsize=(wd/150,ht/150))
        a=f.add_axes([.03,.09,.48,.83])
        a.set(xlim=(0,10),ylim=(0,10))
        a.axis('off')
        a.text(.18,9.15,'Six states at 1 ns',weight='bold',size=12)
        a.text(.18,8.12,'Each state starts four 80 ps runs',color=gray,size=10.5)
        for j,s in enumerate(parents):
            y=6.65-2.35*j
            a.text(.2,y,str(s),va='center',size=9.5)
            for i,color in enumerate(palette):
                yc=y+.48-i*.96
                a.text(2.05,yc,modes[i].capitalize(),color=color,va='center',size=9)
                a.scatter([3.45],[yc],s=36,c=color)
                for t in range(4):
                    y2=yc+(1.5-t)*.215
                    a.plot([3.45,4.7,8.85],[yc,y2,y2],lw=.95,c=color,alpha=.95)
                    a.scatter([8.85],[y2],s=8,c=color)
        a.text(3.45,.19,'1,000 ps',ha='center',size=9)
        a.text(8.85,.19,'1,080 ps',ha='center',size=9)
        b=f.add_axes([.632,.24,.326,.525])
        b.set_title('Within-state spread in G',loc='left',size=11.2)
        vals=[num(comp(m,'G_local')['within_sd']) for m in modes]
        b.barh([1,0],vals,height=.48,color=palette)
        b.set(yticks=[1,0],yticklabels=['Near','Far'],ylim=(-.55,1.55),xlim=(0,max(vals)*1.36),xlabel='SD (MW m⁻² K⁻¹)')
        b.grid(axis='x',color=line)
        for y,v in zip([1,0],vals):b.text(v+max(vals)*.035,y,f'{v:.1f}',va='center',weight='bold',size=10)
        b.tick_params(labelsize=9)
        save(f,file)
def spread():
    f,axes=plt.subplots(1,3,figsize=(11.6,5.8),sharey=True)
    f.subplots_adjust(left=.144,right=.97,bottom=.15,top=.715,wspace=.16)
    title(f,'What changes when the thermostat seeds change?', 'Each dot is one 80 ps run. The dark vertical marks indicate arithmetic means. Each row starts from one molecular state.')
    for j,(ax,k) in enumerate(zip(axes,keys)):
        ax.set_title(names[j],size=12.5)
        ax.grid(axis='x',color=line)
        ax.set_ylim(-.65,5.65)
        ax.set_xlabel(units[j])
        ax.locator_params(axis='x',nbins=5)
        for y in [1.5,3.5]:ax.axhline(y,lw=1,color=line)
        ax.set_yticks(range(5,-1,-1),[str(s)+'   '+m.capitalize() for s in parents for m in modes])
        ax.tick_params(axis='y',length=0,pad=9)
        ax.tick_params(labelsize=10)
        for h,s in enumerate(parents):
            for i,m in enumerate(modes):
                y=5-(h*2+i)
                vals=[num(v[k]) for v in rows if int(v['parent'])==s and v['mode']==m]
                assert len(vals)==4
                ax.hlines(y,min(vals),max(vals),color=palette[i],lw=1.4,alpha=.55)
                ax.scatter(vals,np.array([-.135,.045,-.045,.135])+y,c=palette[i],s=50,ec=paper,lw=.85,zorder=3)
                ax.vlines(np.mean(vals),y-.24,y+.24,color=ink,lw=2.5,zorder=4)
        ax.margins(x=.095)
    save(f,'spread.png')
def variance():
    f,axes=plt.subplots(1,2,figsize=(11.6,5.65),sharex=True,sharey=True)
    f.subplots_adjust(left=.14,right=.965,bottom=.24,top=.71,wspace=.11)
    title(f,'How much variation remains between states?', 'Both estimates use the same scale within a panel. An open circle at zero marks an unresolved between-state component.')
    for ax,m,col in zip(axes,modes,palette):
        ax.set_title(m.capitalize()+' sink',loc='left')
        ax.set_yticks([2,1,0],['Flux','Local drop','Local G'])
        ax.grid(axis='x',color=line)
        ax.set_ylim(-.6,2.6)
        for j,(field,color,name) in enumerate([('within_cv_pct',col,'Within states'),('state_cv_pct',ink,'Between states')]):
            vals=[num(comp(m,k)[field]) for k in keys]
            pos=np.array([2,1,0])+.17-j*.34
            ax.barh(pos,vals,height=.255,color=color,label=name)
            for y,v in zip(pos,vals):
                if v==0:ax.plot(0,y,'o',mfc=paper,mec=ink,mew=1.4,clip_on=False)
                if np.isfinite(v):ax.annotate(f'{v:.1f}%' if v else 'unresolved',(v,y),xytext=(6,0),textcoords='offset points',va='center',size=10)
        ax.set_xlabel('SD as a percentage of the mean',labelpad=8)
    axes[0].set_xlim(0,axes[0].get_xlim()[1]*1.19)
    f.legend(handles=[Line2D([],[],color=c,lw=7,label=l) for c,l in zip([rust,teal,ink],['Within · near','Within · far','Between · corrected'])],ncol=3,loc='lower center',frameon=False)
    save(f,'components.png')
def choices():
    f,axes=plt.subplots(1,2,figsize=(11.6,5.6),sharey=True)
    f.subplots_adjust(left=.105,right=.962,bottom=.2,top=.70,wspace=.17)
    title(f,'Would one run per state give the same answer?', 'Each row shows all 16 ways to pick one near and one far run. Diamonds compare all four runs per state using summed heat.')
    data=table(out/'choices.csv')
    pool=table(out/'contrast.csv')
    for ax,k,l,c in zip(axes,['flux_GW_m2_pct','G_local_pct'],['Heat flux','Apparent local conductance'],[blue,teal]):
        ax.set_title(l,loc='left')
        ax.axvline(0,ls='--',color=gray,lw=1.2)
        ax.set_yticks([2,1,0],[str(s) for s in parents])
        ax.set_ylim(-.45,2.45)
        ax.set_xlabel('Far relative to near (%)',labelpad=10)
        ax.grid(axis='x',color=line)
        for j,s in enumerate(parents):
            vals=sorted(num(v[k]) for v in data if int(v['parent'])==s)
            ref=next(num(v[k]) for v in pool if v['parent']==str(s) and v['start_ps']=='1000' and v['stop_ps']=='1080')
            ax.hlines(2-j,min(vals),max(vals),color=line)
            ax.scatter(vals,2-j+np.array([-.12,.04,-.04,.12]*4),s=30,color=c,alpha=.87,ec=paper,lw=.7,zorder=3)
            ax.scatter([ref],[2-j],marker='D',s=80,c=ink,ec=paper,lw=1.25,zorder=4)
        ax.margins(x=.08)
    save(f,'choices.png')
if __name__=='__main__':intro();spread();variance();choices()
