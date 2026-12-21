function money(text){
 return /(?:^|[^\p{L}])(?:рупи[яийю]|доллар(?:ов|а|ы)?|рубл[ьяей]+|евро|idr|usd|бесплатно|цен[ауы]|стоимость|стоит\s+\d+)(?!\p{L})|[$₽€]/iu.test(text);
}
function cueIndex(places,features){
 const extra=new Map(features.map(({properties:p})=>[p.id,p.quote_cues]));
 const index=new Map();
 for(const {id,name,geoPrecision,primaryCue} of places){
  const cues=extra.get(id);
  for(const value of [primaryCue,...(Array.isArray(cues)?cues:[])]){
   if(!/^\d+$/.test(String(value)))continue;
   const n=Number(value);
   if(!Number.isSafeInteger(n)||n<1)continue;
   if(!index.has(n))index.set(n,new Map());
   index.get(n).set(id,{id,name,geoPrecision});
  }
 }
 return n=>Array.from(index.get(n)?.values()??[]);
}
