"""MIT. Evidence projection tests only; no simulator, provider or model execution."""
import math
import unittest
from unittest.mock import patch
import build_data as b

class Tests(unittest.TestCase):
    def test_v1_preserves_failed_gate_and_exact_pairs(self):
        e=b.experiment(1)
        self.assertEqual(e['status'],'rejected')
        self.assertFalse(e['verdict']['passed'])
        self.assertEqual(e['comparison']['requiredMeanGainSeconds'],5)
        self.assertLess(e['comparison']['baselineHeadroomSeconds'],5)
        self.assertTrue(math.isclose(e['comparison']['gainSeconds'],2.2333333333333485))
        self.assertEqual(len([p for p in e['pairs'] if p['split']=='heldout']),3)
        self.assertEqual(e['resources']['observedCompletedTicks'],167112)
        self.assertIsNone(e['resources']['measuredTotalCostUsd'])
        self.assertTrue(all(len(x['sha256'])==64 for x in e['sources']))

    def test_missing_final_review_stays_pending_even_if_results_exist(self):
        original=b.Path.is_file
        def exists(path):
            if str(path).endswith('improvement_v2/INDEPENDENT_REVIEW.json'):
                return False
            return original(path)
        with patch.object(b.Path,'is_file',exists):
            e=b.experiment(2)
        self.assertEqual(e['status'],'pending')
        for key in ['comparison','verdict','resources','frozenPolicy']:
            self.assertIsNone(e[key])
        self.assertEqual(e['pairs'],[])

    def test_changed_source_pin_refuses_projection(self):
        original=b.digest
        with patch.object(b,'digest',side_effect=lambda path:'0'*64 if path.name=='world.mjs' else original(path)):
            with self.assertRaisesRegex(ValueError,'Core source pin changed'):
                b.experiment(1)

    def test_v2_final_does_not_imply_alternatives_were_tested_on_final_cases(self):
        e=b.experiment(2)
        self.assertEqual(e['status'],'rejected')
        self.assertEqual(e['frozenPolicy'],{'id':'baseline','parameters':None})
        self.assertEqual(e['finalCandidateLabel'],'Frozen baseline')
        self.assertEqual(e['comparison']['gainSeconds'],0)
        self.assertEqual(e['comparison']['requiredMeanGainSeconds'],1)
        self.assertTrue(all(row['readyMeanSeconds']==600 for row in e['development']))
        final=[p for p in e['pairs'] if p['split']=='final']
        self.assertEqual(len(final),3)
        self.assertTrue(all(p['candidateLabel']=='Frozen baseline' and p['candidate']==p['baseline'] for p in final))
        self.assertEqual(e['resources']['observedCompletedTicks'],109152)

if __name__=='__main__':
    unittest.main(verbosity=2)
