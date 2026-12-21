const app=window.BaliGuideApp,mobile=matchMedia('(max-width:900px)');
if(app){
 const sheet=document.createElement('section');
 sheet.id='place-sheet';sheet.hidden=true;sheet.setAttribute('aria-labelledby','sheet-title');
 sheet.innerHTML=`<button aria-label='Закрыть' style='float:right'>×</button><strong id='sheet-title'></strong><p></p><a target='_blank' rel='noopener noreferrer'>▶ Смотреть видео</a> · <a target='_blank' rel='noopener noreferrer'>Навигатор ↗</a><div><select aria-label='День поездки'></select> <button>＋ В мой план</button> <button>♡ В избранное</button></div><output role='status'></output>`;
 const css=document.createElement('style');
 css.textContent=`#place-sheet{position:fixed;z-index:3000;bottom:0;left:0;right:0;background:#fffaf0;color:#173e35;padding:16px 18px calc(16px + env(safe-area-inset-bottom));border-radius:24px 24px 0 0;box-shadow:0 -6px 32px #173e3533;max-height:46vh;overflow:auto;font:16px/1.4 system-ui}#place-sheet[hidden]{display:none}#place-sheet strong{font-size:21px}#place-sheet a{color:#175643;display:inline-block;padding:12px 0}#place-sheet button,#place-sheet select{min-height:44px;min-width:44px;border:0;border-radius:14px;background:#173e35;color:white;padding:8px;margin:2px;font-size:16px}#place-sheet :disabled{opacity:.55}#place-sheet output{display:block}`;
 document.head.append(css);document.body.append(sheet);
 const [close,add,fav]=sheet.querySelectorAll('button'),[video,nav]=sheet.querySelectorAll('a'),day=sheet.querySelector('select'),status=sheet.querySelector('output');
 for(let i=0;i<31;i++)day.add(new Option('День '+(i+1),i));
 const places=window.BALI_GUIDE.places;let current,store;
 function render(){
  const popup=app.map._popup;
  const place=places.find(x=>x.id===app.state.selected);
  if(!mobile.matches||!place||!popup?.isOpen()){sheet.hidden=true;current=null;return}
  current=place;sheet.hidden=false;sheet.scrollTop=0;
  sheet.querySelector('strong').textContent=place.name;sheet.querySelector('p').textContent=place.description;
  video.href=place.links[0].url;nav.href=`https://maps.apple.com/?daddr=${place.lat},${place.lng}`;
  status.textContent=store&&navigator.locks?'':'Запись недоступна. Откройте «Мой план».';
  add.disabled=fav.disabled=!store||!navigator.locks;
 }
 async function save(favorite){
  const place=current,index=day.selectedIndex;if(!store||!place)return;
  try{const result=await navigator.locks.request(store.key,()=>{
   const raw=localStorage.getItem(store.key),plan=store.read(raw,places);
   const ids=favorite?plan.fav:plan.days[index];
   if(ids.includes(place.id))return 'Уже добавлено';
   ids.push(place.id);const next=JSON.stringify(plan);store.read(next,places);
   if(localStorage.getItem(store.key)!==raw)throw Error();
   localStorage.setItem(store.key,next);return favorite?'Добавлено в избранное':'Добавлено в день '+(index+1);
  });if(current===place)status.textContent=result}catch{if(current===place)status.textContent='Не сохранено. Проверьте данные в разделе «Мой план».'}
 }
 add.onclick=()=>save(false);fav.onclick=()=>save(true);close.onclick=()=>app.map.closePopup();
 app.map.on('popupopen popupclose',()=>queueMicrotask(render));mobile.addEventListener('change',render);render();
 const script=document.createElement('script');script.src=new URL('./plan-store.js',import.meta.url);script.onload=()=>{store=PlanStore;render()};document.head.append(script);
}
