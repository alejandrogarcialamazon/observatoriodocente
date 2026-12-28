"""Synthetic institutional-shaped fixtures; no captured personal records."""
from copy import deepcopy
import unittest
from app.normalize import build
from app.public_data import validate_public


def cell(text):
    return {'text': str(text)}


def fixture(sizes=(10, 10), shared=False):
    history = {'captured_at': '2026-12-26T12:00:00-03:00', 'courses': []}
    details = {'courses': []}
    for i, size in enumerate(sizes):
        code = f'synthetic-course-{i}'
        history['courses'].append({'cells': ['lunes', '02/03/26', '30/06/26',
            'Materia sintética', 'A' if shared else str(i), f'Plan {i}',
            'synthetic-classroom' if shared else f'synthetic-room-{i}', code, 'Finalizado']})
        students = [[cell(value) for value in [n+1, '', 'Persona sintética',
            'persona@example.invalid', 0 if n == 0 else 100, 0, '', '',
            'Regular' if n == 0 else 'Aprobado']] for n in range(size)]
        details['courses'].append({'code': code,
            'alumnos': {'tables': [students], 'text': f'{size} alumno(s)'},
            'clases': {'tables': [[[cell('Número'), cell('Fecha'), cell('Duración efectiva')],
                [cell(1), cell('02/03/26'), cell('01:30')],
                [cell(2), cell('09/03/26'), cell('02:00')],
                [cell(3), cell('16/03/26'), cell('')]]]},
            'cancellation_marks': [{'number': str(n), 'checked': n == 2, 'unchecked': n != 2} for n in (1, 2, 3)]})
    return history, details


def normalize(history, details, expected=None):
    return build(history, details, dataset_version='2026-12-28.1',
                 expected_courses=len(history['courses']) if expected is None else expected)


class NormalizeTests(unittest.TestCase):
    def test_zero_grades_and_attendance_are_not_missing(self):
        d = normalize(*fixture())
        self.assertEqual(d['summary']['attendance_count'], 20)
        self.assertEqual(d['summary']['attendance_sum'], 1800)
        self.assertEqual(d['summary']['exams']['p1']['count'], 20)
        self.assertEqual(d['summary']['exams']['p1']['average'], 0)
        self.assertEqual(d['summary']['exams']['p2']['count'], 0)
        self.assertIsNone(d['summary']['exams']['p2']['average'])
        self.assertEqual(d['summary']['outcomes']['Regular'], 2)

    def test_sessions_deduplicate_but_enrollments_do_not(self):
        d = normalize(*fixture(shared=True))
        self.assertEqual(d['summary']['commissions'], 1)
        self.assertEqual(d['summary']['enrollments'], 20)
        self.assertEqual(d['summary']['unique_students'], 10)
        self.assertEqual(d['summary']['minutes'], 90)
        self.assertEqual(d['summary']['cancelled_classes'], 1)
        self.assertEqual(d['summary']['duration_missing'], 1)

    def test_single_small_cohort_suppresses_global_sensitive_values(self):
        d = normalize(*fixture((10, 4)))
        self.assertTrue(d['summary']['protected'])
        self.assertEqual(d['summary']['enrollments'],14)
        self.assertEqual(d['courses'][1]['enrollments'],4)
        for k in ['outcomes', 'attendance_sum', 'attendance_count', 'exams', 'student_states','failed_withdrawals','graduates_unique']:
            self.assertIsNone(d['summary'][k])
        self.assertTrue(validate_public(d)['checks']['global_complement_guard'])

    def test_two_small_cohorts_below_threshold_still_suppress_global(self):
        self.assertTrue(normalize(*fixture((10, 4, 5)))['summary']['protected'])

    def test_safe_complement_does_not_publish_residual_counts(self):
        d = normalize(*fixture((10, 5, 5)))
        self.assertFalse(d['summary']['protected'])
        self.assertEqual(d['summary']['enrollments'], 20)
        for c in d['courses'][1:]:
            for k in ['attendance_count', 'attendance_sum', 'outcomes', 'student_states','failed_withdrawals']:
                self.assertIsNone(c[k])
        self.assertNotIn('residual', validate_public(d))

    def test_completeness_and_identity_must_reconcile(self):
        h, ds = fixture()
        for modify in ['missing', 'duplicate_code', 'mismatched_code', 'truncated_both']:
            with self.subTest(modify=modify):
                history, details = deepcopy(h), deepcopy(ds)
                if modify == 'missing': details['courses'].pop()
                if modify == 'duplicate_code': details['courses'][1]['code'] = details['courses'][0]['code']
                if modify == 'mismatched_code': details['courses'][0]['code'] = 'other'
                if modify == 'truncated_both': history['courses'].pop(); details['courses'].pop()
                with self.assertRaises(ValueError): normalize(history, details, expected=2)

    def test_future_history_is_not_fixed_at_39(self):
        d = normalize(*fixture((10,)*40))
        self.assertEqual(d['summary']['courses'], 40)
        self.assertTrue(d['methodology'][0].startswith('40 registros'))

    def test_duplicate_student_within_course_is_rejected(self):
        h, d = fixture()
        students = d['courses'][0]['alumnos']['tables'][0]
        students[1][0] = students[0][0]
        with self.assertRaises(ValueError): normalize(h, d)

    def test_invalid_attendance_and_cancellations_are_rejected(self):
        h, d = fixture()
        d['courses'][0]['alumnos']['tables'][0][0][4] = cell(101)
        with self.assertRaises(ValueError): normalize(h, d)
        h, d = fixture()
        d['courses'][0]['cancellation_marks'][0]['unchecked'] = False
        with self.assertRaises(ValueError): normalize(h, d)

    def test_subject_aliases_merge_statistics_without_merging_courses(self):
        from app.normalize import canonical_subject
        h, d = fixture((10,10,10,10))
        names=['Introducción a Redes','Redes de Datos','Redes de Datos I','Teleinformática']
        for course,name in zip(h['courses'],names): course['cells'][3]=name
        public=normalize(h,d)
        self.assertEqual(public['summary']['subjects'],1)
        self.assertEqual(public['summary']['courses'],4)
        self.assertEqual(public['summary']['enrollments'],40)
        self.assertEqual([c['original_subject'] for c in public['courses']],names)
        for name in ['INTRODUCCION A REDES','  Teleinformatica  ','redes de datos i']:
            self.assertEqual(canonical_subject(name),'Redes de Datos I')
        self.assertEqual(canonical_subject('Redes de Datos II'),'Redes de Datos II')

    def test_withdrawals_are_intersection_not_all_B_and_E_people_are_deduplicated(self):
        h,d=fixture()
        first=d['courses'][0]['alumnos']['tables'][0]
        for i in (0,1,2): first[i][1]=cell('B')
        first[1][8]=cell('Desaprobado')
        first[3][8]=cell('Desaprobado')
        for course in d['courses']:
            for i in (3,4): course['alumnos']['tables'][0][i][1]=cell('E')
        result=normalize(h,d);s=result['summary']
        self.assertEqual(s['student_states'],{'B':3,'E':4,'other':13})
        self.assertEqual(s['outcomes']['Desaprobado'],2)
        self.assertEqual(s['failed_withdrawals'],1)
        self.assertEqual(s['graduates_unique'],2)
        self.assertEqual(s['outcomes']['Aprobado'],16)
        self.assertEqual(s['outcomes']['Regular'],2)

    def test_status_breakdowns_and_unique_E_are_rejected_when_inconsistent(self):
        valid=normalize(*fixture())
        for field in ['states','withdrawals','graduates']:
            d=deepcopy(valid)
            if field=='states': d['summary']['student_states']['B']+=1
            if field=='withdrawals': d['summary']['failed_withdrawals']=99
            if field=='graduates': d['summary']['graduates_unique']=1
            with self.subTest(field=field),self.assertRaises(ValueError): validate_public(d)

    def test_quality_rejects_tampered_public_data(self):
        valid = normalize(*fixture())
        for field, value in [('enrollments', 999), ('attendance_count', 1000), ('duration_missing', 999), ('subject', 'Nombre sin correspondencia')]:
            d = deepcopy(valid)
            d['courses'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): validate_public(d)

    def test_unlisted_root_fields_do_not_become_public(self):
        d=normalize(*fixture())
        d['private_capture']={'synthetic':True}
        with self.assertRaises(ValueError): validate_public(d)


if __name__ == '__main__':
    unittest.main()
