import unittest
from pathlib import Path

import cv2
import numpy as np

from app.classifier import GROUPS, LungFindingClassifier, prediction


class DenseNetTest(unittest.TestCase):
    def test_thresholds_are_inclusive_before_rounding(self):
        for group in GROUPS:
            low, high = group["threshold"], group["critical_threshold"]
            for score, level in [(low - 1e-7, "below"), (low, "warning"),
                                 (high - 1e-7, "warning"), (high, "critical")]:
                with self.subTest(group=group["id"], score=score):
                    result = prediction(group, score)
                    self.assertEqual(result["level"], level)
                    self.assertEqual(result["flagged"], level != "below")
                    self.assertEqual(result["probability"], score)

    def test_invalid_crop(self):
        for data in (b"", b"invalid"):
            with self.assertRaises(ValueError):
                LungFindingClassifier.prepare_input(data)

    def test_onnx_reference_crop(self):
        weights = Path(__file__).resolve().parents[1] / "weights/densenet121_bce_best.onnx"
        model = LungFindingClassifier(weights)
        ok, png = cv2.imencode(".png", np.full((128, 320), 128, np.uint8))
        self.assertTrue(ok)
        result = model.predict(png.tobytes())
        self.assertEqual(result["model"], "densenet121_crop_bce")
        self.assertEqual(result["task"], "three_group_multi_label")
        groups = result["predictions"]
        self.assertEqual([p["id"] for p in groups], ["g1", "g2", "g3"])
        np.testing.assert_allclose(
            [p["probability"] for p in groups], [0.4689535, 0.5134916, 0.5106146], atol=1e-5
        )
