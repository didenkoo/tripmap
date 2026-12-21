const {test,expect}=require('@playwright/test');
test.use({viewport:{width:390,height:844},hasTouch:true,isMobile:true});
test('touch search opens one result and resets without focus',async({page:p})=>{
 await p.goto('http://127.0.0.1:8765/bali-guide/');
 await expect(p.locator('body')).toHaveAttribute('data-map-search','ready');
 const q=p.locator('#search');
 const name=await p.evaluate(()=>{const a=BALI_GUIDE.places;return a.find(x=>a.filter(y=>[y.name,y.nameLocal,y.kind,y.timecode,y.description,y.quote].join(' ').includes(x.timecode)).length===1).timecode});
 await q.fill(name);await expect(p.locator('#places>li:visible')).toHaveCount(1);
 await q.press('Enter');await expect(q).not.toBeFocused();
 await expect(p.locator('.popup-place')).toBeVisible();
 const icon=p.locator('#map .bali-div-icon').first();
 expect(await icon.evaluate(el=>getComputedStyle(el,'::after').width)).toBe('44px');
 await p.tap('#reset-button');await expect(q).toHaveValue('');await expect(q).not.toBeFocused();
 await expect(p.locator('#places>li:visible')).toHaveCount(26);
});
