const PlanStore = (() => {
 const key='tripmap.bali.plan.v1';
 function inspect(raw,places){
  const plan=raw===null?{fav:[],seen:[],days:[[]]}:JSON.parse(raw);
  const known=new Set(places.map(p=>p.id)),missing=new Set();
  if(!Array.isArray(plan?.days)||!plan.days.length||plan.days.length>31)throw Error('Некорректное число дней');
  for(const ids of [plan.fav,plan.seen,...plan.days]){
   if(!Array.isArray(ids)||new Set(ids).size!==ids.length)throw Error('Некорректный список или повтор ID');
   for(const id of ids){
    if(!(typeof id==='string'&&id.trim())&&!Number.isSafeInteger(id))throw Error('Некорректный ID');
    if(!known.has(id))missing.add(id);
   }
  }
  while(plan.days.length<31)plan.days.push([]);
  return {plan,missing:[...missing],readOnly:missing.size>0};
 }
 function read(raw,places){
  const {plan,readOnly}=inspect(raw,places);
  if(readOnly)throw Error('В плане есть недоступные места');
  return plan;
 }
 async function recover(expected,places,approvedIds){
  if(!navigator.locks||typeof expected!=='string'||!Array.isArray(approvedIds))throw Error('Восстановление недоступно');
  const approved=new Set(approvedIds);
  return navigator.locks.request(key,()=>{
   if(localStorage.getItem(key)!==expected)throw Error('Перечитайте план');
   const {plan,missing}=inspect(expected,places);
   if(!missing.length||approved.size!==missing.length||missing.some(id=>!approved.has(id)))throw Error('Подтвердите список недоступных мест');
   const keep=id=>!approved.has(id);
   plan.fav=plan.fav.filter(keep);
   plan.seen=plan.seen.filter(keep);
   plan.days=plan.days.map(day=>day.filter(keep));
   const next=JSON.stringify(plan);
   read(next,places);
   const backupKey=key+'.backup.'+crypto.randomUUID();
   localStorage.setItem(backupKey,expected);
   if(localStorage.getItem(backupKey)!==expected||localStorage.getItem(key)!==expected)throw Error('Запись отменена');
   localStorage.setItem(key,next);
   return {backupKey,raw:next};
  });
 }
 return {key,read,inspect,recover};
})();
