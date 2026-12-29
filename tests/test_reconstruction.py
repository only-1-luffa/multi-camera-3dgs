import unittest
from pathlib import Path

import numpy as np

from reconstruction.affine import fit_to_rays, transform_gaussians
from reconstruction.temporal_rule import schedule
from reconstruction.verify_schedule import verify


class AffineTests(unittest.TestCase):
    def test_recovers_known_shared_affine(self):
        rng = np.random.default_rng(12)
        points = rng.normal(size=(100, 3))
        origins = rng.uniform(-2, 2, size=(100, 3))
        linear = np.array([[0.90, 0.01, 0.03], [0.02, 0.98, 0], [-0.02, 0.01, 1.02]])
        offset = np.array([-0.02, 0.01, 0.05])
        mapped = points @ linear.T + offset
        got_linear, got_offset = fit_to_rays(points, origins, mapped - origins, regularization=0)
        np.testing.assert_allclose(got_linear, linear, atol=1e-10)
        np.testing.assert_allclose(got_offset, offset, atol=1e-10)

    def test_covariance_mapping(self):
        centers, covariances = transform_gaussians([[1, 2, 3]], [np.eye(3)], np.diag([2, 3, 4]), [1, 0, 0])
        np.testing.assert_allclose(centers, [[3, 6, 12]])
        np.testing.assert_allclose(covariances[0], np.diag([4, 9, 16]))

    def test_degenerate_rays_are_rejected(self):
        points = np.ones((6, 3))
        with self.assertRaisesRegex(ValueError, "uniquely"):
            fit_to_rays(points, points, points)


class ScheduleTests(unittest.TestCase):
    def test_no_isolated_activation(self):
        weights, _ = schedule([3, 4, 3], [True, True, True], confirmation=2)
        self.assertEqual(weights, [0, 0, 0])

    def test_full_archive(self):
        path = Path(__file__).resolve().parents[1] / "data/group10_temporal_signals.csv"
        self.assertEqual(verify(path), {
            "frames": 1740,
            "framewise": {"active_frames": 1140, "switches": 198, "single_frame_pulses": 42},
            "temporal": {"active_frames": 891, "switches": 48, "single_frame_pulses": 0},
        })
