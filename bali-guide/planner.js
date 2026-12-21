'use strict';
const $=id=>document.getElementById(id), places=window.BALI_GUIDE.places, key=PlanStore.key;
let state=PlanStore.read(null,places), revision,busy=false;
function warn(message='План изменён в другой вкладке. Перечитайте план.'){
 $('warning').textContent=message;
 $('recover').hidden=true;
 document.querySelectorAll('#plan button,#list button').forEach(b=>b.disabled=true);
}
function restore(){
 if(busy)return;
 state=PlanStore.read(null,places);
 revision=undefined;
 $('backup').hidden=$('recover').hidden=true;
 try{
  const raw=localStorage.getItem(key);
  if(raw!==null){
   $('backup').hidden=false;
   $('backup').onclick=()=>download(raw);
  }
  const result=PlanStore.inspect(raw,places);
  state=result.plan;
  revision=raw;
  $('warning').textContent='';
  if(result.readOnly){
   warn('Только чтение. Недоступные ID: '+result.missing.join(', ')+(!navigator.locks?' Восстановление требует Web Locks.':''));
   $('recover').hidden=!navigator.locks;
   $('recover').onclick=()=>repair(raw,result.missing);
  }else if(!navigator.locks)warn('Только чтение: Web Locks недоступен.');
 }catch{warn('План не прочитан. Запись отключена. Проверьте данные и повторите попытку.')}
 render();
}
function download(raw){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([raw],{type:'application/json'}));
 a.download='bali-original-'+Date.now()+'.json';
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
async function repair(raw,ids){
 if(busy||raw!==revision||!confirm('Удалить из всех дней, избранного и посещённых следующие ID: '+JSON.stringify(ids)+'? Перед записью будет создана локальная копия.'))return;
 busy=true;$('recover').disabled=true;
 try{
  await PlanStore.recover(raw,places,ids);
 }catch(err){warn('Восстановление не завершено. Перечитайте план. '+err.message);return}
 finally{busy=false;$('recover').disabled=false}
 restore();
}
async function edit(change,onlyDay){
 if(busy||$('warning').textContent)return;
 busy=true;
 const expected=revision,before=JSON.stringify(state);
 try{
  await navigator.locks.request(key,()=>{
   if(localStorage.getItem(key)!==expected){warn();return}
   change();
   const next=JSON.stringify(state);
   localStorage.setItem(key,next);
   revision=next;
  });
 }catch{state=JSON.parse(before);warn('Изменение не сохранено. Перечитайте план.')}
 finally{busy=false;render(onlyDay&&!$('warning').textContent)}
}
window.addEventListener('storage',e=>{
 if(e.key!==key&&e.key!==null)return;
 try{if(localStorage.getItem(key)!==revision)warn()}catch{warn('Хранилище недоступно.')}
});
function button(card,label,fn,disabled=false,onlyDay=false){
 const b=document.createElement('button');
 b.textContent=label;b.disabled=disabled||!!$('warning').textContent;
 b.onclick=()=>edit(fn,onlyDay);card.append(b);
}
function toggle(card,ids,id,on,off){
 button(card,ids.includes(id)?on:off,()=>{
  const i=ids.indexOf(id);
  if(i<0)ids.push(id);else ids.splice(i,1);
 });
}
function cardFor(p,prefix=''){
 const card=document.createElement('article'),h=document.createElement('h3'),a=document.createElement('a');
 a.href='./index.html#place='+encodeURIComponent(p.id);a.textContent=prefix+p.name;h.append(a);card.append(h);return card;
}
function render(onlyDay=false){
 const day=state.days[$('day').selectedIndex],plan=$('plan'),list=$('list');
 plan.replaceChildren(day.length?'Остановок: '+day.length:'Добавьте места из списка ниже');
 day.forEach((id,i)=>{
  const p=places.find(p=>p.id===id);
  if(!p){
   const item=document.createElement('article');
   item.textContent=`${i+1}. Недоступное место: ${id}`;plan.append(item);return;
  }
  const card=cardFor(p,`${i+1}. `);
  for(const d of [-1,1])button(card,d<0?'↑ Выше':'↓ Ниже',()=>{day.splice(i,1);day.splice(i+d,0,id)},i+d<0||i+d>=day.length,true);
  button(card,'Убрать',()=>day.splice(i,1));plan.append(card);
 });
 if(onlyDay)return;
 list.replaceChildren();
 const filter=[null,state.fav,state.seen][$('mode').selectedIndex];
 for(const p of places){
  if(filter&&!filter.includes(p.id)||!p.name.toLowerCase().includes($('query').value.trim().toLowerCase()))continue;
  const card=cardFor(p);
  toggle(card,day,p.id,'Убрать из дня','+ В план');
  toggle(card,state.fav,p.id,'♥ В избранном','♡ В избранное');
  toggle(card,state.seen,p.id,'✓ Посещено','Отметить посещение');list.append(card);
 }
 if(!list.childElementCount)list.textContent='Нет подходящих мест';
}
state.days.forEach((_,i)=>$('day').add(new Option(i+1,i)));
$('retry').onclick=restore;
$('query').oninput=$('day').onchange=$('mode').onchange=()=>render();
restore();