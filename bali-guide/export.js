const day=document.querySelector('#day'), buttons=document.querySelectorAll('button'), notice=document.querySelector('#notice'), stops=document.querySelector('#stops');
const places=window.BALI_GUIDE.places;
PlanStore.read(null,places).days.forEach((_,i)=>day.add(new Option(i+1,i)));
function refresh(){
 stops.replaceChildren();buttons.forEach(b=>b.disabled=true);
 try{
  const {plan,missing}=PlanStore.inspect(localStorage.getItem(PlanStore.key),places);
  const ids=plan.days[day.selectedIndex];
  if(!ids.length){notice.textContent='Нет остановок. Добавьте их в план в этом браузере.';return}
  const unavailable=ids.filter(id=>missing.includes(id));
  if(unavailable.length){
   notice.textContent='Экспорт дня остановлен. Недоступные ID: '+unavailable.join(', ')+'. Откройте «Мой план».';
   return;
  }
  const points=ids.map((id,i)=>{
   const {name,lat,lng,geoPrecision}=places.find(p=>p.id===id);
   if(!Number.isFinite(lat)||!Number.isFinite(lng)||Math.abs(lat)>90||Math.abs(lng)>180)throw Error();
   const label=name+(String(geoPrecision).startsWith('approximate')?' (примерно)':'');
   const li=document.createElement('li');li.textContent=label;stops.append(li);
   const node=document.createElement('span');node.textContent=String(i+1).padStart(2,'0')+'. '+label;
   const title='<name>'+node.innerHTML+'</name>';
   return {GPX:`<wpt lat='${lat}' lon='${lng}'>${title}</wpt>`,KML:`<Placemark>${title}<Point><coordinates>${lng},${lat}</coordinates></Point></Placemark>`};
  });
  notice.textContent='Точек: '+points.length;
  buttons.forEach(b=>{
   const type=b.textContent,body=points.map(p=>p[type]).join('');
   const xml=type==='GPX'?`<gpx xmlns='http://www.topografix.com/GPX/1/1' version='1.1' creator='TripMap'>${body}</gpx>`:`<kml xmlns='http://www.opengis.net/kml/2.2'><Document>${body}</Document></kml>`;
   b.disabled=false;b.onclick=()=>{
    const a=document.createElement('a');a.download=`bali-day-${day.value}.${type.toLowerCase()}`;
    a.href=URL.createObjectURL(new Blob([xml],{type:'application/xml'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
   };
  });
 }catch{stops.replaceChildren();notice.textContent='Не удалось прочитать план или координаты. Проверьте данные в планировщике.'}
}
day.onchange=refresh;window.addEventListener('pageshow',refresh);window.addEventListener('storage',refresh);