'use strict';
const $=id=>document.getElementById(id), places=window.BALI_GUIDE.places, key=PlanStore.key;
let state=PlanStore.read(null,places), revision,busy=false;
function warn(message='План изменён в другой вкладке. Перечитайте план.'){
 $('warning').textContent=message;
 document.querySelectorAll('#plan button,#list button').forEach(b=>b.disabled=true);
}
function restore(){
 if(busy)return;
 try{
  const raw=localStorage.getItem(key);
  state=PlanStore.read(raw,places);
  revision=raw;
  $('warning').textContent='';
  if(!navigator.locks)warn('Только чтение: Web Locks недоступен.');
 }catch{warn('План не прочитан. Запись отключена. Проверьте данные и повторите попытку.')}
 render();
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
 const i=ids.indexOf(id);
 button(card,i<0?off:on,()=>i<0?ids.push(id):ids.splice(i,1));
}
function cardFor(p,prefix=''){
 const card=document.createElement('article'),h=document.createElement('h3'),a=document.createElement('a');
 a.href='./index.html#place='+encodeURIComponent(p.id);a.textContent=prefix+p.name;h.append(a);card.append(h);return card;
}
function render(onlyDay=false){
 const day=state.days[$('day').selectedIndex],plan=$('plan'),list=$('list');
 plan.replaceChildren(day.length?'Остановок: '+day.length:'Добавьте места из списка ниже');
 day.forEach((id,i)=>{
  const card=cardFor(places.find(p=>p.id===id),`${i+1}. `);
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