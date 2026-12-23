"""Regenerate the self-contained audit using the notebook's saved results."""
import re,base64,html
from compare import data,R
from pathlib import Path
from studies import studies
base=Path(__file__).resolve().parent
def source(filename):return (base/filename).read_text(encoding='utf8')
def link(m):
    label,url=m.groups()
    if not url.startswith('https://'):url='https://doi.org/'+url
    return f'<a href="{html.escape(url)}">{label}</a>'
def refs(s):return re.sub(r'\[([^\[\]|]+)\|([^\]]+)\]',link,s)
def select(path,**keys):return [r for r in data(path) if all(r[k]==str(v) for k,v in keys.items())]
def table(labels,rows,highlight=None):
    t='<div class="scroller" tabindex="0"><table><thead><tr>'+''.join(f'<th scope="col">{k}</th>' for k in labels)+'</tr></thead><tbody>'
    for i,r in enumerate(rows):
        assert len(r)==len(labels)
        t+=('<tr class="hot">' if i==highlight else '<tr>')+''.join(f'<td>{x}</td>' for x in r)+'</tr>'
    return t+'</tbody></table></div>'
def cards():
    items=[]
    for i,(title,verdict,premise,evidence,change,files) in enumerate(studies,1):
        for f in files.split(' · '): assert (R/f).is_file(),f
        items.append(f'<details id="s{i:02}" open><summary><span>{i:02}</span>{title}<span class="status">{verdict}</span></summary>'
                     f'<dl><dt>Premise &amp; sources</dt><dd>{refs(premise)}</dd><dt>Evidence</dt><dd>{evidence}</dd>'
                     f'<dt>Change</dt><dd>{change}</dd><dt>Under results/</dt><dd><code>{files}</code></dd></dl></details>')
    assert len(items)==16
    return ''.join(items)

def probability(p):
    m,e=f'{float(p):.2e}'.split('e')
    return f'{m} × 10<sup>{int(e)}</sup>'
def profiles():
    src=data('review/pulse_sensitivity.csv')
    rows=[]
    grid=inverse=0
    for branch,label in [('release','Release'),('both100','Both at 100 fs'),('hot500','Hot 500 fs'),('cold500','Cold 500 fs')]:
        for E in ('1000','1600'):
            def pick(s,n):
                return next(r for r in src if (r['branch'],r['isolated_equivalent_K'],r['source'],r['shells'])==(branch,E,s,str(n)))
            fine=[pick(s,960) for s in ('instant','10ns')]
            for r in fine:
                grid=max(grid,abs(float(r['probe_peak_K'])-float(pick(r['source'],480)['probe_peak_K'])))
                inverse=max(inverse,float(r['laplace_error_K']))
            rows.append([label,E]+[f"{float(r['probe_peak_K']):.1f}" for r in fine]+[probability(r['probability_in_10us']) for r in fine])
    return dict(sensor=f'{grid:.3g}',inverse=f'{inverse:.3g}',pulses=table(['Source of G','Energy label · K','Instant · K','10 ns · K','P · instant','P · 10 ns'],rows))

def render():
    def main(folder,**filters):
        return select(folder+'/windows.csv',cell='pooled',start_ps=0,stop_ps=80,**filters)[0]
    c=main('cold')
    h=main('damping')
    f=main('matched',split='all',branch='release')
    assert c['G_phase_100']==h['G_phase_100']
    rows=[]
    for name,r,t,d in [('Both at 100 fs',c,'_100','Reference'),('Hot only at 500 fs',h,'_500',''),('Cold only at 500 fs',c,'_500',''),('Free release',f,'','Off')]:
        flux,gap,g,local,storage=[float(r[k+t]) for k in ['heat_flux_MW_m2','drop_K','G_phase','G_local','delta_polymer']]
        rows.append([name,f'{flux/1000:.3f}',f'{gap:.2f}',f'{g:.2f}',d or f"{float(r['G_ratio'])-1:+.1%}",f'{local:.2f}',f'{storage*4184e18/6.02214076e23:+.2f}'])
    panel=table(['Setting','Flux · GW/m²','Gap · K','G · whole','Change','G · near','PDMS ΔE · aJ'],rows,2)
    brief=(R/'cold/discussion.html').read_text(encoding='utf8').split('<!--TABLE-->')[0]
    img=base64.b64encode((R/'cold/cold.png').read_bytes()).decode()
    errors=[float(x['end_max_error_pct']) for x in select('cold/checks.csv',cold_fs=500)]
    mix=[float(x['force_difference_pct']) for x in data('review/mixing.csv')]
    n=[int(x['within_10A']) for x in select('review/boundary_neighbors.csv',branch='drive',step=0)]
    assert len(errors)==len(n)==len(mix)==12 and len(data('review/boundary_neighbors.csv'))==96
    ctx=dict(styles=source('review.css'),brief=brief,panel=panel,image=img,studies=cards(),
             error=f'{max(errors):.3f}',neighbors=f'{min(n)}–{max(n)}',mix=f'{min(mix):.2f}–{max(mix):.2f}',
             flux=f"{float(c['heat_ratio'])-1:+.1%}",gap=f"{float(c['gap_ratio'])-1:+.1%}",g=f"{float(c['G_ratio'])-1:+.1%}",
             add=f"{float(c['G_phase_500'])+float(h['delta_G']):.2f}",multiply=f"{float(c['G_phase_500'])*float(h['G_ratio']):.2f}",**profiles())
    doc=re.sub(r'@@([a-z]+)@@',lambda m:ctx[m[1]],refs(source('review.template.html')))
    assert '@@' not in doc
    return doc
if __name__=='__main__':
    path=R.parent/'review.html'
    path.write_text(render(),encoding='utf8')
    print(path,path.stat().st_size)
