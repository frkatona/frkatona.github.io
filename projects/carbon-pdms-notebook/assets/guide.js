(() => {
  document.documentElement.classList.add('js');
  // Light/dark toggle. The head script already applied a saved or system choice before first paint.
  const root = document.documentElement;
  const toggle = document.querySelector('.themetoggle');
  const media = window.matchMedia ? matchMedia('(prefers-color-scheme: dark)') : null;
  function setTheme(dark, save) {
    root.dataset.theme = dark ? 'dark' : 'light';
    if (toggle) toggle.setAttribute('aria-pressed', String(dark));
    if (save) { try { localStorage.setItem('cp-theme', dark ? 'dark' : 'light'); } catch (e) {} }
  }
  setTheme(root.dataset.theme === 'dark', false);
  if (toggle) toggle.addEventListener('click', () => setTheme(root.dataset.theme !== 'dark', true));
  if (media && media.addEventListener) media.addEventListener('change', e => {
    let saved = null;
    try { saved = localStorage.getItem('cp-theme'); } catch (err) {}
    if (!saved) setTheme(e.matches, false);
  });
  const portable = document.body.dataset.mode === 'portable';
  const panes = Array.from(document.querySelectorAll('main .panel'));
  const controls = document.querySelector('.pulse-controls');
  if (controls) {
    const sweep = JSON.parse(controls.dataset.sweep);
    const field = name => controls.querySelector('[name="' + name + '"]').value;
    function showPeaks() {
      const row = sweep.find(r => r.radius_nm === field('radius') && r.G_MW_m2K === field('conductance'));
      const rise = Number(field('rise'));
      const carbon = (rise * row.carbon_peak_fraction).toFixed(1);
      const matrix = (rise * row.PDMS_surface_peak_fraction).toFixed(1);
      controls.querySelector('output').textContent =
        `For a ${rise} K adiabatic rise, carbon warms by ${carbon} K and the PDMS surface warms by ${matrix} K.`;
    }
    controls.addEventListener('input', showPeaks);
    showPeaks();
    controls.hidden = false;
  }
  const film = document.querySelector('.filmcalc');
  if (film) {
    const peaks = JSON.parse(film.dataset.values);
    const parameter = key => film.querySelector('[name="'+key+'"]').value;
    function updateFilm() {
      const pct = Number(parameter('absorbed'));
      const [top,base,rear] = peaks[parameter('path')+parameter('loss')].map(v => (25+(v-25)*pct/35).toFixed(1));
      const caution = Number(top) > 130 ? ' Outside the cure calculation range.' : '';
      film.querySelector('output').textContent = pct+'% absorbed · surface '+top+' °C · film base '+base+' °C · silica back '+rear+' °C.'+caution;
    }
    film.addEventListener('input',updateFilm);
    film.addEventListener('change',updateFilm);
    updateFilm();
    film.hidden = false;
  }
  const float = document.getElementById('tipfloat');
  let activeTerm = null;
  let pinned = false;
  function hideTip() {
    if (activeTerm) activeTerm.setAttribute('aria-expanded', 'false');
    activeTerm = null;
    pinned = false;
    float.hidden = true;
  }
  function showTip(button) {
    if (activeTerm && activeTerm !== button) hideTip();
    activeTerm = button;
    const source = document.getElementById(button.getAttribute('aria-describedby'));
    float.replaceChildren(...Array.from(source.childNodes, node => node.cloneNode(true)));
    float.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    const box = button.getBoundingClientRect();
    const tip = float.getBoundingClientRect();
    const left = Math.max(8, Math.min(box.left, window.innerWidth - tip.width - 8));
    const above = box.top - tip.height - 7;
    const top = above >= 8 ? above : Math.min(box.bottom + 7, window.innerHeight - tip.height - 8);
    float.style.left = left + 'px';
    float.style.top = Math.max(8, top) + 'px';
  }
  const closestTerm = node => node instanceof Element ? node.closest('.term') : null;
  document.addEventListener('pointerover', e => {
    const term = closestTerm(e.target);
    if (term && e.pointerType !== 'touch' && !pinned) showTip(term);
  });
  document.addEventListener('pointerout', e => {
    const term = closestTerm(e.target);
    if (term && !term.contains(e.relatedTarget) && !pinned && document.activeElement !== term) hideTip();
  });
  document.addEventListener('focusin', e => {
    const term = closestTerm(e.target);
    if (term) showTip(term);
    else hideTip();
  });
  document.addEventListener('focusout', e => {
    if (closestTerm(e.target) && !pinned) hideTip();
  });
  document.addEventListener('click', e => {
    const term = closestTerm(e.target);
    if (term) {
      if (activeTerm === term && pinned) hideTip();
      else { showTip(term); pinned = true; }
    } else {
      hideTip();
      if (e.target.closest('a')) {
        const nav = document.querySelector('details.mobile-nav');
        if (nav) nav.open = false;
      }
    }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') hideTip(); });
  window.addEventListener('resize', hideTip);
  window.addEventListener('scroll', hideTip, {passive:true});

  function route(onLoad) {
    if (!portable) return;
    hideTip();
    const fragment = location.hash.slice(1);
    if (fragment === 'main') {
      document.getElementById('main').focus();
      return;
    }
    const target = document.getElementById(fragment);
    const pane = target?.closest('.panel') || panes[0];
    for (const p of panes) p.hidden = p !== pane;
    for (const link of document.querySelectorAll('[data-nav]')) {
      if (link.dataset.nav === pane.id) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    document.title = pane.dataset.title + ' · Carbon / PDMS';
    if (target && target !== pane) requestAnimationFrame(() => target.scrollIntoView({block:'start'}));
    else if (!onLoad || fragment) {
      pane.focus({preventScroll:true});
      window.scrollTo({top:0,behavior:'instant'});
    }
  }
  window.addEventListener('hashchange', () => route(false));
  route(true);
})();
