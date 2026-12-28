from pathlib import Path
import json,unittest

ROOT=Path(__file__).resolve().parents[1]

class PublicSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document=json.loads((ROOT/'data/public-snapshot.json').read_text())

    def test_snapshot_reconciles(self):
        d=self.document
        self.assertEqual(d['summary']['courses'],len(d['courses']))
        self.assertEqual(sum(d['summary']['outcomes'].values()),d['summary']['enrollments'])
        self.assertLessEqual(d['summary']['unique_students'],d['summary']['enrollments'])
        self.assertEqual(d['summary']['duration_recorded']+d['summary']['duration_missing'],
            d['summary']['scheduled_classes']-d['summary']['cancelled_classes'])

    def test_small_cohorts_have_no_results(self):
        small=[c for c in self.document['courses'] if c['small_cohort']]
        self.assertTrue(small)
        self.assertTrue(all(isinstance(c['enrollments'],int) and 0 <= c['enrollments'] < 10 for c in small))
        for c in small:
            for field in ['outcomes','attendance_sum','attendance_count','student_states','failed_withdrawals']:
                self.assertIsNone(c[field])

    def test_public_totals_and_canonical_subjects(self):
        d=self.document
        self.assertEqual(d['summary']['subjects'],4)
        self.assertEqual(sum(c['enrollments'] for c in d['courses']),990)
        self.assertEqual(len({c['original_subject'] for c in d['courses']}),7)
        self.assertFalse({'Introducción a Redes','Redes de Datos','Teleinformática'} & {c['subject'] for c in d['courses']})

    def test_withdrawals_and_graduated_status_are_separate_dimensions(self):
        s=self.document['summary']
        self.assertEqual(s['outcomes']['Desaprobado'],282)
        self.assertEqual(s['failed_withdrawals'],179)
        self.assertEqual(s['outcomes']['Desaprobado']-s['failed_withdrawals'],103)
        self.assertEqual(s['student_states'],{'B':345,'E':288,'other':357})
        self.assertEqual(s['graduates_unique'],256)

    def test_public_course_fields_are_an_allowlist(self):
        allowed={'id','subject','original_subject','division','program','weekday','start','end','year','semester','status',
            'group','enrollments','small_cohort','classes','cancelled','minutes','duration_recorded',
            'duration_missing','attendance_sum','attendance_count','outcomes','student_states','failed_withdrawals'}
        for c in self.document['courses']:self.assertEqual(set(c),allowed)
        text=json.dumps(self.document,ensure_ascii=False)
        self.assertNotIn('@istea.',text)
        self.assertNotIn('classroom.google.com',text)

    def test_proposal_uses_the_same_public_snapshot(self):
        data=json.loads((ROOT/'proposal/assets/snapshot.json').read_text())
        self.assertEqual(data,self.document)

    def test_static_demo_has_no_separate_calculation_or_style_implementation(self):
        for name in ['app.js','data.mjs','style.css','release.json','istea-logo.svg','alejandro.png']:
            self.assertEqual((ROOT/'proposal/assets'/name).read_bytes(),(ROOT/'app/static'/name).read_bytes())

if __name__=='__main__':unittest.main()
