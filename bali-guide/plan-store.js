const PlanStore = (() => {
  const key='tripmap.bali.plan.v1';
  function read(raw,places) {
    if(raw===null) return {fav:[],seen:[],days:Array.from({length:31},()=>[])};
    const plan=JSON.parse(raw);
    const known=new Set(places.map(p=>p.id));
    function check(ids) {
      if(!Array.isArray(ids)||ids.some(id=>!known.has(id))||new Set(ids).size!==ids.length)
        throw Error('Проверьте список мест: неизвестные или повторные ID');
    }
    if(!Array.isArray(plan?.days)||plan.days.length!==31) throw Error('Некорректный план');
    [plan.fav,plan.seen,...plan.days].forEach(check);
    return plan;
  }
  return {key,read};
})();
