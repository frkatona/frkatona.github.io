/* Build planner: odds engine and interface. Data comes from planner-data.js. */
(function(root){
const P=root.PLAN,SK=P.skills,FO=P.fortunes,EV=P.events,N=SK.length,MAX=P.maxLevel;
const T=1,TIER=2,KIND=4,CD=5,DESC=6,DEP=7,DIS=8,REP=9,NOTE=10,BARD=P.trees.indexOf('Bard');
const AREA_LV=[[2,5],[6,10],[11,15],[16,20]],START=[1,5,10,15],READY=[4,9,14,19];

/* ---- odds engine ---- */
const mult=(n,l)=>{let p=null;for(const q of n){if(q[0]===l)return q[1];if(q[0]>l)return p?p[1]+(q[1]-p[1])*(l-p[0])/(q[0]-p[0]):q[1];p=q}return n[n.length-1][1]};
// chance that one offer slot rolls each tier, by level (index 1-5)
const TP=Array.from({length:MAX+1},(_,l)=>{const c=P.nodes.map(n=>Math.min(1,Math.max(0,(mult(n,l)-1)/99)));const p=[0,0,0,0,0,0];let used=0;for(let t=5;t>1;t--){p[t]=Math.max(0,c[t-2]-used);used=Math.max(used,c[t-2])}p[1]=1-used;return p});
const minLevel=[0,2,2,2,2,2];for(let t=1;t<6;t++){let l=2;while(l<=MAX&&TP[l][t]<=0)l++;minLevel[t]=l}
const kids=SK.map(()=>[]),lower=SK.map(()=>[]);
SK.forEach((s,i)=>{if(s[DEP]>=0)kids[s[DEP]].push(i);for(const r of s[REP])lower[r].push(i)});

function simSkills(want,o,runs){
 const W=[...want],w=new Uint8Array(N);W.forEach(i=>w[i]=1);
 const seen=W.map(()=>new Uint32Array(MAX+1)),own=new Uint32Array(MAX+1),all=new Uint32Array(MAX+1),at=new Int32Array(N);
 const base=[[],[],[],[],[],[]];SK.forEach((s,i)=>{if(o.trees[s[T]]&&(o.old||s[DEP]<0))base[s[TIER]].push(i)});
 const wi=new Int32Array(N).fill(-1);W.forEach((i,k)=>wi[i]=k);
 for(let r=0;r<runs;r++){
  const L=base.map(a=>a.slice()),pos=new Int16Array(N).fill(-1),got=new Uint8Array(N),no=new Uint8Array(N),first=new Uint8Array(W.length);
  L.forEach(a=>a.forEach((id,i)=>pos[id]=i));
  const rem=id=>{const p=pos[id];if(p<0)return;const a=L[SK[id][TIER]],z=a.pop();if(z!==id){a[p]=z;pos[z]=p}pos[id]=-1};
  const put=id=>{if(pos[id]<0){const a=L[SK[id][TIER]];pos[id]=a.length;a.push(id)}};
  let have=0;
  const take=id=>{if(got[id])return;got[id]=1;rem(id);if(w[id])have++;for(const d of SK[id][DIS]){no[d]=1;rem(d)}for(const d of lower[id]){no[d]=1;rem(d)}for(const c of kids[id])if(!got[c]&&!no[c]&&o.trees[SK[c][T]])put(c)};
  o.start.forEach(take);
  for(let lv=1;lv<=MAX;lv++){
   if(lv>1){
    const ch=[];
    for(let k=0;k<o.options;k++){
     let x=Math.random(),t=5;const p=TP[lv];while(t>1&&(x-=p[t])>=0)t--;
     let a=L[t];if(!a.length){const any=L.flat();if(!any.length)break;a=any}
     const id=a[Math.random()*a.length|0];rem(id);ch.push(id)}
    ch.forEach(put);
    let best=-1;const safe=[];
    for(const id of ch){if(w[id]){const k=wi[id];if(!first[k])first[k]=lv;if(best<0||SK[id][TIER]>SK[best][TIER])best=id}else if(!SK[id][DIS].some(d=>w[d]&&!got[d]))safe.push(id)}
    if(best<0){const a=safe.length?safe:ch;if(a.length)best=a[Math.random()*a.length|0]}
    if(best>=0)take(best)}
   own[lv]+=have;if(have===W.length)all[lv]++}
  for(let k=0;k<W.length;k++){const l=o.start.includes(W[k])?1:first[k];if(l)for(let j=l;j<=MAX;j++)seen[k][j]++}
  }
 return{ids:W,seen:seen.map(a=>Array.from(a,x=>x/runs)),own:Array.from(own,x=>x/runs),all:Array.from(all,x=>x/runs)}}

function simFortunes(want,o,runs){
 const W=[...want],wi=new Map(W.map((f,k)=>[f,k])),own=new Uint32Array(MAX+1),all=new Uint32Array(MAX+1),area=W.map(()=>[0,0,0,0]),run=new Uint32Array(W.length);
 const pick=a=>a[Math.random()*a.length|0],roll=c=>1+(Math.random()*99|0)<c;let evs=0;
 for(let r=0;r<runs;r++){
  const used=new Uint8Array(EV.length),got=new Uint8Array(W.length),met=new Uint8Array(W.length);let have=0;const hist=new Uint8Array(MAX+1);
  for(let a=0;a<4;a++){
   const ter=o.terrain[a]>=0?o.terrain[a]:pick(P.areas[a]),time=Math.random()<.5?1:2;let lv=START[a],room=0,ev=0,shop=0,last='';
   const visit=strict=>{
    evs++;const fort=Math.random()<.5?1:0,ok=[];let sum=0;
    for(let i=0;i<EV.length;i++){const e=EV[i];if(used[i]||!(e[2]>>ter&1)||(e[3]&&e[3]!==time)||e[4]>lv)continue;if(strict?(e[6]||e[5]):e[5]!==fort)continue;ok.push(i);sum+=e[1]}
    if(!ok.length)return;let x=Math.random()*sum,i=0;while(i<ok.length-1&&(x-=EV[ok[i]][1])>=0)i++;const e=EV[ok[i]];if(!e[7])used[ok[i]]=1;
    let b=null;for(const f of e[8]){const k=wi.get(f[0]);if(k===undefined)continue;if(!met[k]){met[k]=1;area[k][a]++}if(!got[k]&&(!b||f[1]>b[1]))b=f}
    if(b&&Math.random()<b[1]){got[wi.get(b[0])]=1;have++}};
   for(let depth=0;depth<14;depth++){
    if(last==='hard'){last='rest';shop++;room++;continue}
    const ready=lv>=READY[a];
    if(ready){if(ev<2){visit(true);ev++;last='event';room++;hist[lv]=have;continue}break}
    let list,n=2+(Math.random()*2|0);
    if(room>=8)list=[['fight',100]];
    else if(room>=2&&!ev){list=[['event',100]];n=1}
    else if(room>=2&&!shop)list=[['shop',100],['event',75],['fight',50],['treasure',20],['hard',75]];
    else if(!room){list=[['fight',100]];n=1}
    else if(last==='fight')list=[['shop',20],['event',75],['fight',50],['treasure',20],['hard',75]];
    else list=[['fight',100],['event',100],['shop',15],['hard',75]];
    let c=list.filter(x=>(x[0]!=='event'||ev<3)&&roll(x[1])).map(x=>x[0]);if(!c.length)c=['fight'];
    for(let i=c.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[c[i],c[j]]=[c[j],c[i]]}c=c.slice(0,n);if(c.includes('shop'))shop++;
    const go=c.includes('event')?'event':c.includes('fight')?'fight':c.includes('hard')?'hard':c[0];
    if(go==='event'){visit(false);ev++}else if(go==='fight'||go==='hard')lv++;
    last=go;room++;hist[lv]=Math.max(hist[lv],have)}
   hist[AREA_LV[a][1]]=have}
  let h=0;for(let l=1;l<=MAX;l++){h=Math.max(h,hist[l]);own[l]+=h;if(h===W.length)all[l]++}
  for(let k=0;k<W.length;k++)if(met[k])run[k]++}
 return{ids:W,area:area.map(a=>a.map(x=>x/runs)),run:Array.from(run,x=>x/runs),own:Array.from(own,x=>x/runs),all:Array.from(all,x=>x/runs),events:evs/runs}}

// o.old: before the 26 November 2026 patch, upgrades could be offered without their base skill
// chance that a skill is offered at least once between two levels, if it's in the pool from the first
function poolSize(o){const n=[0,0,0,0,0,0],s=new Set(o.start);SK.forEach((k,i)=>{if(o.trees[k[T]]&&!s.has(i)&&(o.old||k[DEP]<0||s.has(k[DEP])))n[k[TIER]]++});return n}
function offerChance(id,o,from,to,n=poolSize(o)){let miss=1;const t=SK[id][TIER];for(let l=from;l<=to;l++)miss*=1-Math.min(1,o.options*TP[l][t]/Math.max(1,n[t]));return 1-miss}
const need=(id,o)=>{const r=[];if(!o.old)for(let d=SK[id][DEP];d>=0;d=SK[d][DEP])r.unshift(d);return r};
function earliest(skills,forts,o){
 const list=[...skills].filter(i=>!o.start.includes(i)).sort((a,b)=>minLevel[SK[a][TIER]]-minLevel[SK[b][TIER]]||need(a,o).length-need(b,o).length),at=new Map();let l=1,why='';
 for(const i of list){let x=Math.max(l+1,minLevel[SK[i][TIER]]);at.set(i,x);l=x}
 if(list.length){const top=Math.max(...list.map(i=>SK[i][TIER]));why=l===minLevel[top]&&l>list.length+1?'Tier '+top+' skills aren’t offered before level '+minLevel[top]+'.':list.length+(list.length>1?' skills take '+list.length+' level-ups.':' skill takes 1 level-up.')}
 let f=0,fw='';
 for(const i of forts){let b=99;EV.forEach(e=>{if(e[8].some(x=>x[0]===i))for(let a=0;a<4;a++)for(const t of P.areas[a])if((e[2]>>t&1)&&(o.terrain[a]<0||o.terrain[a]===t))b=Math.min(b,Math.max(START[a]+1,a?0:e[4]))});if(b>f){f=b;fw=FO[i][0]+(b>90?' can’t appear in the areas you picked.':' isn’t found before level '+b+'.')}}
 const k=forts.size;if(k&&P.slots[Math.min(k,4)-1]>f){f=P.slots[Math.min(k,4)-1];fw='Fortune slot '+Math.min(k,4)+' opens at level '+f+'.'}
 return f>l?{level:f,why:fw}:{level:l,why}}
root.PlanSim={simSkills,simFortunes,offerChance,poolSize,earliest,TP,minLevel,need,AREA_LV};
if(typeof document==='undefined')return;

/* ---- interface ---- */
const $=s=>document.querySelector(s),el=(t,p={},...c)=>{const e=document.createElement(t);for(const k in p)k in e?e[k]=p[k]:e.setAttribute(k,p[k]);e.append(...c);return e};
const st={skills:new Set(),forts:new Set(),trees:P.trees.map(()=>true),options:P.options,cls:0,terrain:[-1,-1,-1,-1],view:'skills',old:false,bard:[]};
const opts=()=>({old:st.old,trees:st.old?st.trees.map((v,t)=>v&&t!==BARD):st.trees,options:st.options,terrain:st.terrain,start:P.classes[st.cls][2]});
const isF=k=>k[0]==='f',num=k=>+k.slice(1),name=k=>(isF(k)?FO:SK)[num(k)][0],inBuild=k=>(isF(k)?st.forts:st.skills).has(num(k));
const areaOf=l=>l<=5?1:l<=10?2:l<=15?3:4,pc=x=>x<=0?'0%':x<.001?'<0.1%':x<.1?(x*100).toFixed(1)+'%':Math.round(x*100)+'%';
const icon=(k,size=42)=>{const p=(isF(k)?FO:SK)[num(k)][isF(k)?2:3],i=el('i',{className:'ic'});i.style.cssText=`--s:${size}px;--x:${p%21};--y:${p/21|0}`;return i};
function btn(k,size){const b=el('button',{type:'button',className:'sk'+(!isF(k)&&!SK[num(k)][KIND]?' round':'')},icon(k,size));b.dataset.k=k;b.setAttribute('aria-label',name(k));b.setAttribute('aria-pressed',inBuild(k));return b}

let say='';
function add(k){
 say='';const i=num(k);if(inBuild(k))return;
 if(isF(k)){if(st.forts.size>=4){say='You can only equip 4 Fortunes. Remove one first.';return draw()}st.forts.add(i);return change()}
 const o=opts();if(st.old&&SK[i][T]===BARD){say='The Bard arrived with the November patch.';return draw()}
 const over=st.old&&SK[i][REP].find(x=>st.skills.has(x));if(over!==undefined&&over!==false){say=`${SK[over][0]} already replaces ${SK[i][0]}.`;return draw()}
 const chain=[...need(i,o),i],cur=[...st.skills],hit=cur.find(c=>chain.some(x=>SK[x][DIS].includes(c)||SK[c][DIS].includes(x)));
 if(hit!==undefined){say=`${SK[i][0]} can’t be combined with ${SK[hit][0]}.`;return draw()}
 const more=chain.filter(x=>x!==i&&!st.skills.has(x)&&!o.start.includes(x));chain.forEach(x=>st.skills.add(x));
 if(more.length)say=`Also added ${list(more)}, which has to come first.`;
 if(st.old)prune();
 if(!st.trees[SK[i][T]]){st.trees[SK[i][T]]=true;say=`Put the ${P.trees[SK[i][T]]} tree back in the pool.`}
 change()}
const list=a=>a.map(x=>SK[x][0]).join(', ').replace(/, ([^,]*)$/,' and $1');
function prune(){const out=[];for(const i of[...st.skills]){const by=SK[i][REP].find(x=>st.skills.has(x));if(by!==undefined){st.skills.delete(i);out.push(`${SK[by][0]} replaces ${SK[i][0]}, so that came out.`)}}say=[say,...out].filter(Boolean).join(' ')}
function rules(old){
 st.old=old;say='';
 if(old){st.bard=[...st.skills].filter(i=>SK[i][T]===BARD);st.bard.forEach(i=>st.skills.delete(i));if(st.bard.length)say='Took out '+list(st.bard)+'. The Bard arrived with the November patch.';prune()}
 else{const had=new Set([...st.skills,...st.bard]),o=opts();st.bard.forEach(i=>st.skills.add(i));st.bard=[];const more=new Set();[...st.skills].forEach(i=>need(i,o).forEach(d=>{if(!had.has(d)&&!o.start.includes(d))more.add(d);st.skills.add(d)}));if(more.size)say='Also added '+list([...more])+', which the current rules ask for first.'}
 change()}
function del(k){say='';const i=num(k);if(isF(k))st.forts.delete(i);else{const out=[i];if(!st.old)for(let j=0;j<out.length;j++)kids[out[j]].forEach(c=>{if(st.skills.has(c))out.push(c)});out.forEach(x=>st.skills.delete(x));if(out.length>1)say=`Also removed ${list(out.slice(1))}.`}change()}
const toggle=k=>inBuild(k)?del(k):add(k);

/* palette */
function palette(){
 const box=$('#pgrid');box.textContent='';box.className=st.view;
 if(st.view==='skills'){
  box.append(el('div',{className:'h corner'}),...[1,2,3,4,5].map(t=>el('div',{className:'h'},el('b',{textContent:'Tier '+t}),el('span',{textContent:'from level '+minLevel[t]}))));
  P.trees.forEach((n,t)=>{
   const c=el('input',{type:'checkbox',checked:st.trees[t]});c.addEventListener('change',()=>{const left=opts().trees.filter(Boolean).length;if(!c.checked&&left<=4){c.checked=true;say='The game always keeps at least 4 trees.';return draw()}if(!c.checked&&[...st.skills].some(i=>SK[i][T]===t)){c.checked=true;say=`Your build uses the ${n} tree.`;return draw()}st.trees[t]=c.checked;say='';change()});
   box.append(el('label',{className:'tree'},c,el('span',{textContent:n})));
   for(let k=1;k<6;k++){const d=el('div',{className:'cell'});d.dataset.t='Tier '+k;SK.forEach((s,i)=>{if(s[T]===t&&s[TIER]===k)d.append(btn('s'+i))});box.append(d)}})
 }else P.rarity.forEach((n,r)=>{const f=FO.map((x,i)=>i).filter(i=>FO[i][1]===r);if(f.length)box.append(el('div',{className:'tree'},el('span',{textContent:n})),el('div',{className:'cell'},...f.map(i=>btn('f'+i))))});
 mark()}
const plain=s=>s.toLowerCase().replace(/[’']/g,'');
function mark(){
 const q=plain($('#pq').value.trim()),kind=$('#pkind').value,o=opts();$('#pkind').hidden=st.view!=='skills';
 document.querySelectorAll('#pgrid .sk').forEach(b=>{const k=b.dataset.k,s=(isF(k)?FO:SK)[num(k)];b.setAttribute('aria-pressed',inBuild(k));
  const hit=(!q||plain(s[0]).includes(q)||plain(s[isF(k)?3:DESC]).includes(q))&&(isF(k)||!kind||(kind==='p')===!s[KIND]);b.classList.toggle('dim',!hit||(!isF(k)&&!o.trees[s[T]]));
  const miss=!isF(k)&&!inBuild(k)&&need(num(k),o).filter(d=>!st.skills.has(d)&&!o.start.includes(d));b.classList.toggle('need',!!miss&&miss.length>0);b.setAttribute('aria-label',name(k)+(miss&&miss.length?', needs '+list(miss)+' first':''))});
 document.querySelectorAll('#pgrid .tree input').forEach((c,t)=>{c.checked=o.trees[t];c.disabled=st.old&&t===BARD;c.parentNode.classList.toggle('off',!o.trees[t])});
 $('#pold').checked=st.old;$('#pnew').hidden=st.old;$('#pwas').hidden=!st.old}

/* tooltip */
const tip=$('#ptip');let tipKey=null;
function where(i){return EV.filter(e=>e[8].some(f=>f[0]===i)).map(e=>{const f=e[8].find(f=>f[0]===i),all=e[2]===1023,t=P.terrains.filter((_,j)=>e[2]>>j&1),x=[all?'any area':t.join(', ')];if(e[3])x.push(e[3]===1?'by day':'at night');if(e[4]>1)x.push('from level '+e[4]);if(f[2].length)x.push('needs a d20 roll of '+f[2].map(n=>n+'+').join(', then '));if(f[4])x.push('takes several events');else if(f[3])x.push('after a battle');return[e[0],x.join('; ')]})}
function info(k){
 const i=num(k),f=[el('h3',{textContent:name(k)})];
 if(isF(k)){const s=FO[i];f.push(el('p',{className:'sm',textContent:P.rarity[s[1]]+' Fortune'}),el('p',{textContent:s[3]}));s[4].forEach(n=>f.push(el('p',{className:'note',textContent:n})));
  f.push(el('ul',{},...where(i).map(([a,b])=>el('li',{},el('b',{textContent:a}),': '+b+'.'))))}
 else{const s=SK[i],o=opts();f.push(el('p',{className:'sm',textContent:`${P.trees[s[T]]}, tier ${s[TIER]}. ${['Passive','Action','Free action'][s[KIND]]}${s[CD]>1?', cooldown '+s[CD]+' turns':''}`}),el('p',{textContent:s[DESC]}));
  s[NOTE].forEach(n=>f.push(el('p',{className:'note',textContent:n})));
  const dep=!o.old&&s[DEP]>=0&&!o.start.includes(s[DEP]);if(dep)f.push(el('p',{className:'sm',textContent:'Needs '+SK[s[DEP]][0]+' first.'+(inBuild(k)||st.skills.has(s[DEP])?'':' Adding this adds both.')}));if(o.old&&lower[i].length)f.push(el('p',{className:'sm',textContent:'Once you have it, '+list(lower[i])+' is no longer offered.'}));if(s[DIS].length)f.push(el('p',{className:'sm',textContent:'Rules out '+s[DIS].map(x=>SK[x][0]).join(' and ')+'.'}));
  if(o.trees[s[T]]){const n=poolSize(o);if(dep)n[s[TIER]]++;f.push(el('dl',{},...AREA_LV.map(([a,b],j)=>el('div',{},el('dt',{textContent:'Area '+(j+1)}),el('dd',{textContent:pc(offerChance(i,o,a,b,n))})))),el('p',{className:'sm',textContent:'Chance to be offered in each area'+(dep?', once you have '+SK[s[DEP]][0]:'')+'.'}))}}
 return f}
function showTip(k,at,sheet){
 tipKey=k;tip.textContent='';tip.append(...info(k));tip.classList.toggle('sheet',!!sheet);
 if(sheet)tip.append(el('div',{className:'acts'},el('button',{type:'button',className:'go',textContent:inBuild(k)?'Remove from build':'Add to build',onclick(){toggle(k);hideTip()}}),el('button',{type:'button',textContent:'Close',onclick:hideTip})));
 tip.hidden=false;tip.style.left=tip.style.top='';if(sheet)return;
 const r=at.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;let x=r.right+12;if(x+w>innerWidth-10)x=r.left-w-12;if(x<10)x=Math.max(10,Math.min(innerWidth-w-10,r.left));
 tip.style.left=x+'px';tip.style.top=Math.max(10,Math.min(innerHeight-h-10,r.top-20))+'px'}
function hideTip(){tip.hidden=true;tipKey=null}

/* pointer handling: drag with a mouse or pen, tap for details on touch */
const area=$('#plan'),drop=$('#pbuild');let drag=null,skip=false,touch=false;
area.addEventListener('pointerover',e=>{if(e.pointerType==='touch'||drag)return;const b=e.target.closest('.sk');if(b)showTip(b.dataset.k,b)});
area.addEventListener('pointerout',e=>{if(e.pointerType!=='touch'&&!drag&&e.target.closest('.sk')&&!tip.classList.contains('sheet'))hideTip()});
area.addEventListener('focusin',e=>{const b=e.target.closest('.sk');if(b&&b.matches(':focus-visible'))showTip(b.dataset.k,b)});
area.addEventListener('focusout',()=>{if(!tip.classList.contains('sheet'))hideTip()});
area.addEventListener('pointerdown',e=>{touch=e.pointerType==='touch';const b=e.target.closest('.sk');if(!b||touch||e.button)return;drag={k:b.dataset.k,x:e.clientX,y:e.clientY,from:!!b.closest('#pbuild')};e.preventDefault();b.focus({preventScroll:true})});
addEventListener('pointermove',e=>{if(!drag)return;if(!drag.g){if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<6)return;hideTip();drag.g=el('div',{className:'ghost'},icon(drag.k,52));document.body.append(drag.g);document.body.classList.add('dragging')}
 drag.g.style.transform=`translate(${e.clientX-26}px,${e.clientY-26}px)`;drop.classList.toggle('over',!!document.elementFromPoint(e.clientX,e.clientY)?.closest('#pbuild'))});
function end(e){if(!drag)return;const d=drag;drag=null;if(!d.g)return;d.g.remove();document.body.classList.remove('dragging');drop.classList.remove('over');skip=true;setTimeout(()=>skip=false,0);if(e.type==='pointercancel')return;const inside=!!document.elementFromPoint(e.clientX,e.clientY)?.closest('#pbuild');if(inside&&!d.from)add(d.k);else if(!inside&&d.from)del(d.k)}
addEventListener('pointerup',end);addEventListener('pointercancel',end);
area.addEventListener('click',e=>{const b=e.target.closest('.sk');if(!b||skip)return;if(touch&&e.detail)showTip(b.dataset.k,b,true);else{toggle(b.dataset.k);const n=document.querySelector(`#pgrid [data-k="${b.dataset.k}"]`);if(!document.contains(b)&&n)n.focus({preventScroll:true})}});
addEventListener('keydown',e=>{if(e.key==='Escape')hideTip()});addEventListener('scroll',()=>{if(!tip.hidden&&!tip.classList.contains('sheet'))hideTip()},{passive:true});

/* build window */
let timer=0,job=0;
function change(){save();draw();clearTimeout(timer);const id=++job;$('#pout').classList.add('busy');timer=setTimeout(()=>{if(id===job)odds()},120)}
function draw(){
 const s=[...st.skills].sort((a,b)=>SK[a][TIER]-SK[b][TIER]||a-b),start=opts().start,picks=s.filter(i=>!start.includes(i)).length;
 $('#pcount').textContent=`${picks} of ${MAX-1} level-ups used`;const box=$('#pskills');box.textContent='';s.forEach(i=>box.append(btn('s'+i,44)));
 const f=$('#pforts');f.textContent='';const fs=[...st.forts];P.slots.forEach((l,j)=>f.append(j<fs.length?btn('f'+fs[j],44):el('span',{className:'slot',textContent:'Lv '+l,title:'Opens at level '+l})));
 $('#pempty').hidden=s.length>0;$('#psay').textContent=say;$('#pout').hidden=!s.length&&!fs.length;$('#pclear').hidden=$('#plink').hidden=!s.length&&!fs.length;const m=$('#pmini'),pl=(c,w)=>c+' '+w+(c===1?'':'s');m.hidden=!s.length&&!fs.length||$('#plan').hidden;m.firstChild.textContent=[s.length&&pl(s.length,'skill'),fs.length&&pl(fs.length,'Fortune')].filter(Boolean).join(', ');mark()}
const RUNS=6000;
function odds(){
 const o=opts(),n=st.skills.size+st.forts.size;$('#pout').classList.remove('busy');if(!n)return;
 const a=simSkills(st.skills,o,RUNS),b=simFortunes(st.forts,o,RUNS),e=earliest(st.skills,st.forts,o);
 const own=a.own.map((x,l)=>x+(st.forts.size?b.own[l]:0)),all=a.all.map((x,l)=>x*(st.forts.size?b.all[l]:1)),z=all[MAX];
 $('#pearly').textContent=e.level>MAX?'Not possible':e.level<2?'From the start':`Level ${e.level}, area ${areaOf(e.level)}`;$('#pwhy').textContent=e.why||'Your class starts with it.';
 $('#pmean').textContent=`${own[MAX].toFixed(own[MAX]<9.95?1:0)} of ${n}`;
 $('#pall').textContent=e.level>MAX?'Never':z>=.995?'Nearly always':z>=.1?`${Math.round(z*100)}% of runs`:z>=.0015?`1 in ${Math.round(1/z)} runs`:`Under 1 in 1,000 runs`;
 const top=Math.min(n,Math.max(1,Math.ceil(own[MAX]))),c=$('#pchart');c.textContent='';$('#ptop').textContent=top+' of '+n;for(let l=2;l<=MAX;l++){const d=el('div',{className:'col',tabIndex:-1},el('i'));d.firstChild.style.height=(own[l]/top*100)+'%';d.dataset.l=l;d.title='';if(l===e.level)d.classList.add('first');c.append(d)}
 c.setAttribute('aria-label',`Average share of the build you have by level. Level 5: ${own[5].toFixed(1)}, level 10: ${own[10].toFixed(1)}, level 15: ${own[15].toFixed(1)}, level 20: ${own[20].toFixed(1)}, out of ${n}.`);
 const read=l=>$('#pread').textContent=`Level ${l}: ${own[l].toFixed(1)} of ${n} on average. All of it: ${pc(all[l])}.`;read(MAX);c.onpointerover=x=>{const d=x.target.closest('.col');if(d)read(+d.dataset.l)};c.onpointerleave=()=>read(MAX);
 const tb=$('#podds');tb.textContent='';const size=poolSize(o);
 const row=(k,cells,run)=>tb.append(el('tr',{},el('th',{scope:'row'},btn(k,30),el('span',{textContent:name(k)})),...cells.map(x=>el('td',{textContent:x})),el('td',{className:'run',textContent:run})));
 a.ids.map((i,j)=>[i,j]).sort((x,y)=>SK[x[0]][TIER]-SK[y[0]][TIER]||x[0]-y[0]).forEach(([i,j])=>{if(o.start.includes(i))return row('s'+i,['','','',''],'Start');const s=a.seen[j];row('s'+i,AREA_LV.map(([f,t])=>pc(s[t]-s[f-1])),pc(s[MAX]))});
 b.ids.forEach((i,j)=>row('f'+i,b.area[j].map(pc),pc(b.run[j])))}

/* save, share, controls */
function code(){return[[...st.skills].map(i=>i.toString(36)).join('.'),[...st.forts].map(i=>i.toString(36)).join('.'),st.trees.map(t=>+t).join(''),st.options,st.cls,st.terrain.join('.'),...(st.old?[1]:[])].join('~')}
function load(c){try{const[s,f,t,o,k,r,w]=c.split('~');st.old=w==='1';const ids=(x,n)=>x?x.split('.').map(v=>parseInt(v,36)).filter(v=>v>=0&&v<n):[];st.skills=new Set(ids(s,N).filter(i=>!st.old||SK[i][T]!==BARD));[...st.skills].forEach(i=>need(i,st).forEach(d=>st.skills.add(d)));st.forts=new Set(ids(f,FO.length).slice(0,4));if(/^[01]{12}$/.test(t))st.trees=[...t].map(v=>v==='1');st.options=Math.min(6,Math.max(4,+o||4));st.cls=P.classes[+k]?+k:0;const q=(r||'').split('.').map(Number);if(q.length===4)st.terrain=q.map((v,a)=>P.areas[a].includes(v)?v:-1);return true}catch{return false}}
const save=()=>{try{localStorage.setItem('sr-build',code())}catch{}};
function controls(){
 const c=$('#pclass');P.classes.forEach((x,i)=>c.append(el('option',{value:i,textContent:x[0]})));c.value=st.cls;c.onchange=()=>{st.cls=+c.value;change()};
 const o=$('#popts');o.value=st.options;o.onchange=()=>{st.options=+o.value;change()};
 const t=$('#pterr');P.areas.forEach((a,i)=>{const s=el('select',{'aria-label':'Area '+(i+1)},el('option',{value:-1,textContent:'Any'}),...a.map(x=>el('option',{value:x,textContent:P.terrains[x]})));s.value=st.terrain[i];s.onchange=()=>{st.terrain[i]=+s.value;change()};t.append(el('label',{},'Area '+(i+1),s))});
 document.querySelectorAll('#pview button').forEach(b=>b.onclick=()=>{st.view=b.value;document.querySelectorAll('#pview button').forEach(x=>x.setAttribute('aria-pressed',x===b));palette()});
 $('#pold').onchange=e=>rules(e.target.checked);
 $('#pq').oninput=mark;$('#pkind').onchange=mark;$('#pclear').onclick=()=>{st.skills.clear();st.forts.clear();say='';change()};
 $('#plink').onclick=async()=>{const u=location.href.split('#')[0]+'#build='+code();history.replaceState(null,'',u);try{await navigator.clipboard.writeText(u);say='Link copied.'}catch{say='The link is in the address bar.'}draw()}}
const h=location.hash.match(/^#build=(.+)/);let kept=null;try{kept=localStorage.getItem('sr-build')}catch{}if(!(h&&load(decodeURIComponent(h[1])))&&kept)load(kept);
$('#pmini').onclick=()=>drop.scrollIntoView();addEventListener('hashchange',draw);$('#tabP').addEventListener('click',()=>setTimeout(draw));
controls();palette();change();
})(typeof window!=='undefined'?window:globalThis);
