const {test,expect}=require('@playwright/test');
const base='http://127.0.0.1:8765/bali-guide/';
const names=['index','review','planner','export'],labels=['Карта','Разбор','Мой план','Экспорт'];
const ready=['#map.leaflet-container','main article','#list article','#day option'];
const errors=new WeakMap();
test.beforeEach(async({page})=>{
 const list=[];errors.set(page,list);
 page.on('pageerror',e=>list.push(e.message));
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:8765/')&&r.status()>=400)list.push(r.status()+' '+r.url())});
 page.on('requestfailed',r=>{if(r.url().startsWith(base)&&r.failure()?.errorText!=='net::ERR_ABORTED')list.push(r.url())});
});
test.afterEach(async({page})=>expect(errors.get(page)).toEqual([]));
async function check(page,i){
 const nav=page.locator('#guide-nav');await expect(nav).toBeVisible();await expect(nav.locator('a')).toHaveText(labels);
 await expect(nav.locator('[aria-current=page]')).toHaveAttribute('href',names[i]+'.html');
 await expect(nav).toHaveCSS('display','grid');
 await expect(nav.locator('svg[aria-hidden=true]')).toHaveCount(4);
 for(const [j,n] of names.entries())await expect(nav.locator('a').nth(j)).toHaveAttribute('href',n+'.html');
}
for(const [i,n] of names.entries()){
 test('A '+n,async({page})=>{
 const r=await page.goto(base+n+'.html');expect(r.ok()).toBeTruthy();
 await expect(page.locator(ready[i]).first()).toBeAttached();
 expect(await page.evaluate(()=>window.BALI_GUIDE.places.length)).toBeGreaterThan(0);
 if(i===0)expect(await page.evaluate(()=>typeof L.markerClusterGroup)).toBe('function');
 if(i===1)await expect(page.locator('#errors')).not.toContainText('недоступны');
 if(i>=2)await expect(page.locator('#day option')).toHaveCount(31);
 if(i===3)await expect(page.locator('#notice')).toContainText('Нет остановок');
 });
 for(const [j,target] of names.entries())if(i!==j)test('Б '+n+' → '+target,async({page})=>{
 await page.goto(base+n+'.html');await check(page,i);
 await page.locator('#guide-nav a').nth(j).click();await expect(page).toHaveURL(base+target+'.html');await check(page,j);
 await page.goBack();await expect(page).toHaveURL(base+n+'.html');await check(page,i);
 });
}
test('Б каталог и смена ширины',async({page})=>{
 await page.goto(base);await check(page,0);
 for(const width of [761,760,390,1024]){
 await page.setViewportSize({width,height:850});const dock=width<=760;
 await expect(page.locator(dock?'body > #guide-nav':'.hero > #guide-nav')).toHaveCount(1);
 await expect(page.locator('#guide-nav')).toHaveCSS('position',dock?'fixed':'static');await check(page,0);
 }
});
