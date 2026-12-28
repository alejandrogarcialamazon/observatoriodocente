import {test} from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
import {validateSurveys,summarizeSurveys} from '../app/static/surveys.mjs';
const data=JSON.parse(readFileSync(new URL('../data/survey-snapshot.json',import.meta.url)));
test('survey counts remain separate from enrollments and years use response dates',()=>{
 validateSurveys(data);assert.deepEqual(summarizeSurveys(data).counts,{presentation:258,closing:102,redhat:104});assert.deepEqual(summarizeSurveys(data,2024).counts,{presentation:70,closing:0,redhat:0});assert.deepEqual(summarizeSurveys(data,2030).counts,{presentation:0,closing:0,redhat:0});
});
test('different scales stay separate and multiselect denominators count respondents',()=>{
 const s=summarizeSurveys(data,2026);const old=s.questions.get('levels-v1|networking'),recent=s.questions.get('levels-v2|networking');assert.equal(old.base,57);assert.equal(recent.base,52);assert.ok(recent.options.reduce((n,o)=>n+o.count,0)>recent.base);
});
test('hidden cells stay null, invalid counts and incompatible versions fail closed',()=>{
 const d=structuredClone(data);const g=d.groups[0];for(const q of g.questions){q.published=false;for(const o of q.options)o.count=null;}for(const t of g.topics)t.count=null;
 // All years of the instrument must be protected when one is hidden.
 for(const other of d.groups.filter(x=>x.instrument===g.instrument)){for(const q of other.questions){q.published=false;q.options.forEach(o=>o.count=null);}other.topics.forEach(t=>t.count=null);}
 validateSurveys(d);assert.equal(summarizeSurveys(d).questions.get('closing-v1|support').options[0].count,null);
 const invalid=structuredClone(data);invalid.groups[0].questions[0].options[0].count=999;assert.throws(()=>validateSurveys(invalid));invalid.schema_version=9;assert.throws(()=>validateSurveys(invalid));
});
