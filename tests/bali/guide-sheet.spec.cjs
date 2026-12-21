const {test,expect}=require('@playwright/test');
test.use({viewport:{width:390,height:844},hasTouch:true,isMobile:true});
test('mobile sheet adds once to day two and favorites',async({page:p})=>{
 await p.goto('http://127.0.0.1:8765/bali-guide/');
 const row=p.locator('#places>li').first(),id=await row.getAttribute('data-id');
 await row.locator('button').tap();const sheet=p.locator('#place-sheet');
 await expect(sheet.locator('strong')).toHaveText(await row.locator('.place-name').innerText());
 await sheet.locator('select').selectOption('1');
 const add=sheet.getByText('＋ В мой план');await add.tap();await expect(sheet.locator('output')).toContainText('день 2');
 await add.tap();await expect(sheet.locator('output')).toHaveText('Уже добавлено');
 await sheet.getByText('♡ В избранное').tap();await expect(sheet.locator('output')).toContainText('избранное');
 const plan=await p.evaluate(()=>JSON.parse(localStorage.getItem('tripmap.bali.plan.v1')));expect(plan.days[1]).toEqual([id]);expect(plan.fav).toEqual([id]);
 await sheet.getByRole('button',{name:'Закрыть'}).tap();await expect(sheet).toBeHidden();
});
