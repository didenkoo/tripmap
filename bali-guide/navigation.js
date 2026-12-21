(()=>{
 const nav=document.getElementById('guide-nav');if(!nav)return;
 if(document.getElementById('map')&&window.BALI_GUIDE){
 const list=window.BALI_GUIDE.places;
 function east(id,name,nameLocal,lat,lng,time,timecode,theme,geoSource){
 const url='https://www.youtube.com/watch?v=Scv_y4VvKvg&t='+time+'s';
 const link={label:'Часть 2 · '+name,timecode,time,url};
 const old=list.find(p=>p.id===id||p.name===name||p.nameLocal===nameLocal||(id==='batur'&&/батур/i.test(p.name)&&!/озеро/i.test(p.name)));
 if(old){if(!old.links.some(l=>l.url===url)){old.links.push(link);old.kind+=' · Обе части · Часть 2 '+timecode}return}
 if(lat==null)return;
 list.push({id,name,nameLocal,lat,lng,time,timecode,theme,geoSource,geoPrecision:'approximate_locality',scope:'context',order:null,kind:'Часть 2 · Район',description:'Восточный Бали. Метка района, не точное место съёмки.',quote:'',videoUrl:url,links:[link],primaryCue:null});
 }
 east('batur','Вулкан Батур','Mount Batur',null,null,1145,'19:05');
 east('sidemen','Сидеман','Sidemen',-8.4842,115.4452,1425,'23:45','nature','https://mapcarta.com/15600202');
 east('amed','Амед','Amed',-8.3346,115.6409,2115,'35:15','coast','https://mapcarta.com/Amed');
 document.querySelector('.eyebrow').textContent='Бали · Север и восток';
 document.querySelector('.lede').textContent='Места двух выпусков. Линия показывает только первый маршрут. Для восточных точек введите «Часть 2».';
 document.querySelector('.video-pill span:nth-child(2)').textContent='Часть 1';
 const a=document.createElement('a');a.className='video-pill';a.href='https://www.youtube.com/watch?v=Scv_y4VvKvg';a.textContent='▶ Часть 2 · 1:07:41';a.target='_blank';a.rel='noopener';document.querySelector('.hero__source').after(a);
 document.querySelector('#list-title').textContent='Места двух выпусков';
 }
 const css=document.createElement('link');css.rel='stylesheet';css.href='navigation.css';if(!document.getElementById('guide-theme')){css.id='guide-theme';document.head.append(css)}
 const active=location.pathname.split('/').pop()||'index.html';nav.setAttribute('aria-label','Разделы гида');nav.replaceChildren();
 const pages=[['index','Карта','M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16'],['review','Разбор','M3 4h18v16H3z M10 8l6 4-6 4z'],['planner','Мой план','M4 5h16v16H4z M8 3v4 M16 3v4 M4 10h16 M9 15l2 2 4-4'],['export','Экспорт','M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5']];
 for(const [page,label,d] of pages){const a=document.createElement('a'),ns='http://www.w3.org/2000/svg';const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('width','20');svg.setAttribute('height','20');path.setAttribute('d',d);svg.append(path);a.href=page+'.html';if(active===a.href.split('/').pop())a.setAttribute('aria-current','page');a.append(svg,label);nav.append(a)}
 const mobile=matchMedia('(max-width: 760px)');const anchor=document.createComment('guide-nav');nav.before(anchor);function layout(){if(mobile.matches)document.body.append(nav);else anchor.after(nav);document.body.classList.toggle('guide-docked',mobile.matches)}layout();mobile.addEventListener('change',layout);
 if(document.getElementById('map'))document.addEventListener('DOMContentLoaded',()=>{import('./map-search.js');import('./place-sheet.js')});
})();