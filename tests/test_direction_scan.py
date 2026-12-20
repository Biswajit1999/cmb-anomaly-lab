import json
from pathlib import Path

import numpy as np
from scipy.stats import norm


def test_direction_archive():
    folder = Path(__file__).resolve().parents[1]/'results/detectors'
    with np.load(folder/'directions.npz') as data:
        h = data['hits']
        assert h.shape == (4096, 10, 48, 2)
        assert (h[:, 0] == h[:, 0, :1]).all()
        l, b = np.deg2rad([data['lon'], data['lat']])
        vec = np.array([np.cos(l)*np.cos(b), np.sin(l)*np.cos(b), np.sin(b)]).T
        np.testing.assert_allclose(vec.sum(0), 0, atol=1e-12)
        assert np.unique(vec.round(8), axis=0).shape[0] == 48
        assert np.allclose((vec @ vec.T).min(axis=1), -1)
    archive = json.loads((folder/'direction_summary.json').read_text())
    np.testing.assert_allclose(h.mean((0, 2)), archive['rates'])
    rows = np.loadtxt(folder/'direction_rates.csv', delimiter=',', skiprows=1)
    np.testing.assert_allclose(rows[:, 3:], h.mean(0).reshape(-1, 2))
    # Independent check of the paired, baseline-subtracted contrast.
    gap = h.astype(float)[:,:,:,1] - h[:,:,:,0]
    delta = (gap[:,1:] - gap[:,:1]).mean(axis=2)
    margin = norm.isf(.025/36)*delta.std(axis=0, ddof=1)/64
    np.testing.assert_allclose(delta.mean(0)-margin, np.array(archive['intervals'])[:,3,1])
