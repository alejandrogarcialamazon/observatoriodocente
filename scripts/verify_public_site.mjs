// Read-only browser/HTTPS verification against an explicitly supplied public URL.
import assert from 'node:assert/strict';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {chromium} from 'playwright';
import axe from 'axe-core';
const base=process.argv[2];
if(!base?.startsWith('https://'))throw Error('Supply the authorized HTTPS site URL');
const expected=JSON.parse(readFileSync(new URL('../app/static/release.json',import.meta.url)));
const snapshot=JSON.parse(readFileSync(new URL('../data/public-snapshot.json',import.meta.url)));
const browser=await chromium.launch({headless:true,...(process.env.BROWSER_EXECUTABLE_PATH?{executablePath:process.env.BROWSER_EXECUTABLE_PATH}:{})});
try{
  const context=await browser.newContext({viewport:{width:1440,height:1000}});
  const page=await context.newPage();const moduleURLs=[];page.on('request',r=>{if(new URL(r.url()).pathname==='/assets/data.mjs')moduleURLs.push(new URL(r.url()));});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const response=await page.goto(base);assert.equal(response.status(),200);
  const headers=response.headers();
  assert.match(headers['strict-transport-security'],/max-age=31536000/);
  assert.match(headers['content-security-policy'],/script-src 'self'/);
  assert.equal(headers['x-content-type-options'],'nosniff');
  assert.equal(headers['x-frame-options'],'DENY');
  await page.locator('#selection').filter({hasText:'39 de 39 cursos'}).waitFor();
  await page.locator('#web-version').filter({hasText:expected.version}).waitFor();
  assert.equal(await page.locator('.site-header nav a').count(),5);
  await page.locator('#survey-status').filter({hasText:'464 respuestas'}).waitFor();
  assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['258','102','104']);
  const expectedSurveys=JSON.parse(readFileSync(new URL('../data/survey-snapshot.json',import.meta.url)));
  assert.deepEqual(await (await page.request.get(new URL('/api/surveys',base).href)).json(),expectedSurveys);
  await page.locator('#survey-year').selectOption('2024');
  assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['70','0','0']);
  await page.locator('#survey-year').selectOption('2026');
  assert.equal(await page.locator('.survey-instrument').count(),2);
  await page.locator('#survey-year').selectOption('');
  assert.equal(await page.locator('.practice').count(),3);
  const pedagogy=page.locator('.pedagogical-history');
  assert.equal(await pedagogy.locator('li').count(),3);
  assert.match(await pedagogy.innerText(),/DESDE 2022/);
  assert.match(await pedagogy.innerText(),/aprendizaje basado en proyectos \(ABP\)/);
  assert.match(await pedagogy.innerText(),/microenseñanza/);
  assert.match(await pedagogy.innerText(),/aportada por el docente/);
  assert.deepEqual(await page.locator('#student-states .state-metric strong').allTextContents(),['345','288','256']);
  assert.match(await page.locator('#outcomes').innerText(),/179/);
  assert.match(await page.locator('#outcomes').innerText(),/103/);
  assert.equal(await page.locator('#export').count(),0);
  assert.ok(moduleURLs.length>0&&moduleURLs.every(url=>url.searchParams.get('v')));
  const actual=await (await page.request.get(new URL('/api/stats',base).href)).json();
  assert.deepEqual(actual,snapshot);
  const qa=await (await page.request.get(new URL('/api/data-quality',base).href)).json();assert.equal(qa.status,'passed');
  for(const path of ['/healthz','/assets/private.json','/docs'])assert.equal((await page.request.get(new URL(path,base).href)).status(),404,path);
  assert.equal((await page.request.post(new URL('/api/stats',base).href,{data:{probe:true}})).status(),405);
  mkdirSync('test-results',{recursive:true});
  await page.screenshot({path:'test-results/public-desktop.png'});
  await page.locator('.administrative').screenshot({path:'test-results/public-states.png'});
  await page.locator('#muestras').screenshot({path:'test-results/public-practices.png'});
  await page.locator('#subject').selectOption('Redes de Datos I');
  assert.equal(await page.locator('#course-rows tr').count(),20);
  await page.locator('.course-button').first().click();
  assert.equal(await page.locator('#detail').evaluate(n=>n.open),true);await page.keyboard.press('Escape');
  await page.locator('#reset').click();
  await page.evaluate(axe.source);
  const accessibility=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}}));
  assert.deepEqual(accessibility.violations.map(v=>v.id),[]);
  await page.setViewportSize({width:390,height:844});
  await page.evaluate(()=>{document.activeElement.blur();window.scrollTo({top:0,left:0,behavior:'instant'});});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  await page.screenshot({path:'test-results/public-mobile.png'});
  for(const width of [390,1440]){
    await page.setViewportSize({width,height:900});
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.evaluate(()=>scrollTo({top:1500,behavior:'instant'}));
    assert.ok(Math.abs((await page.locator('.site-header').boundingBox()).y)<1);
    for(const id of ['historial','encuestas','muestras','metodologia']){
      await page.locator(`.site-header nav a[href="#${id}"]`).click();
      await page.waitForFunction(id=>{
        const target=document.getElementById(id).getBoundingClientRect();
        const header=document.querySelector('.site-header').getBoundingClientRect();
        return target.top>=header.bottom-1&&target.top<header.bottom+90;
      },id);
    }
    await page.locator('.site-header nav a[href="#encuestas"]').click();
    await page.waitForFunction(()=>document.getElementById('encuestas').getBoundingClientRect().top>=document.querySelector('.site-header').getBoundingClientRect().bottom-1);
    await page.waitForFunction(()=>document.querySelector('.site-header nav a[aria-current="location"]')?.getAttribute('href')==='#encuestas');
    await page.screenshot({path:`test-results/public-surveys-${width}.png`});
    await page.locator('.survey-themes').first().locator('summary').click();
    const a11y=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}}));
    assert.deepEqual(a11y.violations.map(v=>v.id),[]);
    await page.locator('.survey-themes').first().locator('summary').click();
  }
  assert.deepEqual(errors,[]);
  const receipt={status:'passed',checked_at:new Date().toISOString(),url:base,release:expected.version,
    dataset_version:actual.dataset_version,courses:39,subjects:4,enrollments:990,
    https_headers:'passed',public_routes:'passed',filters:'passed',course_detail:'passed',
    accessibility_rules:'passed',mobile:'passed',failed_withdrawals:179,failed_without_B:103,E_enrollments:288,E_unique_people:256,csv_absent:true,practice_samples:3,versioned_module_cache:true,sticky_header:'passed',anchor_clearance:'passed',pedagogical_history:'declared-by-owner-since-2022',surveys:{responses:464,presentation:258,closing:102,redhat_requests:104,scales:'separate',filters:'passed'}};
  writeFileSync('test-results/public-verification.json',JSON.stringify(receipt,null,2)+'\n');
  console.log(JSON.stringify(receipt));await context.close();
}finally{await browser.close();}
