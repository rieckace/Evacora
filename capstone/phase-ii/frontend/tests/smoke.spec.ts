import {test,expect} from '@playwright/test';
test('live backend, WebGL twin, streaming, saved run, editor, experiment, theme and mobile',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/');await expect(page.getByRole('heading',{name:'Evacuation command center'})).toBeVisible();
 await expect(page.getByText('Backend online')).toBeVisible();await expect(page.locator('.twin3d canvas')).toBeVisible();
 await page.screenshot({path:'../research/desktop-preview.png',fullPage:true});
 await page.getByRole('button',{name:'Start run'}).click();await expect(page.getByText('Streaming',{exact:true})).toBeVisible();await page.screenshot({path:'../research/live-3d.png',fullPage:true});await expect(page.getByText('Run completed and stored in the database.')).toBeVisible({timeout:20000});
 await expect(page.getByRole('button',{name:'Run JSON'})).toBeVisible();await page.screenshot({path:'../research/3d-result.png',fullPage:true});
 await page.getByRole('button',{name:'2D',exact:true}).click();await expect(page.locator('.plan')).toBeVisible();
 await page.getByRole('button',{name:'Run archive'}).click();await expect(page.getByText('GCN forecast',{exact:true}).first()).toBeVisible();
 await page.getByRole('button',{name:'Building editor'}).click();await page.locator('input:not([type=number]):not([type=file])').first().fill('Panel test layout');await page.getByRole('button',{name:'Save layout'}).click();await expect(page.getByText('Layout saved in the database.')).toBeVisible();
 await page.getByRole('button',{name:'Experiment lab'}).click();await page.locator('input[type=number]').fill('1');await page.getByRole('button',{name:'Run experiment'}).click();await expect(page.getByText('Experiment saved with 5 computed trials.')).toBeVisible({timeout:25000});
 await expect(page.getByRole('heading',{name:'New experiment'})).toBeVisible();await page.screenshot({path:'../research/experiment-preview.png',fullPage:true});
 await page.getByRole('button',{name:'Model intelligence'}).click();await expect(page.getByText('Persistence baseline MAE')).toBeVisible();
 await page.getByRole('button',{name:'Light mode'}).click();await expect(page.locator('html')).toHaveAttribute('data-theme','light');await page.screenshot({path:'../research/model-light.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.getByRole('button',{name:'Simulation'}).click();await expect(page.locator('.plan')).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
 await page.screenshot({path:'../research/mobile-preview.png',fullPage:true});expect(errors).toEqual([]);
});
