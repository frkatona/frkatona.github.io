"""Study 19. Use the predeclared windows and show all independent preparations."""
from run_ns import *
from drive import table
from figures import plt,ink,teal,rust,gray,line,paper,blue
import numpy as np
from matplotlib.patches import Rectangle
windows=table(out/'windows.csv')
blocks=table(out/'blocks.csv')
checks=table(out/'comparison.csv')
families=list(dict.fromkeys(v['seed'] for v in checks if v['seed']!='pooled'))
pal={'near':rust,'far':teal}
def collect(rows,s,m,k):
    return np.array([float(v[k]) if v[k] else np.nan for v in rows if v['seed']==s and v['mode']==m])
def save(f,name):
    f.savefig(out/name,dpi=150)
    plt.close(f)
def heading(f,title,desc):
    f.text(.038,.916,title,size=17,weight='bold')
    f.text(.039,.846,desc,size=10.4,color=gray)
def panels(title,desc):
    f,(a,b)=plt.subplots(1,2,figsize=(11.4,5.55))
    f.subplots_adjust(left=.085,right=.967,bottom=.215,top=.72,wspace=.33)
    for ax in (a,b):ax.grid(axis='y',color=line)
    heading(f,title,desc)
    return f,a,b
def abstract():
    for name,shape in [('abstract.png',(1363,500)),('toc.png',(1500,615))]:
        f=plt.figure(figsize=(shape[0]/150,shape[1]/150))
        a=f.add_axes([.03,.12,.49,.78]);b=f.add_axes([.647,.205,.318,.59])
        a.set(xlim=(-.3,10.5),ylim=(-.6,4.5));a.axis('off')
        a.text(0,4,'One graphene sheet in PDMS',weight='bold',fontsize=12)
        for i,m in enumerate(pal):
            y=3.05-1.08*i
            a.add_patch(Rectangle((0,y-.3),9.6,.6,fc='#f7e2c8'))
            a.add_patch(Rectangle((0,y-.3),.24,.6,fc=ink))
            a.add_patch(Rectangle((4.25 if i==0 else 8.58,y-.3),1.02,.6,fc=pal[m]))
            a.text(.55,y,m.capitalize()+' sink',ha='left',va='center',size=10,color=pal[m],weight='bold')
        a.text(0,1.03,'360 ps',size=9);a.text(4.8,1.03,'680',ha='center',size=9);a.text(9.6,1.03,'1 ns',ha='right',size=9)
        for i in range(8):
            a.add_patch(Rectangle((1.2*i,.5),1.13,.31,fc=blue if i<4 else '#759abe'))
        a.text(0,-.06,'Two 320 ps windows · eight 80 ps blocks',fontsize=9)
        b.set_title('Heat flux  ·  GW m⁻²',loc='left',fontsize=11)
        for s in families+['pooled']:
            vals=[collect(windows,s,m,'flux_GW_m2')[2] for m in pal]
            heavy=s=='pooled'
            b.plot([0,1],vals,marker='o',ms=5 if heavy else 3.4,lw=2.5 if heavy else 1.15,color=ink if heavy else '#91b5b0')
        b.set(xticks=[0,1],xticklabels=['Near','Far'],xlim=(-.2,1.2));b.grid(axis='y',color=line)
        b.tick_params(labelsize=9)
        save(f,name)

def currents():
    f,a,b=panels('What changes when heat travels farther?', 'Small points span 80 ps. Heavy segments pool the signed heat and the relevant denominators over each 320 ps interval.')
    for ax,k,title,ylabel in [(a,'flux_GW_m2','A    Heat leaving the sheet','Flux (GW m⁻²)'),(b,'G_local','B    Apparent local conductance','G (MW m⁻² K⁻¹)')]:
        ax.set_title(title,loc='left');ax.axvline(680,ls=':',c=gray,lw=1)
        for m,c in pal.items():
            vals=collect(blocks,'pooled',m,k)
            avg=collect(windows,'pooled',m,k)
            ax.plot(np.arange(400,1000,80),vals,'o-' if m=='near' else 's-',color=c,lw=1.2,alpha=.76,ms=4.6,label=m.capitalize()+' sink')
            ax.hlines(avg[:2],[365,685],[675,995],color=c,lw=3)
        ax.set(xlim=(355,1005),xticks=[360,520,680,840,1000],xlabel='Driven time (ps)',ylabel=ylabel)
    f.legend(*a.get_legend_handles_labels(),ncol=2,loc='lower center',frameon=False)
    save(f,'heat.png')
def noise():
    f,a,b=panels('Does averaging longer reduce fluctuations?', 'Lines follow the same six trajectories. Each point is a median over eight short windows or two long windows.')
    for ax,k,title,label in [(a,'storage','A    Polymer energy storage','Absolute storage (%)'),(b,'halves','B    Change in local G','Difference between halves (%)')]:
        ax.set_title(title,loc='left')
        ax.axhspan(0,10,color='#e1eee7',zorder=0)
        for m,c in pal.items():
            for i,s in enumerate(families):
                y=[collect(checks,s,m,k+str(d))[0] for d in (80,320)]
                ax.plot([0,1],y,'o-' if m=='near' else 's--',color=c,lw=1.7,ms=5,alpha=.87,label=m.capitalize()+' sink' if i==0 else None)
        ax.set(xticks=[0,1],xticklabels=['80 ps','320 ps'],xlim=(-.12,1.12),ylabel=label,xlabel='Window length',ylim=(0,None))
    f.legend(*a.get_legend_handles_labels(),ncol=2,loc='lower center',frameon=False)
    save(f,'noise.png')
def structure():
    f,axes=plt.subplots(3,3,figsize=(11.4,7.9),sharex=True,sharey='row')
    f.subplots_adjust(left=.1,right=.97,bottom=.145,top=.785,wspace=.09,hspace=.19)
    f.text(.038,.934,'Do shifts in packing accompany shifts in G?',size=17,weight='bold')
    f.text(.039,.882,'Each column follows one parent preparation. Points are 80 ps estimates. Dotted lines separate the two primary windows.',size=10.2,color=gray)
    for j,s in enumerate(families):
        axes[0,j].set_title('Preparation '+s,fontsize=12)
        for i,(k,desc) in enumerate([('contacts_nm2','Contact atoms\nper nm²'),('pz_atm','Normal pressure\n(atm)'),('G_local','Local G\n(MW m⁻² K⁻¹)')]):
            ax=axes[i,j];ax.grid(axis='y',color=line)
            ax.axvline(680,ls=':',color=gray,lw=1)
            for m,c in pal.items():
                ax.plot(np.arange(400,1000,80),collect(blocks,s,m,k),'o-' if m=='near' else 's--',color=c,ms=4,lw=1.5,label=m.capitalize()+' sink')
            if j==0:ax.set_ylabel(desc,fontsize=10.5)
            if i==2:ax.set_xlabel('Driven time (ps)',fontsize=10.5)
            ax.set(xticks=[400,560,800,960],xlim=(358,1002))
            ax.tick_params(labelsize=9)
    f.legend(*axes[0,0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False)
    save(f,'packing.png')
if __name__=='__main__':abstract();currents();noise();structure()
