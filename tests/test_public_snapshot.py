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
        for c in small:
            for field in ['enrollments','outcomes','attendance_sum','attendance_count']:
                self.assertIsNone(c[field])

    def test_public_course_fields_are_an_allowlist(self):
        allowed={'id','subject','division','program','weekday','start','end','year','semester','status',
            'group','enrollments','small_cohort','classes','cancelled','minutes','duration_recorded',
            'duration_missing','attendance_sum','attendance_count','outcomes'}
        for c in self.document['courses']:self.assertEqual(set(c),allowed)
        text=json.dumps(self.document,ensure_ascii=False)
        self.assertNotIn('@istea.',text)
        self.assertNotIn('classroom.google.com',text)

    def test_proposal_uses_the_same_public_snapshot(self):
        script=(ROOT/'proposal/assets/data.js').read_text()
        self.assertTrue(script.startswith('window.ISTEA_SNAPSHOT = '))
        data=json.loads(script.removeprefix('window.ISTEA_SNAPSHOT = ').strip().removesuffix(';'))
        self.assertEqual(data,self.document)

if __name__=='__main__':unittest.main()
