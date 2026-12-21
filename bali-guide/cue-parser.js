function parseCues(text) {
  const valid=[], rejected=[], seen=new Set();
  const blocks=text.replace(/\r\n?/g,'\n').trim().split(/\n[ \t]*\n+/).filter(Boolean);
  for (const [i,block] of blocks.entries()) {
    const [num,timing,...lines]=block.split('\n');
    const match=/^(\d\d:[0-5]\d:[0-5]\d,\d{3})\s+-->\s+(\d\d:[0-5]\d:[0-5]\d,\d{3})$/.exec((timing||'').trim());
    const body=lines.join(' ').trim(), id=Number(num);
    if (!/^\d+$/.test(num)||!Number.isSafeInteger(id)||id<1||seen.has(id)||!match||match[1]>=match[2]||!body) {
      rejected.push(i+1);
      continue;
    }
    seen.add(id);
    const [,start,end]=match;
    const [h,m,s]=start.slice(0,8).split(':').map(Number);
    valid.push({id:Number(num),start,end,body,sec:h*3600+m*60+s});
  }
  return {valid,rejected,total:blocks.length};
}
