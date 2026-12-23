"""Study 21 figures from tables in results/crossover."""
from run_cross import out,parents,modes
from drive import table
from figures import plt,ink,teal,rust,gray,line,paper,blue
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb
import numpy as np
arms=table(out/'pools.csv')
effects=table(out/'effects.csv')
pairs=table(out/'pairs.csv')
def arm(h,m,a=0,b=80,p='pooled'):
    return next(v for v in arms if v['parent']==str(p) and v['history']==h and v['mode']==m and int(v['start_ps'])==1000+a and int(v['stop_ps'])==1000+b)
def effect(k,a=0,b=80,p='pooled'):
    return next(v for v in effects if v['parent']==str(p) and v['metric']==k and int(v['start_ps'])==1000+a and int(v['stop_ps'])==1000+b)
def save(f,name):
    f.savefig(out/name,dpi=150)
    plt.close(f)
def heading(f,title,sub):
    f.text(.036,.91,title,weight='bold',size=17)
    f.text(.037,.84,sub,color=gray,size=10.6)
palette={'near':rust,'far':teal}
def sketch():
    for file,(wd,ht) in [('abstract.png',(1363,500)),('toc.png',(1500,615))]:
        f=plt.figure(figsize=(wd/150,ht/150))
        a=f.add_axes([.03,.09,.48,.84])
        a.set(xlim=(0,10),ylim=(0,10))
        a.axis('off')
        a.text(.15,9.13,'Same start, two cooling zones',size=12,weight='bold')
        a.text(.15,7.9,'History to 1 ns',size=10,color=gray)
        a.text(5.5,7.9,'Next 80 ps',size=10,color=gray)
        for j,h in enumerate(modes):
            y=5.96-j*3.25
            a.text(.18,y,h.capitalize(),va='center',color=palette[h],size=11,weight='bold')
            a.scatter([2.32],[y],color=palette[h],s=55,zorder=3)
            for i,m in enumerate(modes):
                yt=y+.77-1.54*i
                a.plot([2.32,3.55,5.08],[y,yt,yt],color=palette[m],lw=2,ls='-' if h==m else '--')
                a.text(5.48,yt,m.capitalize(),va='center',size=10,color=palette[m],weight='bold')
                a.text(7.15,yt,'stay' if h==m else 'switch',color=gray,va='center',size=9)
        a.text(.18,.41,'3 packings  ·  6 starts  ·  24 pairs',size=10)
        b=f.add_axes([.633,.25,.318,.51])
        b.set_title('Sheet heat flux',loc='left',size=12)
        values=[float(arm('both',m)['flux_GW_m2']) for m in modes]
        b.barh([1,0],values,color=[rust,teal],height=.52)
        b.set(yticks=[1,0],yticklabels=['Near','Far'],xlabel='GW m⁻²',ylim=(-.55,1.55),xlim=(0,max(values)*1.37))
        b.grid(axis='x',color=line)
        b.tick_params(labelsize=9)
        for y,v in zip([1,0],values):b.text(v+.035*max(values),y,f'{v:.2f}',size=10,va='center',weight='bold')
        save(f,file)
def matrix():
    f,axes=plt.subplots(1,2,figsize=(11.5,5.25))
    f.subplots_adjust(left=.132,right=.96,wspace=.41,bottom=.165,top=.695)
    heading(f,'Does the earlier cooling location matter?', 'Read across a row to change the sink while holding the initial states fixed. Each cell combines twelve 80 ps runs.')
    for ax,k,title,color,fmt in zip(axes,['flux_GW_m2','G_local'],['Sheet heat flux  ·  GW m⁻²','Local G  ·  MW m⁻² K⁻¹'],[teal,blue],['.2f','.1f']):
        ax.set_title(title,size=12.6,pad=15)
        vals=np.array([[float(arm(h,m)[k]) for m in modes] for h in modes])
        ax.set(xlim=(0,2),ylim=(0,2),xticks=[.5,1.5],xticklabels=['Near now','Far now'],yticks=[1.5,.5],yticklabels=['Near before','Far before'])
        ax.tick_params(length=0,pad=9)
        for spine in ax.spines.values():spine.set_visible(False)
        for j,h in enumerate(modes):
            for i,m in enumerate(modes):
                val=vals[j,i]
                t=.10+.90*(val-vals.min())/max(np.ptp(vals),1e-8)
                c=np.array(to_rgb(color))*t+np.array(to_rgb(paper))*(1-t)
                text=paper if t>.70 else ink
                ax.add_patch(Rectangle((i+.008,1-j+.01),.984,.98,fc=c))
                ax.text(i+.5,1.58-j,format(val,fmt),ha='center',va='center',size=19,color=text,weight='bold')
                ax.text(i+.5,1.25-j,'Stay' if h==m else 'Switch',ha='center',va='center',size=10,color=text)
    save(f,'matrix.png')
def transient():
    f,axes=plt.subplots(1,2,figsize=(11.5,5.9),sharex=True)
    f.subplots_adjust(left=.085,right=.968,wspace=.26,bottom=.235,top=.70)
    heading(f,'Heat entering and leaving the polymer', 'Solid lines keep the original sink. Dashed lines switch at 1 ns. Color identifies the current sink. Each point spans 20 ps.')
    for ax,k,title in zip(axes,['flux_GW_m2','sink_flux_GW_m2'],['From sheet to PDMS','Removed by the sink']):
        ax.set_title(title,loc='left')
        ax.grid(axis='y',color=line)
        ax.set(xlim=(-2,82),xticks=[10,30,50,70],xlabel='Time since branching (ps)',ylabel='Flux (GW m⁻²)')
        for h in modes:
            for m in modes:
                vals=[float(arm(h,m,t,t+20)[k]) for t in range(0,80,20)]
                ax.plot([10,30,50,70],vals,marker='o' if h==m else 's',ls='-' if h==m else '--',lw=2,ms=5.4,
                    color=palette[m],label=h.capitalize()+' → '+m)
    lo=min(0,min(a.get_ylim()[0] for a in axes));hi=max(a.get_ylim()[1] for a in axes)
    for ax in axes:
        ax.set_ylim(lo,hi)
        if lo<0:ax.axhline(0,color=gray,lw=.9)
    f.legend(*axes[0].get_legend_handles_labels(),ncol=4,loc='lower center',frameon=False,fontsize=10.5)
    save(f,'transient.png')
def matched():
    f,axes=plt.subplots(1,2,figsize=(11.5,5.85),sharey=True)
    f.subplots_adjust(left=.16,right=.96,wspace=.18,bottom=.165,top=.715)
    heading(f,'Would the direction change with another seed pair?', 'Each dot compares two runs from identical coordinates and velocities. Diamonds use all four seed pairs in the row.')
    for ax,k,title,unit in zip(axes,['flux_GW_m2','G_local'],['Change in sheet heat flux','Change in local G'],['GW m⁻²','MW m⁻² K⁻¹']):
        ax.set_title(title,loc='left')
        ax.set(ylim=(-.6,5.6),yticks=range(5,-1,-1),yticklabels=[str(s)+'  ·  '+h for s in parents for h in modes],xlabel='Current far minus near ('+unit+')')
        ax.grid(axis='x',color=line)
        ax.axvline(0,color=gray,ls='--',lw=1.3)
        for y in [1.5,3.5]:ax.axhline(y,lw=1,color=line)
        for j,s in enumerate(parents):
            for i,h in enumerate(modes):
                y=5-2*j-i
                vals=[float(r[k+'_change']) for r in pairs if r['history']==h and r['parent']==str(s) and r['start_ps']=='1000' and r['stop_ps']=='1080']
                ref=float(effect(k,p=s)[h+'_start'])
                ax.hlines(y,min(vals),max(vals),color=palette[h],lw=1.4,alpha=.55)
                ax.scatter(vals,y+np.array([-.14,.09,-.055,.155]),s=45,color=palette[h],ec=paper,lw=.8,zorder=3)
                ax.scatter([ref],[y],marker='D',s=70,color=ink,ec=paper,zorder=4)
        ax.margins(x=.085)
    save(f,'matched.png')
if __name__=='__main__':sketch();matrix();transient();matched()
