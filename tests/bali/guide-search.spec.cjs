const {test,expect}=require('@playwright/test');
const rows=p=>p.locator('#places>li:visible');
test.beforeEach(async({page:p})=>{await p.goto('http://127.0.0.1:8765/bali-guide/');await expect(p.locator('body')).toHaveAttribute('data-map-search','ready')});
test('search fits filtered markers and resets',async({page:p})=>{
 await p.evaluate(()=>BaliGuideApp.map.setView([0,0],15,{animate:false}));
 await p.fill('#search','Ловина');
 await expect.poll(()=>p.evaluate(()=>{const {map,clusterGroup}=BaliGuideApp;const pins=clusterGroup.getLayers();return pins.length>0&&pins.every(m=>map.getBounds().contains(m.getLatLng()))})).toBe(true);
 await p.click('#fit-button');await expect(p.locator('#search')).toHaveValue('');await expect(rows(p)).toHaveCount(26);
});
test('filter hides selected place and clears URL',async({page:p})=>{
 await rows(p).first().locator('button').click();await expect(p).toHaveURL(/#place=/);await p.fill('#search','zz_no_match_923');await expect(rows(p)).toHaveCount(0);await expect(p).not.toHaveURL(/#place=/);
});
