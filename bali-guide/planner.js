'use strict';
const $=id=>document.getElementById(id), places=window.BALI_GUIDE.places, key='tripmap.bali.plan.v1';
const state={fav:[],seen:[],days:Array.from({length:31},()=>[])};
const clean=ids=>[...new Set(ids.filter(id=>places.some(p=>p.id===id)))];
let revision,busy=false;
function warn(message='План изменён в другой вкладке. Обновите страницу.'){
 $('warning').textContent=message;
 document.querySelectorAll('button').forEach(b=>b.disabled=true);
}
try{
 revision=localStorage.getItem(key);
 const old=JSON.parse(revision);
 if(old){const days=state.days.map((_,i)=>clean(old.days[i]));Object.assign(state,{fav:clean(old.fav),seen:clean(old.seen),days})}
 if(!navigator.locks)warn('Только чтение: Web Locks недоступен.');
}catch{warn('Не удалось загрузить план. Запись отключена.')}
state.days.forEach((_,i)=>$('day').add(new Option(i+1,i)));
async function edit(change){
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
 }catch{Object.assign(state,JSON.parse(before));warn('Изменение не сохранено. Проверьте хранилище и обновите страницу.')}
 finally{busy=false;render()}
}
window.addEventListener('storage',e=>{
 if(e.key!==key&&e.key!==null)return;
 try{if(localStorage.getItem(key)!==revision)warn()}catch{warn('Хранилище недоступно.')}
});
function button(card,label,fn,disabled=false){
 const b=document.createElement('button');b.textContent=label;b.disabled=disabled||!!$('warning').textContent;b.onclick=()=>edit(fn);card.append(b);
}
function toggle(card,ids,id,on,off){const i=ids.indexOf(id);button(card,i<0?off:on,()=>i<0?ids.push(id):ids.splice(i,1))}
function cardFor(p,prefix=''){
 const card=document.createElement('article'),h=document.createElement('h3'),a=document.createElement('a');
 a.href='./index.html#place='+encodeURIComponent(p.id);a.textContent=prefix+p.name;h.append(a);card.append(h);return card;
}
function render(){
 const day=state.days[$('day').selectedIndex],plan=$('plan'),list=$('list');
 plan.replaceChildren(day.length?'Остановок: '+day.length:'Добавьте места из списка ниже');list.replaceChildren();
 day.forEach((id,i)=>{
  const card=cardFor(places.find(p=>p.id===id),`${i+1}. `);
  for(const d of [-1,1])button(card,d<0?'↑ Выше':'↓ Ниже',()=>{day.splice(i,1);day.splice(i+d,0,id)},i+d<0||i+d>=day.length);
  button(card,'Убрать',()=>day.splice(i,1));plan.append(card);
 });
 const filter=[null,state.fav,state.seen][$('mode').selectedIndex];
 for(const p of places){
  if(filter&&!filter.includes(p.id)||!p.name.toLowerCase().includes($('query').value.trim().toLowerCase()))continue;
  const card=cardFor(p);toggle(card,day,p.id,'Убрать из дня','+ В план');toggle(card,state.fav,p.id,'♥ В избранном','♡ В избранное');toggle(card,state.seen,p.id,'✓ Посещено','Отметить посещение');list.append(card);
 }
 if(!list.childElementCount)list.textContent='Нет подходящих мест';
}
$('query').oninput=$('day').onchange=$('mode').onchange=render;render();