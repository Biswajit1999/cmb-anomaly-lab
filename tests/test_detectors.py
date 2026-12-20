"""Verify archived trial pairing and calibration without downloading FITS."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "results"
OUT = ROOT / "detectors"


def test_same_skies_and_detection_counts():
    trials = np.loadtxt(OUT/"paired.csv", delimiter=",", skiprows=1).reshape(1024, 5, 4)
    old = np.loadtxt(ROOT/"conditional/injection_trials.csv", delimiter=",", skiprows=1)
    result = json.loads((OUT/"comparison.json").read_text())
    for j, row in enumerate(result["rows"]):
        np.testing.assert_array_equal(trials[:, j, 0], old[:, 0])
        np.testing.assert_allclose(trials[:, j, 1], row["A"])
        np.testing.assert_allclose(trials[:, j, 2], old[:, j+1], atol=1e-10)
        h, d = (trials[:, j, 2:] > result["thresholds"]).T
        assert (h.mean(), d.mean()) == (row["hemisphere"], row["dipole"])
        assert (d & ~h).sum() == row["dipole_only"]
        assert (h & ~d).sum() == row["hemisphere_only"]
        assert d.mean()-h.mean() == row["difference"]


def test_independent_calibration():
    null = np.loadtxt(OUT/"null.csv", delimiter=",", skiprows=1)
    result = json.loads((OUT/"comparison.json").read_text())
    cal = null[null[:, 1] == 1, 2:]
    valid = null[null[:, 1] == 2, 2:]
    assert len(cal) == 4096 and len(valid) == 1024
    cuts = np.sort(cal, axis=0)[3892]
    np.testing.assert_allclose(cuts, result["thresholds"])
    np.testing.assert_allclose((valid > cuts).mean(axis=0), result["validation_false_alarm"])
    np.testing.assert_allclose((1+(cal >= result["observed"]).sum(axis=0))/4097, result["upper_p"])
