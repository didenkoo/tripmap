if(window.BaliGuideApp) init(window.BaliGuideApp);
function init({map,clusterGroup,state,selectPlace,fitRoute}){
 const by=id=>document.getElementById(id),q=by('search'),list=by('places');
 let timer;
 function cancel(){clearTimeout(timer)}
 function fit(){
  if(!state.query.trim()&&state.filter==='all')return fitRoute(false);
  const points=clusterGroup.getLayers().map(m=>m.getLatLng());
  if(points.length)map.fitBounds(L.latLngBounds(points),{padding:[36,48],maxZoom:16,animate:false});
 }
 function update(){
  cancel();
  if(!state.selected&&location.hash.startsWith('#place='))selectPlace(null);
  timer=setTimeout(fit,350);
 }
 q.addEventListener('input',update);
 document.querySelectorAll('.filter').forEach(el=>el.addEventListener('click',update));
 function clear(){
  q.value='';
  q.dispatchEvent(new Event('input'));
  document.querySelector('[data-filter=all]').click();
  cancel();q.blur();
 }
 const touch=matchMedia('(pointer:coarse)');
 const style=document.createElement('style');
 style.textContent='@media(pointer:coarse){#map .bali-div-icon::after,#map .place-cluster::after{content:"";position:absolute;left:50%;top:50%;width:44px;height:44px;transform:translate(-50%,-50%);pointer-events:auto}}';
 document.head.append(style);
 q.enterKeyHint='search';
 q.addEventListener('keydown',e=>{
  if(!touch.matches||e.key!=='Enter'||e.isComposing)return;
  e.preventDefault();cancel();q.blur();fit();
  const results=list.querySelectorAll('li:not([hidden])');
  if(results.length===1)selectPlace(results[0].dataset.id,{forceReveal:true});
 });
 by('reset-button').addEventListener('click',e=>{
  if(touch.matches){e.stopImmediatePropagation();clear();fitRoute(false)}
 },true);
 by('reset-button').addEventListener('click',()=>{cancel();fitRoute(false)});
 by('fit-button').addEventListener('click',clear,true);
 list.addEventListener('click',e=>{
  const id=e.target.closest('.place-card__button')?.closest('li')?.dataset.id;
  if(!id)return;
  cancel();
  if(state.selected===id)selectPlace(id,{forceReveal:true});
 },true);
 map.on('dragstart',cancel);
 clusterGroup.on('click clusterclick',cancel);
 window.addEventListener('hashchange',()=>{
  if(!location.hash.startsWith('#place='))return;
  let id;try{id=decodeURIComponent(location.hash.slice(7))}catch{return}
  const row=Array.from(list.children).find(r=>r.dataset.id===id);
  if(!row)return;
  cancel();
  if(row.hidden){clear();selectPlace(id,{forceReveal:true})}
 },true);
 document.body.dataset.mapSearch='ready';
}
