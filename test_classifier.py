import unittest
from classifier import predict, THRESHOLD
from classifier_data import TEST, training_set, SERVICE_OF, PHRASES
import evaluate_ai

class ClassifierTests(unittest.TestCase):
    def test_no_test_text_in_training(self):
        train = {t.lower().strip() for t in training_set()[0]}
        self.assertFalse([t for t, _ in TEST if t.lower().strip() in train])

    def test_all_types_trained_and_tested(self):
        labels = set(training_set()[1])
        self.assertEqual(labels, set(SERVICE_OF))
        self.assertEqual({k for _, k in TEST}, labels)

    def test_reproducible_training_data(self):
        self.assertEqual(training_set(), training_set())

    def test_clear_reports(self):
        self.assertEqual(predict('Large pothole on Oak Street')['kind'], 'Pothole')
        self.assertEqual(predict('The traffic light is completely dark')['service'], 'Traffic infrastructure')
        self.assertEqual(predict('No water coming from any tap')['service'], 'Water services')

    def test_output_shape(self):
        p = predict('Big pothole near the school')
        self.assertTrue(0 <= p['confidence'] <= 1)
        self.assertEqual(len(p['alternatives']), 3)
        self.assertIn('pothole', p['evidence'])
        self.assertEqual(p['review'], p['confidence'] < THRESHOLD or p['conflict'])

    def test_unrelated_text_goes_to_review(self):
        self.assertTrue(predict('hello how are you')['review'])

    def test_citizen_category_limits_answer(self):
        p = predict('It is dark out here', 'Traffic infrastructure')
        self.assertEqual(p['service'], 'Traffic infrastructure')

    def test_category_conflict_flagged(self):
        p = predict('Huge pothole in the road, my tire popped', 'Water services')
        self.assertEqual(p['service'], 'Water services'); self.assertTrue(p['review']); self.assertTrue(p['conflict'])

    def test_evaluation_runs(self):
        r = evaluate_ai.run()
        self.assertEqual(r['test_examples'], len(TEST))
        for method in r['all_test_cases'].values():
            self.assertEqual(method['cases'], len(TEST))
            self.assertTrue(0 <= method['kind_accuracy'] <= 1)
