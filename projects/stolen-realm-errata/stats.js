/* Interactive charts for the Stats tab. Formulas and constants are the game's own (build 27153428). */
(()=>{
const curve=(n,x)=>{for(let i=1;i<n.length;i++)if(x<=n[i][0]){const[a,p]=n[i-1],[b,q]=n[i];return p+(q-p)*(x-a)/(b-a)}return n.at(-1)[1]};
/* halves round to the even number, as in Unity */
const even=v=>{const f=Math.floor(v),d=v-f;return Math.abs(d-.5)<1e-6?f+f%2:Math.round(v)};
const CRIT=[[0,0],[1,4],[50,30],[300,100],[900,300]],DODGE=[[0,0],[1,4],[100,60],[300,92]],
 ENEMY=[[1,.5],[3,1],[6,2],[9,4.2],[12,7.2],[15,9.36],[18,13.2],[21,16.8]],PARTY={1:.7,2:.9,3:1.2,4:1.5};
const F={
 crit:d=>Math.min(100,2+curve(CRIT,d-8)),dodge:r=>Math.min(75,curve(DODGE,r-8)),counter:r=>Math.min(100,r-8),
 critDamage:d=>50+1.5*(d-8),perPoint:v=>v-8,
 pool:(v,l)=>Math.ceil((100+15*(l-1)+5*(v-8))*(100+v-8)/100-1e-9),
 counters:r=>1+Math.min(5,Math.floor(r/25)),steps:v=>Math.min(3,Math.floor(v/25)),
 blocked:(a,h)=>Math.min(90,10*a/h),plate:l=>2*Math.ceil(12*(1+(l-1)*.23)-1e-9),
 hit:(l,p)=>even(7.2*curve(ENEMY,l)*PARTY[p]*1.25)};
globalThis.STATS=F;
if(typeof document==='undefined')return;

const pct=v=>+v.toFixed(1)+'%',num=v=>v.toLocaleString('en-US'),plus=v=>'+'+v;
const X={min:8,max:130,ticks:[8,25,50,75,100,125]};
const C={
 chance:{x:X,head:v=>'Attribute at '+v,y:[0,100,20],yf:v=>v+'%',f:pct,at:50,s:[
  ['Counter','Counterattack after a dodge (Reflex)','c3',F.counter],['Dodge','Dodge (Reflex)','c2',F.dodge],['Crit','Crit (Dexterity)','c1',F.crit]]},
 bonus:{x:X,head:v=>'Attribute at '+v,y:[0,250,50],yf:v=>v+'%',f:v=>plus(pct(v)),at:50,s:[
  ['Dexterity','Crit damage (Dexterity)','c1',F.critDamage],['Might','Damage, healing, armor (Might)','c4',F.perPoint]]},
 pools:{x:X,head:v=>'Vitality or Intelligence at '+v,y:[0,2250,750],yf:num,f:num,at:50,s:[20,15,10,5].map((l,i)=>['Level '+l,'Level '+l,'o'+(4-i),v=>F.pool(v,l)])},
 steps:{x:X,step:true,head:v=>'Attribute at '+v,y:[0,6,1],yf:num,f:num,at:50,s:[
  ['Counters','Counterattacks a turn (Reflex)','c2',F.counters],['Hexes','Extra movement (Dexterity) or range (Intelligence)','c1',F.steps]]},
 hit:{x:{min:0,max:400,ticks:[0,100,200,300,400]},head:v=>v+' armor blocks',y:[0,100,20],yf:v=>v+'%',at:130,
  f:(v,x,i)=>pct(v)+' ('+ +(v*[25,50,100,200][i]/100).toFixed(1)+')',s:[25,50,100,200].map((h,i)=>[h+' hit',h+'-damage hit','o'+(i+1),a=>F.blocked(a,h)])},
 level:{x:{min:1,max:20,ticks:[1,5,10,15,20]},legend:true,dots:true,head:v=>'Level '+v+': '+F.plate(v)+' armor',y:[0,100,20],yf:v=>v+'%',at:10,
  f:(v,x,i)=>pct(v)+' of a '+F.hit(x,i+1)+' hit',s:[1,2,3,4].map((p,i)=>[''+p,p+(p>1?' characters':' character'),'o'+(i+1),l=>F.blocked(F.plate(l),F.hit(l,p))])}
};
const NS='http://www.w3.org/2000/svg';
const sv=(p,t,a,txt)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(txt!=null)e.textContent=txt;p.append(e);return e};
const ht=(p,t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;p.append(e);return e};

function chart(box){
 const c=C[box.dataset.chart],{min,max}=c.x,T=12,B=30;let H=270,W=0,cur=c.at,L,R,sx,sy,cross,dots,on=false;
 box.tabIndex=0;box.setAttribute('role','slider');box.setAttribute('aria-valuemin',min);box.setAttribute('aria-valuemax',max);
 if(c.legend){const l=ht(box,'div','lg');for(const s of c.s){const k=ht(l,'span');ht(k,'i',s[2]);k.append(s[1])}}
 const svg=sv(box,'svg',{'aria-hidden':'true'}),tip=ht(box,'div','tip');tip.hidden=true;
 const head=ht(tip,'b','',''),rows=c.s.map(s=>{const r=ht(tip,'div');ht(r,'i',s[2]);const v=ht(r,'strong');ht(r,'span','',s[1]);return v});
 const say=()=>box.setAttribute('aria-valuetext',c.head(cur)+'. '+c.s.map((s,i)=>s[1]+' '+c.f(s[3](cur),cur,i)).join(', '));
 function draw(){
  W=svg.clientWidth;if(!W)return;H=W>560?360:270;svg.style.height=H+'px';svg.textContent='';svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
  L=box.dataset.chart==='pools'?48:46;R=c.legend?14:72;const[y0,y1,dy]=c.y;
  sx=v=>L+(v-min)/(max-min)*(W-L-R);sy=v=>H-B-(v-y0)/(y1-y0)*(H-B-T);
  for(let y=y0;y<=y1;y+=dy){sv(svg,'line',{x1:L,x2:W-R,y1:sy(y),y2:sy(y),class:y===y0?'base':'grid'});sv(svg,'text',{x:L-8,y:sy(y)+4.5,'text-anchor':'end'},c.yf(y))}
  for(const x of c.x.ticks)sv(svg,'text',{x:sx(x),y:H-8,'text-anchor':'middle'},x);
  cross=sv(svg,'line',{y1:T,y2:H-B,class:'cross'});
  for(const[short,,k,f]of c.s){let d='';
   for(let x=min;x<=max;x++){const X=sx(x).toFixed(1),Y=sy(f(x)).toFixed(1);d+=x===min?`M${X} ${Y}`:c.step?`H${X}V${Y}`:`L${X} ${Y}`}
   sv(svg,'path',{d,class:'ln '+k});if(!c.legend)sv(svg,'text',{x:W-R+7,y:sy(f(max))+4.5,class:'end'},short);
   if(c.dots)for(let x=min;x<=max;x++)sv(svg,'circle',{cx:sx(x),cy:sy(f(x)),r:2.6,class:'pt '+k})}
  dots=c.s.map(s=>sv(svg,'circle',{r:5,class:'dot '+s[2]}));show(on)}
 function show(v){on=v;box.classList.toggle('on',v);tip.hidden=!v;box.setAttribute('aria-valuenow',cur);say();if(!v||!W)return;
  cross.setAttribute('x1',sx(cur));cross.setAttribute('x2',sx(cur));head.textContent=c.head(cur);
  c.s.forEach((s,i)=>{const y=s[3](cur);dots[i].setAttribute('cx',sx(cur));dots[i].setAttribute('cy',sy(y));rows[i].textContent=c.f(y,cur,i)});
  const t=tip.offsetWidth,x=sx(cur),l=Math.max(0,Math.min(box.clientWidth-t,x-t/2));/* sits under the chart, so it never hides a curve */
  tip.style.left=l+'px'}
 const move=e=>{const r=svg.getBoundingClientRect(),x=e.clientX-r.left;cur=Math.max(min,Math.min(max,Math.round(min+(x-L)/(W-L-R)*(max-min))));show(true)};
 svg.addEventListener('pointermove',move);svg.addEventListener('pointerdown',move);
 svg.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse')show(box.matches(':focus-visible'))});
 document.addEventListener('pointerdown',e=>{if(on&&!box.contains(e.target))show(false)});
 box.addEventListener('focus',()=>{if(box.matches(':focus-visible'))show(true)});box.addEventListener('blur',()=>show(false));
 box.addEventListener('keydown',e=>{const big=(max-min)>50?10:5,k={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1,PageUp:big,PageDown:-big}[e.key];
  if(e.key==='Escape')return show(false);if(k)cur=Math.max(min,Math.min(max,cur+k));else if(e.key==='Home')cur=min;else if(e.key==='End')cur=max;else return;e.preventDefault();show(true)});
 new ResizeObserver(()=>{if(svg.clientWidth!==W)draw()}).observe(box);draw()}
document.querySelectorAll('[data-chart]').forEach(chart);
})();
