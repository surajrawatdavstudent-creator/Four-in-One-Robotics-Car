import unittest
import numpy as np
from drivetrace import simulate, fit, balanced, score, LABELS, UNKNOWN, CHANNELS, COMMAND, TIME

class DriveTraceTests(unittest.TestCase):
    def test_reproducible(self):
        a=simulate(LABELS,9); b=simulate(LABELS,9)
        for k in a.features: np.testing.assert_array_equal(a.features[k],b.features[k])
    def test_different_seed(self):
        a=simulate(LABELS,9); b=simulate(LABELS,10)
        self.assertFalse(np.array_equal(a.features["current"],b.features["current"]))
    def test_identical_controller_command(self):
        a=simulate(LABELS,7,record=True)
        self.assertEqual(a.traces["rpm"].shape,(len(COMMAND),len(LABELS)))
        self.assertEqual(float(COMMAND.max()),.85)
    def test_zero_speed_jam(self):
        a=simulate(["shaft_jam"],13,noise=0,record=True)
        self.assertTrue(np.all(a.traces["rpm"]==0))
        self.assertGreater(a.features["current"][0,-1],0.05)
    def test_open_zero_current(self):
        a=simulate(["open_load"],8,noise=0,record=True)
        self.assertTrue(np.all(a.traces["current"]==0))
        self.assertTrue(np.all(a.traces["rpm"]==0))
        self.assertGreater(a.features["output"][0,-1],0.5)
    def test_disabled_output(self):
        a=simulate(["enable_loss"],8,noise=0,record=True)
        self.assertTrue(np.all(a.traces["output"]==0))
    def test_positive_healthy_rotation(self):
        a=simulate(["healthy"]*20,42,noise=0)
        self.assertGreater(float(a.features["rpm"][:,-1].mean()),500)
    def test_missing_fault_labels(self):
        with self.assertRaises(ValueError): simulate(["invented_fault"],1)
    def test_classifier_shapes_and_coverage(self):
        tr=simulate(balanced(LABELS,25),10); c=simulate(balanced(LABELS,20),20); t=simulate(balanced(LABELS,25),30)
        model=fit(tr,c,CHANNELS["all_measurements"]); p,dist,margin=model.predict(t)
        self.assertEqual(p.shape,t.labels.shape)
        self.assertTrue(np.isfinite(dist).all())
        self.assertTrue((margin>=0).all())
        self.assertGreater(score(t.labels,p)["known_accuracy"],.40)
    def test_no_fault_labels_used_at_inference(self):
        tr=simulate(balanced(LABELS,25),9); c=simulate(balanced(LABELS,20),19); t=simulate(LABELS,29)
        model=fit(tr,c,CHANNELS["all_measurements"]); p,*_=model.predict(t)
        t.labels[:]="healthy"
        q,*_=model.predict(t)
        np.testing.assert_array_equal(p,q)
    def test_uncertainty_not_counted_correct(self):
        s=score(["healthy","weak_supply","open_and_enable"],["healthy","uncertain","uncertain"])
        self.assertEqual(s["known_accuracy"],.5)
        self.assertEqual(s["known_coverage"],.5)
        self.assertEqual(s["unknown_rejection"],1.)

if __name__=="__main__": unittest.main()
