"""Public contract and reproducible checks. No original records are needed here."""
from collections import Counter
from datetime import datetime
import re
import unicodedata

SCHEMA_VERSION = 3
COURSE_FIELDS = frozenset({
    'id', 'subject', 'original_subject', 'division', 'program', 'weekday', 'start', 'end', 'year',
    'semester', 'status', 'group', 'enrollments', 'small_cohort', 'classes',
    'cancelled', 'minutes', 'duration_recorded', 'duration_missing',
    'attendance_sum', 'attendance_count', 'outcomes', 'student_states', 'failed_withdrawals',
})
SENSITIVE = ('outcomes', 'attendance_sum', 'attendance_count', 'student_states', 'failed_withdrawals')
ROOT_FIELDS = frozenset({'schema_version', 'dataset_version', 'captured_at', 'owner',
    'source', 'privacy_min_cohort', 'courses', 'summary', 'warnings', 'methodology'})


SUBJECT_ALIASES = {'introduccion a redes', 'redes de datos', 'redes de datos i', 'teleinformatica'}


def canonical_subject(value):
    key = ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value)
                          if not unicodedata.combining(c)).casefold().split())
    return 'Redes de Datos I' if key in SUBJECT_ALIASES else value.strip()


def complement_is_safe(document):
    """Limited differencing guard, not a formal anonymisation guarantee."""
    courses, summary = document['courses'], document['summary']
    small = [c for c in courses if c['small_cohort']]
    if not small:
        return True
    if summary.get('protected'):
        return all(summary.get(k) is None for k in (*SENSITIVE, 'exams', 'graduates_unique'))
    return len(small) >= 2 and sum(c['enrollments'] for c in small) >= document['privacy_min_cohort']


def state_breakdown_valid(record):
    states=record['student_states'];failed=record['failed_withdrawals']
    return (isinstance(states,dict) and set(states)=={'B','E','other'}
        and all(type(n) is int and n>=0 for n in states.values())
        and sum(states.values())==record['enrollments']
        and type(failed) is int and 0<=failed<=min(states['B'],record['outcomes'].get('Desaprobado',0)))


def quality_report(document):
    """Publish validation results without adding breakdowns of protected results."""
    cs, s = document['courses'], document['summary']
    groups = Counter(c['group'] for c in cs)
    visible = [c for c in cs if not c['small_cohort']]
    protected = s.get('protected', False)
    checks = {
        'root_allowlist': set(document) == ROOT_FIELDS,
        'schema_version': document.get('schema_version') == SCHEMA_VERSION,
        'dataset_version': bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}\.\d+', document.get('dataset_version', ''))),
        'course_allowlist': all(set(c) == COURSE_FIELDS for c in cs),
        'course_identifiers_unique': len({c['id'] for c in cs}) == len(cs),
        'course_count': s['courses'] == len(cs),
        'commission_count': s['commissions'] == len(groups),
        'subject_count': s['subjects'] == len({c['subject'] for c in cs}),
        'subject_aliases': all(c['subject'] == canonical_subject(c['original_subject']) for c in cs),
        'unique_student_bounds': 0 <= s['unique_students'] <= s['enrollments'],
        'enrollment_balance': sum(c['enrollments'] for c in cs) == s['enrollments'],
        'enrollment_counts_public': all(isinstance(c['enrollments'], int) and c['enrollments'] >= 0
            and c['small_cohort'] == (c['enrollments'] < document['privacy_min_cohort']) for c in cs),
        'small_cohort_suppression': all(
            all(c[k] is None for k in SENSITIVE) for c in cs if c['small_cohort']),
        'visible_cohort_threshold': all(c['enrollments'] >= document['privacy_min_cohort'] for c in visible),
        'outcomes_balance': all(sum(c['outcomes'].values()) == c['enrollments'] for c in visible)
            and (protected or sum(s['outcomes'].values()) == s['enrollments']),
        'attendance_bounds': all(0 <= c['attendance_count'] <= c['enrollments']
            and 0 <= c['attendance_sum'] <= 100*c['attendance_count'] for c in visible)
            and (protected or 0 <= s['attendance_count'] <= s['enrollments']
                 and 0 <= s['attendance_sum'] <= 100*s['attendance_count']),
        'duration_balance': all(c['duration_recorded']+c['duration_missing'] == c['classes']-c['cancelled'] for c in cs)
            and s['duration_recorded']+s['duration_missing'] == s['scheduled_classes']-s['cancelled_classes'],
        'duration_nonnegative': all(c[k] >= 0 for c in cs for k in
            ('classes','cancelled','minutes','duration_recorded','duration_missing')),
        'global_complement_guard': complement_is_safe(document),
        'student_states_and_failed_withdrawals': all(state_breakdown_valid(c) for c in visible) and (protected or state_breakdown_valid(s)),
        'graduates_unique_bounds': protected or (type(s['graduates_unique']) is int and 0<=s['graduates_unique']<=min(s['unique_students'],s['student_states']['E'])),
    }
    return {
        'report_version': 1, 'schema_version': document['schema_version'],
        'dataset_version': document['dataset_version'], 'captured_at': document['captured_at'],
        'status': 'passed' if all(checks.values()) else 'failed', 'checks': checks,
        'counts': {'courses': len(cs), 'coincident_commissions': len(groups),
                   'subjects': s['subjects'], 'original_subjects': len({c['original_subject'] for c in cs}), 'small_cohorts': sum(c['small_cohort'] for c in cs),
                   'coincident_groups_with_multiple_records': sum(n > 1 for n in groups.values())},
        'duration_coverage': {k: s[k] for k in ('scheduled_classes', 'cancelled_classes',
                                               'duration_recorded', 'duration_missing', 'minutes')},
        'limitations': [
            'Coincidencia de comisión no implica duplicación errónea de una inscripción.',
            'No se reconstruyen duraciones faltantes ni se infieren causas pedagógicas.',
            'La regla del complemento limita inferencias simples; no acredita anonimización formal.',
            'Las versiones públicas anteriores pueden conservar información ya publicada.',
        ],
    }


def validate_public(document):
    datetime.fromisoformat(document['captured_at'])
    report = quality_report(document)
    if report['status'] != 'passed':
        raise ValueError('Public contract failed: '+', '.join(k for k, v in report['checks'].items() if not v))
    return report
