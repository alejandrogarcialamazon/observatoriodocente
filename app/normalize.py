"""Validate the captured portal DOM and emit an explicit public allowlist."""
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import re

MIN_COHORT = 10

def rows(panel):
    return [r for t in panel['tables'] for r in t if r and r[0]['text'].strip().isdigit()]

def number(value):
    value = value.strip().replace('%', '').replace(',', '.')
    return float(value) if re.fullmatch(r'\d+(?:\.\d+)?', value) else None

def iso(value):
    return datetime.strptime(value, '%d/%m/%y').date().isoformat()

def build(history, details):
    hs, ds = history['courses'], details['courses']
    if len(hs) != 39 or len(ds) != 39:
        raise ValueError('Se requieren los 39 cursos del relevamiento inicial')
    index = {d['code']: d for d in ds}
    if len(index) != 39 or set(index) != {h['cells'][7] for h in hs}:
        raise ValueError('Los códigos del historial y los detalles no coinciden')
    courses, all_students, student_ids = [], [], set()
    unique_sessions = {}
    warnings = []
    for h in hs:
        day, start, end, subject, division, program, classroom, code, status = h['cells']
        d = index[code]
        students = rows(d['alumnos'])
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
            s = {'attendance':number(r[4]['text']), 'p1':number(r[5]['text']),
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
        n = len(students)
        attendance = [s['attendance'] for s in parsed_students if s['attendance'] is not None]
        # No identifiers, Classroom links, topics, comments or individual marks.
        courses.append({'id':code,'subject':subject,'division':division,'program':program,
            'weekday':day,'start':iso(start),'end':iso(end),'year':int('20'+start[-2:]),
            'semester':1 if int(start[3:5])<7 else 2,'status':status,'group':group_id,
            'enrollments':n if n>=MIN_COHORT else None,'small_cohort':n<MIN_COHORT,
            'classes':len(classes),'cancelled':cancelled,'minutes':known_minutes,
            'duration_recorded':recorded,'duration_missing':missing,
            'attendance_sum':round(sum(attendance),2) if n>=MIN_COHORT else None,
            'attendance_count':len(attendance) if n>=MIN_COHORT else None,
            'outcomes':dict(outcomes) if n>=MIN_COHORT else None})
    outcomes = Counter(s['result'] for s in all_students)
    attendance = [s['attendance'] for s in all_students if s['attendance'] is not None]
    exams = {}
    for name in ('p1','p2','re'):
        values = [s[name] for s in all_students if s[name] is not None]
        exams[name] = {'count':len(values),'average':round(sum(values)/len(values),2) if values else None,
                       'bins':[sum(v==i for v in values) for i in range(11)]}
    scheduled = list(unique_sessions.values())
    public = {'schema_version':1,'captured_at':history['captured_at'],
        'owner':'Alejandro García Lamazon','source':'Portal Profesores ISTEA · Historial',
        'privacy_min_cohort':MIN_COHORT,'courses':courses,
        'summary':{'courses':len(courses),'commissions':len({c['group'] for c in courses}),
            'subjects':len({c['subject'] for c in courses}),
            'enrollments':len(all_students),'unique_students':len(student_ids),
            'outcomes':dict(outcomes),'attendance_sum':round(sum(attendance),2),
            'attendance_count':len(attendance),'exams':exams,
            'scheduled_classes':len(scheduled),'cancelled_classes':sum(s['cancelled'] for s in scheduled),
            'minutes':sum(s['minutes'] or 0 for s in scheduled if not s['cancelled']),
            'duration_recorded':sum(s['minutes'] is not None for s in scheduled if not s['cancelled']),
            'duration_missing':sum(s['minutes'] is None for s in scheduled if not s['cancelled'])},
        'warnings':sorted(set(warnings)),
        'methodology':[
            '39 registros administrativos. Las comisiones coincidentes se agrupan por materia, división, fechas y Classroom, sin publicar Classroom.',
            'Las inscripciones cuentan participaciones en cursos; estudiantes únicos deduplica el código institucional en todo el historial.',
            'Aprobado y Promocionado se suman para el porcentaje de aprobación. Regular se conserva como categoría propia; no equivale a desaprobación.',
            'Asistencia media ponderada por inscripción con porcentaje disponible. No se interpreta como asistencia a cada clase.',
            'Horas: suma de duración efectiva disponible, excluyendo cancelaciones y deduplicando fechas por comisión coincidente. Los datos faltantes no se estiman.',
            'Los resultados históricos reflejan el estado visible del portal al recolectar; no prueban aprobación de un examen final posterior.',
            'Resultados por curso ocultos en cohortes de menos de 10 inscripciones; los originales se conservan exclusivamente en el archivo privado.',
            'Las notas cero registradas se incluyen; las celdas vacías se excluyen de los promedios. No se asigna un significado adicional a cero.'
        ]}
    return public

if __name__ == '__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('--private',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    doc=build(json.loads((args.private/'historial.json').read_text()),json.loads((args.private/'detalles.json').read_text()))
    args.output.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'courses':doc['summary']['courses'],'commissions':doc['summary']['commissions'],
        'enrollments':doc['summary']['enrollments'],'unique_students':doc['summary']['unique_students'],
        'minutes':doc['summary']['minutes'],'duration_missing':doc['summary']['duration_missing']},ensure_ascii=False))
