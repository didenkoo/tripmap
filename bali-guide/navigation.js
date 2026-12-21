(()=>{
const nav=document.getElementById('guide-nav');if(!nav)return;
const css=document.createElement('link');css.rel='stylesheet';css.href='navigation.css';css.id='guide-theme';if(!document.getElementById(css.id))document.head.append(css);
const active=location.pathname.split('/').pop()||'index.html';nav.setAttribute('aria-label','Разделы гида');nav.replaceChildren();
for(const [page,label,d] of [['index','Карта','M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16'],['review','Разбор','M3 4h18v16H3z M10 8l6 4-6 4z'],['planner','Мой план','M4 5h16v16H4z M8 3v4 M16 3v4 M4 10h16 M9 15l2 2 4-4'],['export','Экспорт','M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5']]){
const a=document.createElement('a');a.href=page+'.html';if(active===page+'.html')a.setAttribute('aria-current','page');a.innerHTML=`<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="${d}"/></svg>`;a.append(label);nav.append(a)}
const mobile=matchMedia('(max-width: 760px)'),anchor=document.createComment('guide-nav');nav.before(anchor);function layout(){if(mobile.matches)document.body.append(nav);else anchor.after(nav);document.body.classList.toggle('guide-docked',mobile.matches)}layout();mobile.addEventListener('change',layout);
if(!document.getElementById('map'))return;
document.addEventListener('DOMContentLoaded',()=>{import('./map-search.js');import('./place-sheet.js')});
const g=window.BALI_GUIDE;if(!g?.places.every(p=>Array.isArray(p.episodes)))return;
const $=s=>document.querySelector(s),url=new URL(location.href),n=Number(url.searchParams.get('episode')),part=[1,2].includes(n)?n:0;
const colors=['#78399a','#246eab','#c7540a'],names=['Оба выпуска','Север','Восток'];
const select=document.createElement('select');select.setAttribute('aria-label','Выпуск');select.style.cssText='width:100%;min-height:44px;font:inherit;border-radius:12px;margin-bottom:8px';
names.forEach((name,i)=>select.add(new Option(`${name} · ${g.places.filter(p=>!i||p.episodes.includes(i)).length}`,i)));select.value=part;select.onchange=()=>{url.hash='';url.searchParams.set('episode',select.value);location.assign(url)};$('.controls').prepend(select);
g.places=g.places.filter(p=>!part||p.episodes.includes(part)).map(p=>{const i=p.episodes.length>1?0:p.episodes[0],theme=p.theme+i;g.meta.themes[theme]={...g.meta.themes[p.theme],color:colors[i]};const link=part===2&&p.links.find(l=>l.url.includes('Scv_y4VvKvg'));return {...p,theme,kind:names[i]+' · '+p.kind,...(link?{links:[link,...p.links.filter(l=>l!==link)],time:link.time,timecode:link.timecode,videoUrl:link.url}:{})}});
$('.eyebrow').textContent='Бали · Север и восток';$('.lede').textContent='Выберите выпуск над поиском.'+' Линия маршрута относится к северу.';$('#list-title').textContent=names[part];$('.video-pill span:nth-child(2)').textContent='Часть 1';$('.hero__source').insertAdjacentHTML('afterend','<a class="video-pill" href="https://youtu.be/Scv_y4VvKvg" target="_blank" rel="noopener">▶ Часть 2 · 1:07:41</a>');
$('.map-legend ul').innerHTML='<li>🔵 Север</li><li>🟠 Восток</li><li>🟣 Оба выпуска</li>'+(part===2?'':'<li>Линия: Убуд → Ловина</li>');
if(part===2){for(const s of ['.map-caption','.route-switch','.filters','#stat-route','#stat-distance']){const e=$(s);(s.startsWith('#')?e.parentElement:e).style.display='none'}
document.addEventListener('DOMContentLoaded',()=>{const app=window.BaliGuideApp;if(!app)return;const t=$('#route-toggle');t.checked=false;t.dispatchEvent(new Event('change'));const fit=()=>app.map.fitBounds(g.places.map(p=>[p.lat,p.lng]),{padding:[40,40],maxZoom:14,animate:false});if(!location.hash)fit();$('#fit-button').addEventListener('click',e=>{e.stopImmediatePropagation();fit()},true)})}
})();
