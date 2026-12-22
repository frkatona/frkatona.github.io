const $ = s => document.querySelector(s)
const paths = {
  heart:'M12 21 3.3 12.3C-2 6.3 6 0 12 6c6-6 14 .3 8.7 6.3Z',
  search:'M17 17l5 5M19 11a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
  Music:'M9 18V5l12-3v13M9 18a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M21 15a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0',
  Home:'M2 11 12 2l10 9M5 9v12h5v-7h4v7h5V9',
  Electronics:'M2 4h20v13H2zM12 17v4m-5 0h10',
  'Outdoors & Fitness':'M12 2 5 11h3l-5 7h18l-5-7h3ZM12 18v4',
  sort:'M7 3v18m-4-4 4 4 4-4M17 21V3m-4 4 4-4 4 4',
  down:'m6 9 6 6 6-6',prev:'m15 6-6 6 6 6',next:'m9 6 6 6-6 6',
  close:'M6 6l12 12M6 18 18 6',
  info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 16v-5m0-4v.3',
  photo:'M6 3h16v15H6zM2 7v15h16M6 15l5-5 4 4 3-3 4 4M17 7h.1'
}
function icon(key,size=18){
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[key]}"/></svg>`
}
const grid=$('#grid'), query=$('#query'), saved=$('#saved'), sort=$('select'), tip=$('#tip'), dialog=$('dialog')
let category='All items', onlySaved=false, favorites=new Set()
try { favorites=new Set(JSON.parse(localStorage.getItem('moving-sale-v1'))) } catch {}
$('.search').insertAdjacentHTML('afterbegin',icon('search',19))
$('.sort').insertAdjacentHTML('afterbegin',icon('sort'))
$('.sort').insertAdjacentHTML('beforeend',icon('down',16))
$('.close').innerHTML=icon('close',21)
const categories=['All items','Music','Home','Electronics','Outdoors & Fitness']
const categorySlug = name => name.toLowerCase().replaceAll(' & ','-').replaceAll(' ','-')
function categoryFromUrl(){
  const requested=(new URL(window.location.href).searchParams.get('category') || '').trim().toLowerCase()
  return categories.find(name=>categorySlug(name)===requested || name.toLowerCase()===requested) || categories[0]
}
category=categoryFromUrl()
$('nav').innerHTML=categories.map((c,i)=>`<button>${i?icon(c,17):''}${c}${i?'':' <small>'+items.length+'</small>'}</button>`).join('')
const tabs=[...document.querySelectorAll('nav button')]
tabs.forEach((tab,index)=>tab.onclick=()=>{
  category=categories[index]
  const url=new URL(window.location.href)
  if(index===0) url.searchParams.delete('category')
  else url.searchParams.set('category',categorySlug(category))
  if(url.href!==window.location.href) window.history.pushState(null,'',url)
  render()
})
window.addEventListener('popstate',()=>{
  category=categoryFromUrl()
  render()
})
favorites=new Set(items.map(item=>item[1]).filter(name=>favorites.has(name)))
const photoUrl = photo => 'images/'+(typeof photo==='object' ? photo.file : photo+'.webp')
const price = item => item[2] == null ? 'Ask' : '$'+item[2]+(item[6]?' <small>'+item[6]+'</small>':'')
function savedLabel(){
  saved.innerHTML=icon('heart')+' Saved'+(favorites.size?' ('+favorites.size+')':'')
  saved.setAttribute('aria-pressed',onlySaved)
}
function render(){
  tip.hidden=true
  savedLabel()
  tabs.forEach((t,i)=>t.setAttribute('aria-pressed',category===categories[i]))
  const list=items.filter(item=>(!onlySaved||favorites.has(item[1])) &&
    (category===categories[0]||item[0]===category) &&
    query.value.trim().toLowerCase().split(/\s+/).every(word=>item.slice(0,5).join(' ').toLowerCase().includes(word)))
  if(sort.value==='az') list.sort((a,b)=>a[1].localeCompare(b[1]))
  else if(+sort.value) list.sort((a,b)=>(a[2]==null)-(b[2]==null)||sort.value*(a[2]-b[2]))
  $('[role=status]').textContent=list.length+' results'
  grid.innerHTML=list.map(item=>{
    const [,title,,note,details,pics,,warn]=item
    return `<article>
      <div class="media">${pics.length?`<img class="cover" loading="lazy" src="images/${pics[0]}s.webp" alt="">`:'<div class="empty">'+icon('photo',32)+'No photo</div>'}
      ${referencePhotos[pics[0]]?'<span class="count">Reference photo</span>':pics.length>1?'<span class="count">'+icon('photo',14)+pics.length+'</span>':pics[0]===26?'<span class="count">Battery shown</span>':''}</div>
      <section>
        <div class="line"><h2><button>${title}</button></h2><strong>${price(item)}</strong></div>
        <div class="sub"><span class="${warn?'warn':''}">${note}</span><button class="info" aria-label="Details for ${title}" aria-description="${details}">${icon('info',17)}</button></div>
      </section>
      <button class="circle" aria-label="Save ${title}" aria-pressed="${favorites.has(title)}">${icon('heart',19)}</button>
    </article>`
  }).join('')
  if(!list.length){
    grid.innerHTML='<div style="grid-column:1/-1"><p>'+(onlySaved&&!favorites.size?'No saved items yet. Tap a heart to save an item.':'No matching items.')+'</p><button><u>Show all items</u></button></div>'
    grid.querySelector('button').onclick=()=>{onlySaved=false;query.value='';tabs[0].onclick()}
  }
  grid.querySelectorAll('article').forEach((card,i)=>{
    const item=list[i], name=item[1], heart=card.querySelector('.circle'), info=card.querySelector('.info')
    heart.onclick=()=>{
      if(favorites.has(name)) favorites.delete(name)
      else favorites.add(name)
      try {localStorage.setItem('moving-sale-v1',JSON.stringify([...favorites]))}catch{}
      heart.setAttribute('aria-pressed',favorites.has(name))
      if(onlySaved) render()
      else savedLabel()
    }
    card.querySelector('h2 button').onclick=()=>openItem(item)
    info.onfocus=info.onmouseenter=()=>{
      const r=info.getBoundingClientRect()
      tip.textContent=item[4]
      tip.hidden=false
      tip.style.left=Math.max(5,Math.min(innerWidth-tip.offsetWidth-10,r.right-tip.offsetWidth))+'px'
      tip.style.top=(r.top>tip.offsetHeight+8?r.top-tip.offsetHeight-6:r.bottom+6)+'px'
    }
    info.onblur=info.onmouseleave=()=>tip.hidden=true
    info.onclick=()=>openItem(item)
  })
}
saved.onclick=()=>{onlySaved=!onlySaved;render()}
sort.onchange=query.oninput=render
window.onscroll=window.onresize=()=>tip.hidden=true
const gallery=$('#gallery')
function openItem(item){
  tip.hidden=true
  $('#name').textContent=item[1]
  $('dialog strong').innerHTML=price(item)
  $('dialog b').textContent=item[3]
  $('dialog p').textContent=item[4]
  $('#photo-caption').replaceChildren()
  $('#photo-caption').hidden=true
  const retail=retailReferences[item[1]]
  const pics=retail ? [...item[5],retail] : item[5]
  let index=0
  function show(delta){
    index=(index+delta+pics.length)%pics.length
    const image=gallery.querySelector('img')
    const current=pics[index]
    const reference=typeof current==='object' ? current : referencePhotos[current]
    image.src=photoUrl(current)
    image.alt=reference ? reference.label : (current===26?'Battery and charger':item[1])+', photo '+(index+1)
    const caption=$('#photo-caption')
    caption.replaceChildren()
    caption.hidden=!reference
    if(reference){
      caption.append(reference.label+(reference.date?' · Captured '+reference.date: '')+' ')
      const source=document.createElement('a')
      source.href=reference.url
      source.target='_blank'
      source.rel='noopener noreferrer'
      source.textContent='Source'
      caption.append(source)
    }
    gallery.querySelector('span').textContent=(index+1)+' / '+pics.length
  }
  gallery.innerHTML=pics.length?'<img><span class="count" aria-live="polite"></span>':''
  if(pics.length>1){
    for(const [key,step,label] of [['prev',-1,'Previous'],['next',1,'Next']]){
      const btn=document.createElement('button')
      btn.className='circle '+key
      btn.setAttribute('aria-label',label+' photo')
      btn.innerHTML=icon(key)
      btn.onclick=()=>show(step)
      gallery.append(btn)
    }
  }
  if(pics.length) show(0)
  dialog.onkeydown=e=>{
    if(pics.length && ['ArrowLeft','ArrowRight'].includes(e.key))show(e.key==='ArrowLeft'?-1:1)
  }
  dialog.showModal()
  dialog.scrollTop=0
}
$('.close').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
dialog.onclose=()=>tip.hidden=true
document.onkeydown=e=>{if(e.key==='Escape')tip.hidden=true}
render()
