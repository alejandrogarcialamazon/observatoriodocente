// Shared, side-effect-free rules for the public UI and its tests.
const sum = (xs, key) => xs.reduce((n, x) => n + (x[key] ?? 0), 0);

export function validateDataset(d) {
  if (d?.schema_version !== 3 || !/^\d{4}-\d{2}-\d{2}\.\d+$/.test(d.dataset_version)
      || !Number.isFinite(Date.parse(d.captured_at)) || !Array.isArray(d.courses)
      || !d.courses.length || d.summary?.courses !== d.courses.length
      || d.privacy_min_cohort !== 10 || !Array.isArray(d.methodology)) {
    throw new Error('Unsupported public dataset');
  }
  const ids = new Set();
  for (const c of d.courses) {
    if (ids.has(c.id) || typeof c.small_cohort !== 'boolean'
        || !Number.isInteger(c.year) || ![1, 2].includes(c.semester)
        || ['id', 'subject', 'original_subject', 'program', 'division', 'weekday', 'start', 'end', 'status', 'group']
          .some(k => typeof c[k] !== 'string')
        || ['classes', 'cancelled', 'minutes', 'duration_recorded', 'duration_missing']
          .some(k => !Number.isFinite(c[k]) || c[k] < 0)) throw new Error('Invalid public course');
    ids.add(c.id);
    if (!Number.isInteger(c.enrollments) || c.enrollments < 0
        || c.small_cohort !== (c.enrollments < d.privacy_min_cohort)) throw new Error('Invalid enrollment count');
    if (c.small_cohort) {
      if (['outcomes', 'attendance_sum', 'attendance_count', 'student_states', 'failed_withdrawals'].some(k => c[k] !== null))
        throw new Error('Small cohort is not suppressed');
    } else if (!Number.isInteger(c.enrollments) || c.enrollments < d.privacy_min_cohort
        || !c.outcomes || Object.values(c.outcomes).reduce((a, b) => a + b, 0) !== c.enrollments
        || !Number.isFinite(c.attendance_sum) || !Number.isInteger(c.attendance_count)
        || c.attendance_count < 0 || c.attendance_count > c.enrollments
        || c.attendance_sum < 0 || c.attendance_sum > c.attendance_count * 100) {
      throw new Error('Invalid public aggregates');
    }
  }
  for(const c of d.courses)if(!c.small_cohort&&!stateBreakdownValid(c))throw new Error('Invalid state breakdown');
  const small = d.courses.filter(c => c.small_cohort);
  if (d.summary.protected) {
    if (['outcomes', 'attendance_sum', 'attendance_count', 'exams','student_states','failed_withdrawals','graduates_unique']
      .some(k => d.summary[k] !== null)) throw new Error('Global suppression mismatch');
  } else if (small.length && (small.length < 2
      || sum(small, 'enrollments') < d.privacy_min_cohort)) {
    throw new Error('Unsafe global complement');
  }
  if(!d.summary.protected&&(!stateBreakdownValid(d.summary)||!Number.isInteger(d.summary.graduates_unique)||d.summary.graduates_unique<0||d.summary.graduates_unique>Math.min(d.summary.unique_students,d.summary.student_states.E)))throw new Error('Invalid global status aggregates');
  if (sum(d.courses, 'enrollments') !== d.summary.enrollments) throw new Error('Enrollment totals mismatch');
  return d;
}

export function filterCourses(data, filters) {
  return data.courses.filter(c => (!filters.year || c.year === Number(filters.year))
    && (!filters.subject || c.subject === filters.subject)
    && (!filters.program || c.program === filters.program));
}

export function summarize(data, xs) {
  if (xs.length === data.courses.length) return data.summary;
  const grouped = [...new Map(xs.map(c => [c.group, c])).values()];
  const protectedSelection = xs.some(c => c.small_cohort);
  const outcomes = {};
  if (!protectedSelection) for (const c of xs) {
    for (const [k, v] of Object.entries(c.outcomes)) outcomes[k] = (outcomes[k] || 0) + v;
  }
  return {courses: xs.length, commissions: grouped.length, protected: protectedSelection,
    enrollments: sum(xs, 'enrollments'),
    outcomes: protectedSelection ? null : outcomes,
    failed_withdrawals:protectedSelection?null:sum(xs,'failed_withdrawals'),
    student_states:protectedSelection?null:Object.fromEntries(['B','E','other'].map(key=>[key,xs.reduce((n,c)=>n+c.student_states[key],0)])),
    graduates_unique:null,
    attendance_sum: protectedSelection ? null : sum(xs, 'attendance_sum'),
    attendance_count: protectedSelection ? null : sum(xs, 'attendance_count'),
    minutes: sum(grouped, 'minutes'), duration_recorded: sum(grouped, 'duration_recorded'),
    duration_missing: sum(grouped, 'duration_missing')};
}

export function hoursLabel(summary, format) {
  return !summary.duration_recorded && summary.duration_missing ? '—' : format(summary.minutes / 60);
}

// Editorial classification: each course belongs to exactly one area.
export function groupAreas(courses){
  const mapping={'Redes de Datos I':'Redes y telecomunicaciones','Redes de Datos II':'Redes y telecomunicaciones',
    'Sistemas Operativos I':'Sistemas operativos','Diagnóstico y Solución de Incidentes':'Diagnóstico y operación'};
  const groups=new Map();
  for(const c of courses){
    const name=mapping[c.subject]||'Otras áreas';
    if(!groups.has(name))groups.set(name,{name,courses:0,enrollments:0,subjects:[]});
    const area=groups.get(name);area.courses++;area.enrollments+=c.enrollments;
    if(!area.subjects.includes(c.subject))area.subjects.push(c.subject);
  }
  return [...groups.values()].sort((a,b)=>b.courses-a.courses);
}

function stateBreakdownValid(s){
  const states=s.student_states;
  return states&&Object.keys(states).sort().join(',')==='B,E,other'
    &&Object.values(states).every(n=>Number.isInteger(n)&&n>=0)
    &&Object.values(states).reduce((a,b)=>a+b,0)===s.enrollments
    &&Number.isInteger(s.failed_withdrawals)&&s.failed_withdrawals>=0
    &&s.failed_withdrawals<=Math.min(states.B,s.outcomes?.Desaprobado||0);
}
export function resultCategories(s){
  if(!s.outcomes||s.failed_withdrawals==null)return null;
  const o=s.outcomes;
  const categories=[['Aprobado / promocionado',(o.Aprobado||0)+(o.Promocionado||0),'approved'],
    ['Desaprobado sin marca B',(o.Desaprobado||0)-s.failed_withdrawals,'failed'],
    ['Desaprobado con baja (B)',s.failed_withdrawals,'withdrawn'],['Regular',o.Regular||0,'regular']];
  const other=s.enrollments-categories.reduce((n,c)=>n+c[1],0);
  if(other)categories.push(['Otros resultados',other,'other']);
  return categories;
}
