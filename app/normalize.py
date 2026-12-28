"""Validate the captured portal DOM and emit an explicit public allowlist."""
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import re
if __package__:
    from .public_data import SCHEMA_VERSION, validate_public, canonical_subject
else:
    from public_data import SCHEMA_VERSION, validate_public, canonical_subject

MIN_COHORT = 10

def rows(panel):
    return [r for t in panel['tables'] for r in t if r and r[0]['text'].strip().isdigit()]

def number(value):
    value = value.strip().replace('%', '').replace(',', '.')
    return float(value) if re.fullmatch(r'\d+(?:\.\d+)?', value) else None

def iso(value):
    return datetime.strptime(value, '%d/%m/%y').date().isoformat()

def build(history, details, *, dataset_version=None, expected_courses=None):
    hs, ds = history['courses'], details['courses']
    if not hs or len(hs) != len(ds):
        raise ValueError('El historial y los detalles deben estar completos y no vacíos')
    if not isinstance(expected_courses, int) or expected_courses <= 0 or len(hs) != expected_courses:
        raise ValueError('El recuento esperado del origen debe indicarse y coincidir con el historial')
    index = {d['code']: d for d in ds}
    if len(index) != len(ds) or len({h['cells'][7] for h in hs}) != len(hs) or set(index) != {h['cells'][7] for h in hs}:
        raise ValueError('Los códigos del historial y los detalles no coinciden')
    courses, all_students, student_ids, graduate_ids = [], [], set(), set()
    unique_sessions = {}
    warnings = []
    for h in hs:
        day, start, end, subject, division, program, classroom, code, status = h['cells']
        original_subject = subject
        subject = canonical_subject(subject)
        d = index[code]
        students = rows(d['alumnos'])
        if len({r[0]['text'].strip() for r in students}) != len(students):
            raise ValueError('Identificador de alumno repetido dentro del mismo curso')
        declared = re.findall(r'(\d+)\s+alumno\(s\)', d['alumnos']['text'])
        if declared != [str(len(students))] or any(len(r) != 9 for r in students):
            raise ValueError('Recuento de alumnos inconsistente en '+code)
        classes = rows(d['clases'])
        marks = {m['number']:m for m in d.get('cancellation_marks',[])}
        if len(marks) != len(classes) or any(m['checked'] == m['unchecked'] for m in marks.values()):
            raise ValueError('Cancelaciones incompletas en '+code)
        header = [c['text'] for c in d['clases']['tables'][0][0]]
        duration_index = header.index('Duración efectiva') if 'Duración efectiva' in header else None
        parsed_students = []
        for r in students:
            sid = r[0]['text'].strip()
            student_ids.add(sid)
            marker=r[1]['text'].strip().upper()
            state=marker if marker in {'B','E'} else 'other'
            if state=='E': graduate_ids.add(sid)
            s = {'state':state,'attendance':number(r[4]['text']), 'p1':number(r[5]['text']),
                 'p2':number(r[6]['text']), 're':number(r[7]['text']), 'result':r[8]['text'].strip()}
            if s['attendance'] is not None and not 0 <= s['attendance'] <= 100:
                raise ValueError('Asistencia inválida')
            if any(v is not None and not 0 <= v <= 10 for v in (s['p1'],s['p2'],s['re'])):
                raise ValueError('Nota fuera de rango')
            parsed_students.append(s)
        all_students.extend(parsed_students)
        # Shared schedule + classroom is evidence of a coincident commission,
        # not proof that enrollments or individual students are duplicates.
        group = '|'.join((subject, division, start, end, classroom))
        group_id = hashlib.sha256(group.encode()).hexdigest()[:12]
        cancelled, known_minutes, recorded, missing = 0, 0, 0, 0
        for r in classes:
            is_cancelled = marks[r[0]['text']]['checked']
            cancelled += is_cancelled
            value = r[duration_index]['text'] if duration_index is not None else ''
            minute = None
            if re.fullmatch(r'\d{2}:\d{2}', value):
                hour, minute_part = map(int,value.split(':'))
                if minute_part >= 60: raise ValueError('Duración inválida')
                minute = hour*60 + minute_part
            if not is_cancelled:
                if minute is None: missing += 1
                else: known_minutes += minute; recorded += 1
            session_key = (group_id,r[1]['text'])
            if session_key in unique_sessions:
                prev = unique_sessions[session_key]
                if prev['cancelled'] != is_cancelled:
                    warnings.append('Marcas de cancelación diferentes en comisión coincidente')
                if prev['minutes'] is not None and minute is not None and prev['minutes'] != minute:
                    warnings.append('Duraciones diferentes en comisión coincidente')
                if prev['minutes'] is None and minute is not None: prev['minutes'] = minute
            else: unique_sessions[session_key] = {'cancelled':is_cancelled,'minutes':minute}
        outcomes = Counter(s['result'] for s in parsed_students)
        states={key:sum(s['state']==key for s in parsed_students) for key in ('B','E','other')}
        failed_withdrawals=sum(s['result']=='Desaprobado' and s['state']=='B' for s in parsed_students)
        n = len(students)
        attendance = [s['attendance'] for s in parsed_students if s['attendance'] is not None]
        # No identifiers, Classroom links, topics, comments or individual marks.
        courses.append({'id':code,'subject':subject,'original_subject':original_subject,'division':division,'program':program,
            'weekday':day,'start':iso(start),'end':iso(end),'year':int('20'+start[-2:]),
            'semester':1 if int(start[3:5])<7 else 2,'status':status,'group':group_id,
            'enrollments':n,'small_cohort':n<MIN_COHORT,
            'classes':len(classes),'cancelled':cancelled,'minutes':known_minutes,
            'duration_recorded':recorded,'duration_missing':missing,
            'attendance_sum':round(sum(attendance),2) if n>=MIN_COHORT else None,
            'attendance_count':len(attendance) if n>=MIN_COHORT else None,
            'outcomes':dict(outcomes) if n>=MIN_COHORT else None,
            'student_states':states if n>=MIN_COHORT else None,
            'failed_withdrawals':failed_withdrawals if n>=MIN_COHORT else None})
    outcomes = Counter(s['result'] for s in all_students)
    attendance = [s['attendance'] for s in all_students if s['attendance'] is not None]
    exams = {}
    for name in ('p1','p2','re'):
        values = [s[name] for s in all_students if s[name] is not None]
        exams[name] = {'count':len(values),'average':round(sum(values)/len(values),2) if values else None,
                       'bins':[sum(v==i for v in values) for i in range(11)]}
    scheduled = list(unique_sessions.values())
    public = {'schema_version':SCHEMA_VERSION,
        'dataset_version':dataset_version or history['captured_at'][:10]+'.1',
        'captured_at':history['captured_at'],
        'owner':'Alejandro García Lamazon','source':'Portal Profesores ISTEA · Historial',
        'privacy_min_cohort':MIN_COHORT,'courses':courses,
        'summary':{'protected':False,'courses':len(courses),'commissions':len({c['group'] for c in courses}),
            'subjects':len({c['subject'] for c in courses}),
            'enrollments':len(all_students),'unique_students':len(student_ids),
            'student_states':{key:sum(s['state']==key for s in all_students) for key in ('B','E','other')},
            'failed_withdrawals':sum(s['result']=='Desaprobado' and s['state']=='B' for s in all_students),
            'graduates_unique':len(graduate_ids),
            'outcomes':dict(outcomes),'attendance_sum':round(sum(attendance),2),
            'attendance_count':len(attendance),'exams':exams,
            'scheduled_classes':len(scheduled),'cancelled_classes':sum(s['cancelled'] for s in scheduled),
            'minutes':sum(s['minutes'] or 0 for s in scheduled if not s['cancelled']),
            'duration_recorded':sum(s['minutes'] is not None for s in scheduled if not s['cancelled']),
            'duration_missing':sum(s['minutes'] is None for s in scheduled if not s['cancelled'])},
        'warnings':sorted(set(warnings)),
        'methodology':[
            f'{len(courses)} registros administrativos. Las comisiones coincidentes se agrupan por materia, división, fechas y Classroom, sin publicar Classroom.',
            'Las inscripciones cuentan participaciones en cursos; estudiantes únicos deduplica el código institucional en todo el historial.',
            'Aprobado y Promocionado se suman para el porcentaje de aprobación. Regular se conserva como categoría propia; no equivale a desaprobación.',
            'Asistencia media ponderada por inscripción con porcentaje disponible. No se interpreta como asistencia a cada clase.',
            'Horas: suma de duración efectiva disponible, excluyendo cancelaciones y deduplicando fechas por comisión coincidente. Los datos faltantes no se estiman.',
            'Los resultados históricos reflejan el estado visible del portal al recolectar; no prueban aprobación de un examen final posterior.',
            'Resultados y asistencia por curso ocultos en cohortes de menos de 10 inscripciones; los recuentos de inscripciones son públicos. Los originales individuales permanecen privados.',
            'Las notas cero registradas se incluyen; las celdas vacías se excluyen de los promedios. No se asigna un significado adicional a cero.'
        ]}
    small = [c for c in courses if c['small_cohort']]
    # Results/attendance in a global total minus visible courses must not expose
    # a single small cohort or a residual group below the same threshold. Counts
    # of enrollments remain public, as explicitly requested by the owner.
    residual = sum(c['enrollments'] for c in small)
    if small and (len(small) < 2 or residual < MIN_COHORT):
        public['summary']['protected'] = True
        for field in ('outcomes','attendance_sum','attendance_count','exams','student_states','failed_withdrawals','graduates_unique'):
            public['summary'][field] = None
    public['methodology'].append(
        'Los recuentos de inscripciones se publican completos, incluso en grupos pequeños. '
        'Los filtros que incluyen cohortes pequeñas ocultan resultados y asistencia. '
        'Los resultados y la asistencia globales solo se publican si su complemento reúne al menos dos cohortes '
        'y 10 inscripciones; esto no constituye anonimización formal.')
    public['methodology'].append('Introducción a Redes, Redes de Datos, Redes de Datos I y Teleinformática se agrupan como Redes de Datos I. Se conserva la denominación original de cada registro sin fusionar cursos ni inscripciones.')
    public['methodology'].append('La calificación y la marca administrativa son dimensiones distintas: Desaprobado con baja cuenta solo la intersección Desaprobado y B. No se restan todas las marcas B ni se infiere cuándo ocurrió la baja o su causa.')
    public['methodology'].append('E identifica la marca de egreso visible en la captura. Se cuentan inscripciones con E y, solo en el historial completo, personas únicas con al menos un registro E. No fecha el egreso ni lo atribuye a esta materia; en filtros no se suman personas únicas.')
    validate_public(public)
    return public

if __name__ == '__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('--private',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--dataset-version',required=True,help='YYYY-MM-DD.revision; increment for each published dataset')
    p.add_argument('--expected-courses',type=int,required=True,help='Independently verified count in source history')
    args=p.parse_args()
    doc=build(json.loads((args.private/'historial.json').read_text()),json.loads((args.private/'detalles.json').read_text()),dataset_version=args.dataset_version,expected_courses=args.expected_courses)
    args.output.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'courses':doc['summary']['courses'],'commissions':doc['summary']['commissions'],
        'enrollments':doc['summary']['enrollments'],'unique_students':doc['summary']['unique_students'],
        'minutes':doc['summary']['minutes'],'duration_missing':doc['summary']['duration_missing']},ensure_ascii=False))
