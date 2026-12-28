import {test, before, after} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, mkdirSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import net from 'node:net';
import {setTimeout as delay} from 'node:timers/promises';
import {chromium} from 'playwright';
import axe from 'axe-core';

const data = JSON.parse(readFileSync(new URL('../data/public-snapshot.json', import.meta.url)));
let browser, server, base, clientId=0;

before(async () => {
  const portProbe = net.createServer(); portProbe.listen(0, '127.0.0.1'); await once(portProbe, 'listening');
  const port = portProbe.address().port; await new Promise(resolve => portProbe.close(resolve));
  base = `http://127.0.0.1:${port}`;
  server = spawn(process.env.PYTHON || 'python3', ['tests/preview_server.py', String(port)], {stdio: ['ignore', 'ignore', 'pipe']});
  let errors = ''; server.stderr.on('data', b => {errors = (errors + b).slice(-4000);});
  let ready = false;
  for (let i = 0; i < 100; i++) {
    if (server.exitCode != null) throw Error('Preview failed: ' + errors);
    try {if ((await fetch(base + '/healthz')).ok) {ready = true; break;}} catch {}
    await delay(100);
  }
  assert.ok(ready, 'Local public-only preview did not start: ' + errors);
  browser = await chromium.launch({headless: true, ...(process.env.BROWSER_EXECUTABLE_PATH
    ? {executablePath: process.env.BROWSER_EXECUTABLE_PATH} : {})});
});

after(async () => {
  await browser?.close();
  if (server && server.exitCode == null) {server.kill('SIGTERM'); await once(server, 'exit');}
});

async function pageTest(fn, options = {}) {
  const context = await browser.newContext({viewport: {width: 1440, height: 1000}, extraHTTPHeaders:{'X-Forwarded-For':`198.51.100.${++clientId}`}, ...options});
  try {await fn(await context.newPage());} finally {await context.close();}
}
async function loaded(page) {
  await page.goto(base);
  await page.locator('#selection').filter({hasText: '39 de 39 cursos'}).waitFor();
  await page.locator('#survey-status').filter({hasText:'464 respuestas'}).waitFor();
}
test('full view, capture/version labels, denominators, detail and no CSV export', async () => pageTest(async page => {
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await loaded(page);
  assert.equal(await page.locator('#course-rows tr').count(), 39);
  assert.match(await page.locator('#attendance').innerText(), /975 de 990/);
  assert.match(await page.locator('#attendance').innerText(), /15 sin registro/);
  assert.match(await page.locator('#outcomes').innerText(), /680 de 990/);
  assert.match(await page.locator('#dataset-version').innerText(), /2026-12-28\.1.*JSON 3/);
  await page.locator('#web-version').filter({hasText: 'Publicación de esta versión'}).waitFor();
  assert.match(await page.locator('#snapshot').innerText(), /Captura:/);
  assert.equal(await page.locator('#export, #export-metadata').count(), 0);
  assert.equal(await page.getByText('Descargar CSV público',{exact:true}).count(),0);
  const quality = await (await page.request.get(base + '/api/data-quality')).json();
  assert.equal(quality.status, 'passed'); assert.equal(quality.dataset_version, data.dataset_version);
  for (const name of ['data-dictionary.md', 'data-changelog.md']) {
    const r = await page.request.get(base + '/assets/' + name); assert.equal(r.status(), 200);
  }
  await page.locator('.course-button').first().click();
  assert.equal(await page.locator('#detail').evaluate(n => n.open), true);
  await page.keyboard.press('Escape'); assert.equal(await page.locator('#detail').evaluate(n => n.open), false);
  mkdirSync('test-results', {recursive: true});
  await page.evaluate(()=>{document.activeElement.blur();window.scrollTo({top:0,left:0,behavior:"instant"});});
  await page.waitForFunction(()=>scrollY===0);
  await page.screenshot({path: 'test-results/status-desktop.png'});
  assert.deepEqual(errors, []);
}));

test('year and canonical subject filters combine all network aliases', async () => pageTest(async page => {
  await loaded(page);
  await page.locator('#subject').selectOption('Redes de Datos I');
  const selected = data.courses.filter(c => c.subject === 'Redes de Datos I');
  assert.equal(await page.locator('#course-rows tr').count(),selected.length);
  assert.equal(await page.locator('#metrics .metric').nth(1).locator('strong').innerText(),String(selected.reduce((n,c)=>n+c.enrollments,0)));
  const options=await page.locator('#subject option').allTextContents();
  assert.equal(options.length,5); assert.ok(!options.includes('Teleinformática'));
  const original=selected.find(c=>c.original_subject!==c.subject);
  const row=page.locator('#course-rows tr').filter({hasText:`curso ${original.id}`});
  await row.locator('.course-button').click();
  assert.match(await page.locator('#detail-content').innerText(),new RegExp(original.original_subject));
  await page.locator('#close-detail').click();
  await page.locator('#year').selectOption('2026');
  assert.equal(await page.locator('#course-rows tr').count(),selected.filter(c=>c.year===2026).length);
  await page.locator('#reset').click(); assert.equal(await page.locator('#course-rows tr').count(),39);
}));

test('single small and mixed selections show exact counts while results remain protected', async () => pageTest(async page => {
  await loaded(page);
  const c = data.courses.find(c => c.small_cohort && data.courses.filter(x => x.year === c.year
    && x.subject === c.subject && x.program === c.program).length === 1);
  assert.ok(c, 'Expected an isolatable small cohort in the public fixture');
  await page.locator('#year').selectOption(String(c.year));
  await page.locator('#subject').selectOption(c.subject); await page.locator('#program').selectOption(c.program);
  assert.match(await page.locator('#outcomes').innerText(), /protegidos/);
  assert.match(await page.locator('#attendance').innerText(), /protegida/);
  assert.equal(await page.locator('#metrics .metric').nth(1).locator('strong').innerText(), String(c.enrollments));
  assert.match(await page.locator('#course-rows tr').innerText(),new RegExp(String(c.enrollments)));
  await page.locator('.course-button').click(); assert.match(await page.locator('#detail-content').innerText(), /menos de 10/);
  await page.locator('#close-detail').click(); await page.locator('#program').selectOption(''); await page.locator('#subject').selectOption('');
  const mixed = data.courses.filter(x => x.year === c.year);
  assert.ok(mixed.some(x => x.small_cohort) && mixed.some(x => !x.small_cohort));
  assert.match(await page.locator('#outcomes').innerText(), /protegidos/);
  assert.equal(await page.locator('#metrics .metric').nth(1).locator('strong').innerText(),String(mixed.reduce((n,c)=>n+c.enrollments,0)));
}));

test('empty selection is explicit; unknown hours are never shown as zero', async () => pageTest(async page => {
  await loaded(page); await page.locator('#year').selectOption('2020');
  assert.equal(await page.locator('#metrics .metric').nth(3).locator('strong').innerText(), '—');
  const subject = [...new Set(data.courses.map(c => c.subject))].find(s => !data.courses.some(c => c.year === 2020 && c.subject === s));
  await page.locator('#subject').selectOption(subject);
  assert.match(await page.locator('#selection').innerText(), /0 de 39/);
  assert.match(await page.locator('#attendance').innerText(), /No hay cursos/);
  assert.match(await page.locator('#course-rows').innerText(), /No hay cursos/);
}));

test('loading disables controls and transitions to real data', async () => pageTest(async page => {
  let release;
  await page.route('**/api/stats', async route => {
    await new Promise(resolve => {release = resolve;});
    await route.fulfill({json: data});
  });
  await page.goto(base); await page.locator('#load-status').filter({hasText: 'Cargando estadísticas'}).waitFor();
  assert.equal(await page.locator('#year').isDisabled(), true);
  release(); await page.locator('#selection').filter({hasText: '39 de 39'}).waitFor();
  assert.equal(await page.locator('#year').isDisabled(), false);
}));

test('HTTP error supports a clean retry without duplicate rows or options', async () => pageTest(async page => {
  let calls = 0;
  await page.route('**/api/stats', route => ++calls === 1 ? route.fulfill({status: 503, json: {detail: 'unavailable'}}) : route.fulfill({json: data}));
  await page.goto(base); await page.locator('#error').waitFor();
  assert.equal(await page.locator('#metrics .metric').count(), 0);
  assert.doesNotMatch(await page.locator('#snapshot').innerText(), /Cargando/);
  await page.locator('#retry').click(); await page.locator('#selection').filter({hasText: '39 de 39'}).waitFor();
  assert.equal(await page.locator('#year option').count(), 8); assert.equal(calls, 2);
}));

test('timeout, malformed JSON, incompatible schema and privacy failure end in an error', async t => {
  for (const mode of ['timeout', 'json', 'schema', 'privacy']) await t.test(mode, async () => pageTest(async page => {
    if (mode === 'timeout') await page.clock.install();
    await page.route('**/api/stats', route => {
      if (mode === 'timeout') return;
      if (mode === 'json') return route.fulfill({body: '{', contentType: 'application/json'});
      const d = structuredClone(data);
      if (mode === 'schema') d.schema_version = 2;
      if (mode === 'privacy') d.courses.find(c => c.small_cohort).attendance_sum = 50;
      return route.fulfill({json: d});
    });
    await page.goto(base);
    if (mode === 'timeout') {
      await page.locator('#load-status').filter({hasText: 'Cargando estadísticas'}).waitFor();
      await page.clock.fastForward(10001);
    }
    await page.locator('#error').waitFor(); assert.equal(await page.locator('#retry').isVisible(), true);
    assert.equal(await page.locator('#metrics .metric').count(), 0);
    }));
});

test('no JavaScript shows an honest fallback and keeps controls disabled', async () => pageTest(async page => {
  await page.goto(base);
  assert.match(await page.locator('noscript').innerText(), /JavaScript está deshabilitado/);
  assert.equal(await page.locator('#year').isDisabled(), true);
  assert.doesNotMatch(await page.locator('#snapshot').innerText(), /Cargando|Consultando/);
}, {javaScriptEnabled: false}));

test('release metadata failure does not hide valid statistics', async () => pageTest(async page => {
  await page.route('**/assets/release.json', route => route.fulfill({status: 503}));
  await loaded(page); await page.locator('#web-version').filter({hasText: 'no disponibles'}).waitFor();
  assert.equal(await page.locator('#error').isVisible(), false);
}));

test('untrusted course text is rendered as text without injecting HTML', async () => pageTest(async page => {
  const d=structuredClone(data); d.courses[0].subject='<img src=x onerror="alert(1)">';
  await page.route('**/api/stats',route=>route.fulfill({json:d}));
  await loaded(page);
  assert.equal(await page.locator('.course-button').first().textContent(),d.courses[0].subject);
  assert.equal(await page.locator('#course-rows img').count(),0);
}));

test('mobile layout keeps the page width and course detail usable', async () => pageTest(async page => {
  await loaded(page);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await page.locator('.course-button').first().scrollIntoViewIfNeeded(); assert.equal(await page.locator('.course-button').first().isVisible(),true);
  await page.evaluate(()=>{document.activeElement.blur();window.scrollTo({top:0,left:0,behavior:"instant"});});
  await page.waitForFunction(()=>scrollY===0);
  await page.screenshot({path: 'test-results/status-mobile.png'});
}, {viewport: {width: 390, height: 844}}));

test('horizontal layout uses the screen and keeps charts in the first viewport', async () => pageTest(async page => {
  await loaded(page);
  assert.equal(await page.locator('.sidebar').count(),0);
  assert.equal(await page.locator('.site-header nav a').count(),5);
  const main=await page.locator('main').boundingBox();
  assert.ok(main.width>1300 && main.x<45);
  const metrics=await page.locator('#metrics').boundingBox();
  const chart=await page.locator('.chart-grid').first().boundingBox();
  assert.ok(metrics.y<400 && chart.y<650);
  assert.match(await page.locator('.chart-grid h2').first().innerText(),/Cursos por año/);
}));

test('keyboard navigation, reading guide and dialog preserve focus', async () => pageTest(async page => {
  await loaded(page);
  await page.locator('.skip').focus(); await page.keyboard.press('Enter');
  assert.equal(await page.locator('main').evaluate(n=>n===document.activeElement),true);
  await page.locator('a[href="#historial"]').focus(); await page.keyboard.press('Enter');
  await page.locator('a[href="#historial"][aria-current="location"]').waitFor();
  const button=page.locator('.course-button').first();
  await button.focus(); await page.keyboard.press('Enter');
  assert.equal(await page.locator('#close-detail').evaluate(n=>n===document.activeElement),true);
  await page.keyboard.press('Tab'); assert.equal(await page.locator('#close-detail').evaluate(n=>n===document.activeElement),true);
  await page.keyboard.press('Escape'); assert.equal(await button.evaluate(n=>n===document.activeElement),true);
  await page.locator('.reading-guide summary').focus(); await page.keyboard.press('Enter');
  assert.equal(await page.locator('.reading-guide').getAttribute('open'),'');
}));

test('responsive layouts and horizontal table work from 320 to 1920 pixels', async t => {
  for(const width of [320,390,768,1024,1920]) await t.test(String(width),async()=>pageTest(async page=>{
    await loaded(page);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    assert.equal(await page.locator('.site-header nav').isVisible(),true);
    if(width<=390){
      const table=page.locator('#historial .table-wrap'); await table.focus(); await page.keyboard.press('ArrowRight');
      await page.waitForFunction(()=>document.querySelector('#historial .table-wrap').scrollLeft>0);
    }
  },{viewport:{width,height:900}}));
});

test('reduced motion disables smooth scrolling',async()=>pageTest(async page=>{
  await loaded(page);
  assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement).scrollBehavior),'auto');
},{reducedMotion:'reduce'}));

test('axe accessibility checks pass with reading guide and course dialog',async()=>pageTest(async page=>{
  await loaded(page);
  await page.evaluate(axe.source);
  const options={runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}};
  await page.locator('.reading-guide summary').click();
  for(const state of ['page','dialog']){
    if(state==='dialog')await page.locator('.course-button').first().click();
    const result=await page.evaluate(options=>axe.run(document,options),options);
    assert.deepEqual(result.violations.map(v=>({id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target)})),[],state);
  }
}));

test('static demo shares production calculations and needs no API',async()=>pageTest(async page=>{
  let apiCalls=0;
  await page.route('**/api/stats',route=>{apiCalls++;return route.abort();});
  await page.goto(base+'/demo/');
  await page.locator('#selection').filter({hasText:'39 de 39'}).waitFor();
  assert.equal(apiCalls,0);
  await page.locator('#subject').selectOption('Redes de Datos I');
  assert.equal(await page.locator('#course-rows tr').count(),20);
  assert.equal(await page.locator('#export').count(),0);
}));

test('teaching areas follow filters and samples remain separate from recorded courses',async()=>pageTest(async page=>{
  await loaded(page);
  assert.equal(await page.locator('#areas .area').count(),3);
  assert.equal(await page.locator('.practice').count(),3);
  assert.match(await page.locator('#muestras').innerText(),/no consignas institucionales/);
  await page.locator('#subject').selectOption('Redes de Datos I');
  assert.equal(await page.locator('#areas .area').count(),1);
  assert.match(await page.locator('#areas').innerText(),/20 cursos/);
  assert.equal(await page.locator('#course-rows tr').count(),20);
  await page.locator('a[href="#muestras"]').click();
  await page.locator('a[href="#muestras"][aria-current="location"]').waitFor();
  await page.locator('.practice summary').first().focus();await page.keyboard.press('Enter');
  assert.match(await page.locator('.practice').first().innerText(),/192\.0\.2\.0\/24/);
}));

test('mobile accessibility checks include expanded original practice samples',async()=>pageTest(async page=>{
  await loaded(page);
  for(const summary of await page.locator('.practice summary').all())await summary.click();
  await page.evaluate(axe.source);
  const result=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}}));
  assert.deepEqual(result.violations.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)})),[]);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
},{viewport:{width:390,height:844}}));

test('failed results show B intersection and graduates have a separate panel',async()=>pageTest(async page=>{
  await loaded(page);
  const rows=await page.locator('#outcomes .result-row').allTextContents();
  assert.ok(rows.some(r=>r.includes('Desaprobado sin marca B')&&r.includes('103')));
  assert.ok(rows.some(r=>r.includes('Desaprobado con baja (B)')&&r.includes('179')));
  assert.ok(!rows.some(r=>r.includes('345')));
  const states=await page.locator('#student-states .state-metric strong').allTextContents();
  assert.deepEqual(states,['345','288','256']);
  await page.locator('#year').selectOption('2026');
  assert.equal(await page.locator('#student-states .state-metric').last().locator('strong').innerText(),'—');
  assert.match(await page.locator('#student-states').innerText(),/historial completo/);
}));
test('small cohorts hide administrative breakdowns without hiding enrollment counts',async()=>pageTest(async page=>{
  await loaded(page);
  const c=data.courses.find(c=>c.small_cohort&&data.courses.filter(x=>x.year===c.year&&x.subject===c.subject&&x.program===c.program).length===1);
  await page.locator('#year').selectOption(String(c.year));await page.locator('#subject').selectOption(c.subject);await page.locator('#program').selectOption(c.program);
  assert.match(await page.locator('#student-states').innerText(),/protegido/);
  assert.equal(await page.locator('#student-states .state-metric').count(),0);
  assert.equal(await page.locator('#metrics .metric').nth(1).locator('strong').innerText(),String(c.enrollments));
}));

test('returning visitors cannot reuse an unversioned module from an older schema',async()=>pageTest(async page=>{
  let staleRequested=false;const moduleURLs=[];
  page.on('request',r=>{if(new URL(r.url()).pathname==='/assets/data.mjs')moduleURLs.push(new URL(r.url()));});
  await page.route('**/assets/data.mjs',route=>{staleRequested=true;return route.fulfill({contentType:'application/javascript',body:'throw Error("old cached schema");'});});
  await loaded(page);
  assert.equal(staleRequested,false);
  assert.ok(moduleURLs.length>0&&moduleURLs.every(url=>url.searchParams.get('v')));
  assert.deepEqual(await page.locator('#student-states .state-metric strong').allTextContents(),['345','288','256']);
}));

test('header stays visible and anchors clear it on desktop and mobile',async t=>{
  for(const width of [390,1440])await t.test(String(width),async()=>pageTest(async page=>{
    await loaded(page);
    await page.evaluate(()=>scrollTo({top:1500,behavior:'instant'}));
    const header=await page.locator('.site-header').boundingBox();assert.ok(Math.abs(header.y)<1);
    for(const id of ['historial','encuestas','muestras','metodologia']){
      await page.locator(`.site-header a[href="#${id}"]`).click();
      await page.waitForFunction(id=>document.querySelector('.site-header nav a[aria-current="location"]')?.getAttribute('href')==='#'+id,id);
      await page.waitForFunction(id=>{
        const heading=document.getElementById(id).getBoundingClientRect();
        const header=document.querySelector('.site-header').getBoundingClientRect();
        return heading.top>=header.bottom-1&&heading.top<header.bottom+90;
      },id);
    }
    await page.locator('.site-header nav a[href="#main"]').click();
    assert.ok((await page.locator('.site-header').boundingBox()).y<1);
  },{viewport:{width,height:900},reducedMotion:'reduce'}));
});

test('anchor clearance follows header height when layout changes',async()=>pageTest(async page=>{
  await loaded(page);await page.setViewportSize({width:390,height:844});
  await page.waitForFunction(()=>Math.abs(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--header-height'))-document.querySelector('.site-header').getBoundingClientRect().height)<1);
  await page.locator('.site-header a[href="#historial"]').click();
  await page.waitForFunction(()=>document.getElementById('historial').getBoundingClientRect().top>=document.querySelector('.site-header').getBoundingClientRect().bottom);
}));

test('surveys load independently, preserve scales and filter by response year',async()=>pageTest(async page=>{
 await loaded(page);assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['258','102','104']);
 assert.equal(await page.locator('#survey-closing .survey-question').count(),5);
 await page.locator('#survey-year').selectOption('2024');assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['70','0','0']);
 assert.match(await page.locator('#survey-closing').innerText(),/No hay encuestas/);
 await page.locator('#subject').selectOption('Redes de Datos I');assert.equal(await page.locator('#course-rows tr').count(),20);
 assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['70','0','0']);
 await page.locator('#survey-year').selectOption('2026');assert.equal(await page.locator('.survey-instrument').count(),2);
 assert.match(await page.locator('#survey-presentation').innerText(),/selección múltiple/);
 assert.deepEqual(await page.locator('#survey-metrics strong').allTextContents(),['109','63','56']);
}));
test('survey error retries cleanly and does not prevent course loading',async()=>pageTest(async page=>{
 let fail=true;await page.route('**/api/surveys',route=>fail?route.fulfill({status:503,body:'{}'}):route.continue());
 await page.goto(base);await page.locator('#survey-error').waitFor();assert.equal(await page.locator('#course-rows tr').count(),39);
 fail=false;await page.locator('#survey-retry').click();await page.locator('#survey-status').filter({hasText:'464 respuestas'}).waitFor();
 assert.equal(await page.locator('#survey-year option').count(),4);assert.equal(await page.locator('#survey-coverage tr').count(),13);
}));
