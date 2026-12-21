(()=>{
 const nav=document.getElementById('guide-nav');
 if(!nav)return;
 const css=document.createElement('link');
 css.rel='stylesheet';css.href='navigation.css';
 if(!document.getElementById('guide-theme')){css.id='guide-theme';document.head.append(css)}
 const active=location.pathname.split('/').pop()||'index.html';
 nav.setAttribute('aria-label','Разделы гида');nav.replaceChildren();
 const pages=[['index','Карта','M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16'],['review','Разбор','M3 4h18v16H3z M10 8l6 4-6 4z'],['planner','Мой план','M4 5h16v16H4z M8 3v4 M16 3v4 M4 10h16 M9 15l2 2 4-4'],['export','Экспорт','M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5']];
 for(const [page,label,d] of pages){
  const a=document.createElement('a'),ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
  svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
  svg.setAttribute('width','20');svg.setAttribute('height','20');path.setAttribute('d',d);svg.append(path);
  a.href=page+'.html';if(active===a.href.split('/').pop())a.setAttribute('aria-current','page');
  a.append(svg,label);nav.append(a);
 }
 const mobile=matchMedia('(max-width: 760px)');
 const anchor=document.createComment('guide-nav');nav.before(anchor);
 function layout(){
  if(mobile.matches)document.body.append(nav);else anchor.after(nav);
  document.body.classList.toggle('guide-docked',mobile.matches);
 }
 layout();mobile.addEventListener('change',layout);
 if(document.getElementById('map'))document.addEventListener('DOMContentLoaded',()=>{
  import('./map-search.js');
  import('./place-sheet.js');
 });
})();