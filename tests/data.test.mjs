import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateDataset, filterCourses, summarize, hoursLabel} from '../app/static/data.mjs';

const data = JSON.parse(readFileSync(new URL('../data/public-snapshot.json', import.meta.url)));
const visible = data.courses.filter(c => !c.small_cohort);
const small = data.courses.filter(c => c.small_cohort);

test('full and filtered enrollment counts use all selected courses', () => {
  assert.equal(validateDataset(data), data);
  assert.equal(summarize(data, data.courses).enrollments, 990);
  const xs = visible.slice(0, 2);
  assert.equal(summarize(data, xs).enrollments, xs.reduce((n, c) => n + c.enrollments, 0));
  assert.deepEqual(filterCourses(data, {year: 2026}), data.courses.filter(c => c.year === 2026));
});

test('small and mixed selections publish counts but suppress results and attendance', () => {
  for (const courses of [[small[0]], [visible[0], small[0]]]) {
    const s = summarize(data, courses);
    assert.equal(s.protected, true);
    assert.equal(s.enrollments, courses.reduce((n, c) => n + c.enrollments, 0));
    for (const k of ['outcomes', 'attendance_sum', 'attendance_count']) assert.equal(s[k], null);
  }
});

test('canonical network subject combines all four source labels without losing rows', () => {
  const sources = new Set(['Introducción a Redes', 'Redes de Datos', 'Redes de Datos I', 'Teleinformática']);
  const expected = data.courses.filter(c => sources.has(c.original_subject));
  const actual = filterCourses(data, {subject: 'Redes de Datos I'});
  assert.deepEqual(actual, expected);
  assert.equal(new Set(data.courses.map(c => c.subject)).size, 4);
});

test('coincident courses deduplicate durations, not courses or enrollments', () => {
  const group = data.courses.find(c => data.courses.filter(x => x.group === c.group).length > 1).group;
  const courses = data.courses.filter(c => c.group === group);
  const s = summarize(data, courses);
  assert.equal(s.commissions, 1); assert.equal(s.courses, courses.length);
  assert.equal(s.minutes, courses[0].minutes);
  assert.equal(s.enrollments, courses.reduce((n, c) => n + c.enrollments, 0));
});

test('unknown duration is not zero; recorded zero and empty selection are honest zeros', () => {
  assert.equal(hoursLabel({minutes: 0, duration_recorded: 0, duration_missing: 16}, String), '—');
  assert.equal(hoursLabel({minutes: 0, duration_recorded: 1, duration_missing: 0}, String), '0');
  assert.equal(summarize(data, []).enrollments, 0);
});

test('unsupported schemas, hidden-result leaks and mismatched enrollment totals fail closed', () => {
  const old = structuredClone(data); old.schema_version = 1;
  assert.throws(() => validateDataset(old));
  const leak = structuredClone(data); leak.courses.find(c => c.small_cohort).attendance_sum = 50;
  assert.throws(() => validateDataset(leak));
  const mismatch = structuredClone(data); mismatch.courses[0].enrollments++;
  assert.throws(() => validateDataset(mismatch));
});

test('editorial areas count each course once and preserve enrollment totals',async()=>{
  const {groupAreas}=await import('../app/static/data.mjs');
  const areas=groupAreas(data.courses);
  assert.equal(areas.length,3);
  assert.equal(areas.reduce((n,a)=>n+a.courses,0),39);
  assert.equal(areas.reduce((n,a)=>n+a.enrollments,0),990);
  assert.equal(areas.find(a=>a.name==='Redes y telecomunicaciones').courses,27);
  assert.deepEqual(groupAreas([]),[]);
});

test('new subjects enter an explicit other area rather than a guessed competency',async()=>{
  const {groupAreas}=await import('../app/static/data.mjs');
  const areas=groupAreas([{...data.courses[0],subject:'Materia nueva'}]);
  assert.equal(areas[0].name,'Otras áreas');assert.equal(areas[0].courses,1);
});
