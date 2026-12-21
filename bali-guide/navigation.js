const nav=document.getElementById('guide-nav');
for(const [page,label] of Object.entries({index:'Карта',review:'Разбор',planner:'Мой план',export:'Экспорт'})){
  const link=document.createElement('a');
  link.href=page+'.html';
  link.textContent=label;
  nav.append(link,' ');
}
