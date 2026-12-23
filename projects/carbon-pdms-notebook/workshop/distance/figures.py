"""Generate the design sketch and quantitative plots from the published tables."""
from drive import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
ink='#18373b';blue='#315c9d';teal='#007367';rust='#b45228';gray='#607577';line='#d7dfd8';paper='#fffefa'
palette=[gray,'#91732b',rust,teal]
names=['Fixed thin','Relaxed thin','Thick · near','Thick · far']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.labelcolor':ink,
    'axes.titlecolor':ink,'xtick.color':gray,'ytick.color':gray,'axes.edgecolor':'#b6c5c3',
    'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':paper,'axes.facecolor':paper,
    'axes.titleweight':'bold','axes.titlepad':12,'axes.titlesize':13,'axes.axisbelow':True})
data=table(out/'summary.csv')
meet=lambda s,m:next(r for r in data if r['seed']==str(s) and r['mode']==m)
def num(s,m,key):return float(meet(s,m)[key])
def store(f,name):
    f.savefig(out/name,dpi=150)
    plt.close(f)
def pad(title,caption):
    f,axes=plt.subplots(1,2,figsize=(11.4,5.6))
    f.subplots_adjust(left=.085,right=.97,bottom=.215,top=.72,wspace=.275)
    for a in axes:a.grid(axis='y',color=line)
    f.text(.038,.91,title,size=18,weight='bold')
    f.text(.039,.845,caption,size=11,color=gray)
    return f,*axes
def abstract():
    for name,shape in [('abstract.png',(1363,500)),('toc.png',(1500,615))]:
        f=plt.figure(figsize=(shape[0]/150,shape[1]/150))
        a=f.add_axes([.035,.14,.45,.72]);b=f.add_axes([.635,.19,.315,.60])
        a.set(xlim=(-2,31),ylim=(-.8,3.1));a.axis('off')
        a.text(-1,2.82,'One side of the carbon sheet',weight='bold',fontsize=12)
        for i,(label,m) in enumerate([('Thin','thin'),('Thick · near','near'),('Thick · far','far')]):
            y=2-i
            hi=num('pooled',m,'period_A')/2
            sink=num('pooled',m if m!='near' else 'thin','period_A')/2
            a.add_patch(Rectangle((0,y-.32),hi,.64,fc='#f6dcbf'))
            a.add_patch(Rectangle((-.65,y-.32),.65,.64,fc=ink))
            a.add_patch(Rectangle((sink-3,y-.32),3,.64,fc=blue))
            a.text(.75,y,label,va='center',fontsize=9.4,weight='bold')
        a.text(-.8,-.78,'Carbon',fontsize=10,weight='bold')
        a.text(9,-.78,'PDMS',color=rust,fontsize=10,weight='bold')
        a.text(19,-.78,'Cold zone',color=blue,fontsize=10,weight='bold')
        b.set_title('Local G · thick cell',loc='left',fontsize=12)
        for s in [*seeds,'pooled']:
            y=[num(s,k,'G_local') for k in ['near','far']]
            b.plot([0,1],y,color=teal if s=='pooled' else '#a6bdb6',marker='o',lw=2.8 if s=='pooled' else 1.25,ms=6 if s=='pooled' else 4)
        b.set(xticks=[0,1],xticklabels=['Near','Far'],xlim=(-.22,1.22),ylabel='MW m⁻² K⁻¹')
        b.tick_params(labelsize=10);b.grid(axis='y',color=line)
        store(f,name)
def main():
    abstract()
    f,a,b=pad('What changes when cooling moves away from the sheet?',
              'Means from 20–100 ps. Each thin line pairs the same preparation. Bold lines pool heat and temperature integrals.')
    for ax,key,title in [(a,'G_local','A    Polymer within 5 Å'),(b,'G_bath','B    Polymer in the cooling zone')]:
        ax.set_title(title,loc='left')
        for s in [*seeds,'pooled']:
            y=[num(s,k,key) for k in ['near','far']]
            ax.plot([0,1],y,color=teal if s=='pooled' else '#98b3ae',lw=3 if s=='pooled' else 1.6,ms=8 if s=='pooled' else 5,marker='o')
            if s=='pooled':
                for i,u in enumerate(y):
                    ax.annotate(f'{u:.1f}',(i,u),xytext=(-9 if i==0 else 9,0),textcoords='offset points',va='center',ha='right' if i==0 else 'left',weight='bold',color=teal)
        ax.set(xticks=[0,1],xticklabels=['Near','Far'],xlim=(-.27,1.27),ylabel='Apparent G (MW m⁻² K⁻¹)',xlabel='Position of cooling zone')
        ax.margins(y=.21)
    store(f,'paired.png')
    f,a,b=pad('Temperatures from the sheet to the cooling zone',
        'Three preparations pooled. The temperature profile folds the two sheet faces together. Each point on the right spans 5 ps.')
    a.set_title('A    Polymer by distance, 20–100 ps',loc='left')
    b.set_title('B    Heat flux over time',loc='left')
    p=table(out/'profile.csv');tr=table(out/'intervals.csv')
    for i,m in enumerate(modes):
        r=[x for x in p if x['mode']==m and x['seed']=='pooled' and x['side']=='both' and float(x['atoms_per_frame'])>=10]
        a.plot([float(x['distance_A']) for x in r],[float(x['T_K']) for x in r],lw=1.9,color=palette[i],label=names[i])
        r=[x for x in tr if x['mode']==m and x['seed']=='pooled']
        b.plot([float(x['start_ps'])+2.5 for x in r],[float(x['flux_GW_m2']) for x in r],lw=1.5,color=palette[i])
    for m in ['thin','far']:
        x=num('pooled',m,'period_A')/2
        a.axvspan(x-3,x,color=blue,alpha=.09)
    b.axvspan(0,20,color='#bdb6a4',alpha=.18)
    a.set(xlabel='Distance from sheet (Å)',ylabel='Kinetic temperature (K)',xlim=(0,30))
    b.set(xlabel='Driven time (ps)',ylabel='Flux through both faces (GW/m²)',xlim=(0,100))
    f.legend(*a.get_legend_handles_labels(),loc='lower center',frameon=False,ncol=4,fontsize=10)
    store(f,'profiles.png')
if __name__=='__main__':main()
