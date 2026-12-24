(() => {
  const root = document.documentElement;
  function themeLabel() {
    document.querySelectorAll('[data-theme-toggle]').forEach(b => {
      const light = root.dataset.theme === 'light';
      b.textContent = light ? '☾' : '☀';
      b.setAttribute('aria-label', light ? 'Switch to dark theme' : 'Switch to light theme');
    });
  }
  themeLabel();
  document.querySelectorAll('[data-theme-toggle]').forEach(b => b.addEventListener('click', () => {
    const value = root.dataset.theme === 'light' ? 'dark' : 'light';
    root.dataset.theme = value;
    try { localStorage.setItem('stackpulse-theme', value); } catch (_) {}
    themeLabel();
    window.dispatchEvent(new Event('stackpulse-theme'));
  }));
  const sidebar = document.getElementById('sidebar'), overlay = document.getElementById('mobile-overlay'), menu = document.getElementById('menu-toggle');
  function toggleMenu(open) {
    if (!sidebar || !menu || !overlay) return;
    sidebar.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    overlay.hidden = !open;
  }
  menu?.addEventListener('click', () => toggleMenu(!sidebar.classList.contains('open')));
  overlay?.addEventListener('click', () => toggleMenu(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && sidebar?.classList.contains('open')) {toggleMenu(false); menu?.focus();} });
  document.querySelectorAll('form[data-confirm]').forEach(f => f.addEventListener('submit', e => {
    if (!window.confirm(f.dataset.confirm)) e.preventDefault();
  }));
  const live = document.querySelector('#dashboard-live');
  if (live) {
    const query = () => live.querySelector('#monitor-search');
    const status = () => live.querySelector('#status-filter');
    function filter() {
      const term = query().value.toLowerCase().trim(), filterStatus = status().value;
      const rows = [...live.querySelectorAll('tr[data-status]')];
      rows.forEach(row => {row.hidden = !row.textContent.toLowerCase().includes(term) || (filterStatus && row.dataset.status !== filterStatus);});
      live.querySelector('#filter-empty').hidden = !rows.length || rows.some(r => !r.hidden);
    }
    live.addEventListener('input', e => { if(e.target.id === 'monitor-search') filter(); });
    live.addEventListener('change', e => { if(e.target.id === 'status-filter') filter(); });
    const refreshButton = document.querySelector('#refresh-dashboard'), refreshStatus = document.querySelector('#refresh-status');
    let busy = false;
    async function refresh() {
      if (busy) return;
      busy = true;
      refreshButton.disabled = true;
      refreshStatus.textContent = 'Refreshing…';
      try {
        const response = await fetch(location.pathname, {cache:'no-store', credentials:'same-origin'});
        if (!response.ok) throw Error('Failed to refresh');
        const fresh = new DOMParser().parseFromString(await response.text(), 'text/html');
        const next = fresh.querySelector('#dashboard-live');
        if (!next) throw Error('Session expired');
        const term = query().value, selected = status().value;
        const active = document.activeElement, editing = active === query() || active === status();
        const activeId = editing ? active.id : null;
        const selection = active === query() ? [active.selectionStart, active.selectionEnd] : null;
        const table = live.querySelector('.scroll'), offset = table.scrollLeft;
        live.replaceChildren(...next.childNodes);
        query().value = term; status().value = selected; filter();
        live.querySelector('.scroll').scrollLeft = offset;
        if(activeId) {
          const control = document.getElementById(activeId); control.focus();
          if(selection) control.setSelectionRange?.(...selection);
        }
        const count = fresh.querySelector('[data-alert-count]')?.textContent;
        if(count !== undefined) document.querySelectorAll('[data-alert-count]').forEach(el => el.textContent = count);
        refreshStatus.textContent = 'Updated ' + new Date().toLocaleTimeString();
      } catch (_) { refreshStatus.textContent = 'Refresh failed. Showing saved results; reload if needed.'; }
      finally { busy = false; refreshButton.disabled = false; }
    }
    refreshButton.addEventListener('click', refresh);
    setInterval(() => { if(!document.hidden) refresh(); }, 30000);
  }

  const canvas = document.getElementById('latency');
  if (!canvas) return;
  const caption = document.getElementById('chart-caption'), chart = JSON.parse(document.getElementById('chart-data').textContent);
  const ctx = canvas.getContext('2d');
  let selected = null, geometry = null;
  function draw() {
    const style = getComputedStyle(root), color = name => style.getPropertyValue(name).trim();
    const bounds = canvas.getBoundingClientRect(), w = Math.max(bounds.width, 1), h = Math.max(bounds.height,1), dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr); ctx.setTransform(dpr,0,0,dpr,0,0);
    const l=55,r=18,t=17,b=34,plotW=Math.max(w-l-r,1),plotH=Math.max(h-t-b,1);
    const valid = chart.filter(d => d.ms !== null && Number.isFinite(d.ms));
    if(!valid.length) {
      ctx.fillStyle=color('--muted'); ctx.textAlign='center'; ctx.font='14px system-ui';ctx.fillText('No successful response data yet.',w/2,h/2);
      caption.textContent='Successful response times will appear after a successful check.'; return;
    }
    const max=Math.max(100,Math.ceil(Math.max(...valid.map(d => d.ms))/100)*100);
    const x=i=>l+(chart.length===1?plotW/2:i*plotW/(chart.length-1)), y=ms=>t+plotH*(1-ms/max);
    geometry={l,plotW,x};
    ctx.font='11px system-ui';ctx.textAlign='right';ctx.fillStyle=color('--muted');ctx.strokeStyle=color('--line');ctx.lineWidth=1;
    for(let i=0;i<=4;i++){const yy=t+i*plotH/4;ctx.beginPath();ctx.moveTo(l,yy);ctx.lineTo(w-r,yy);ctx.stroke();ctx.fillText(Math.round(max*(1-i/4))+' ms',l-7,yy+4);}
    ctx.textAlign='left';const format=d=>new Date(d.time).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
    ctx.fillText(format(chart[0]),l,h-12);ctx.textAlign='right';ctx.fillText(format(chart[chart.length-1]),w-r,h-12);
    ctx.strokeStyle=color('--accent');ctx.lineWidth=2.4;ctx.lineJoin='round';ctx.beginPath();let pen=false;
    chart.forEach((d,i)=>{if(d.ms===null){pen=false;return;}if(pen)ctx.lineTo(x(i),y(d.ms));else ctx.moveTo(x(i),y(d.ms));pen=true;});ctx.stroke();
    ctx.fillStyle=color('--accent');chart.forEach((d,i)=>{if(d.ms!==null){ctx.beginPath();ctx.arc(x(i),y(d.ms),chart.length>50?1.8:3,0,Math.PI*2);ctx.fill();}});
    if(selected!==null&&chart[selected]) {
      const d=chart[selected];ctx.strokeStyle=color('--muted');ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(x(selected),t);ctx.lineTo(x(selected),t+plotH);ctx.stroke();ctx.setLineDash([]);
      if(d.ms!==null){ctx.fillStyle=color('--accent');ctx.beginPath();ctx.arc(x(selected),y(d.ms),5,0,Math.PI*2);ctx.fill();}
      caption.textContent=new Date(d.time).toLocaleString()+' · '+(d.ms===null?'Failed check (no plotted latency)':d.ms.toFixed(1)+' ms');
    }
  }
  canvas.addEventListener('pointermove',e=>{if(!geometry||chart.length===0)return;const pos=e.clientX-canvas.getBoundingClientRect().left;selected=Math.max(0,Math.min(chart.length-1,Math.round((pos-geometry.l)/geometry.plotW*(chart.length-1))));draw();});
  canvas.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key)||!chart.length)return;e.preventDefault();selected=Math.max(0,Math.min(chart.length-1,(selected??0)+(e.key==='ArrowRight'?1:-1)));draw();});
  if('ResizeObserver'in window)new ResizeObserver(draw).observe(canvas);else window.addEventListener('resize',draw);
  window.addEventListener('stackpulse-theme',draw);draw();
})();
