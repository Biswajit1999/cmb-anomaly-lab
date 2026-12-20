"""Blind directional sensitivity on fresh Gaussian skies, with frozen detectors."""
import json
from pathlib import Path

import healpy as hp
import numpy as np
from scipy.spatial.transform import Rotation

from analyze_maps import prepare
from compare_detectors import power_dipole, whitened_scores
from cmb_lab.data import load_spectra
from cmb_lab.map_statistics import MapEstimator, gaussian_alm, transfer
from cmb_lab.statistics import dl_to_cl

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/detectors'
AMPS = np.array([0., .01, .02, .03, .05, .075, .10, .15, .20, .30])
N = 4096
SEED = 7481301


def scores(est, field, weights, center, transform):
    # Four projected maps span every dipole modulation of this sky.
    basis = field[est.mask, None] * est.design
    basis -= est.design @ (est.pinv @ basis)
    i, j = np.triu_indices(4)
    products = (basis[:, i] * basis[:, j])
    coeff = weights[:, i]*weights[:, j]*(1+(i != j))
    variances = []
    for side in (est.north, est.south):
        mean = side @ basis
        covariance = side @ products - mean[:, i]*mean[:, j]
        variances.append(coeff @ covariance.T)
    north, south = variances
    h = (abs(north-south)/(north+south)).max(axis=1)
    slopes = coeff @ (est.pinv[1:] @ products).T
    dipole = slopes / (coeff @ products.mean(axis=0))[:, None]
    d = np.linalg.norm((dipole-center) @ transform.T, axis=1)
    return np.column_stack([h, d])


def main():
    cfg = json.loads((ROOT/'config/conditional_analysis.json').read_text())
    _, fraction = prepare(ROOT, cfg, json.loads((ROOT/'data/manifest.json').read_text())['smica'])
    est = MapEstimator(fraction >= cfg['mask_min_fraction'], cfg['correlation_lmax'], cfg['axis_nside'])
    _, tt = load_spectra(ROOT, cfg['input_lmax'])
    cl = np.zeros(cfg['input_lmax']+1)
    cl[2:] = dl_to_cl(tt[:, 0], tt[:, 1])
    window = transfer(cfg['nside'], cfg['input_lmax'], cfg['smoothing_fwhm_deg'])

    def draw(rng):
        return hp.alm2map(hp.almxfl(gaussian_alm(cl, rng), window), cfg['nside'], pol=False)

    rng = np.random.default_rng(np.random.SeedSequence(cfg['seed']).spawn(4)[0])
    ref = np.array([power_dipole(est, draw(rng)) for _ in range(cfg['n_reference'])])
    transform = np.linalg.inv(np.linalg.cholesky(np.cov(ref.T)))
    center = ref.mean(axis=0)
    cuts = json.loads((OUT/'comparison.json').read_text())['thresholds']
    dirs = Rotation.from_rotvec([.31, -.47, .19]).apply(np.array(hp.pix2vec(2, np.arange(48))).T)
    modulation = (AMPS[:, None, None]*dirs).reshape(-1, 3)
    weights = np.column_stack([np.ones(len(modulation)), modulation])
    rng = np.random.default_rng(SEED)
    hits = np.empty((N, len(AMPS), len(dirs), 2), dtype=bool)
    for k in range(N):
        sky = draw(rng)
        pair = scores(est, sky, weights, center, transform)
        if k < 3:
            for idx in [0, 50, 188, 302, 479]:
                y = sky*(1+est.vec @ modulation[idx])
                exact = [est.evaluate(y)[0][3], whitened_scores(ref, power_dipole(est, y)[None])[0]]
                np.testing.assert_allclose(pair[idx], exact, rtol=1e-10, atol=1e-12)
        hits[k] = (pair > cuts).reshape(len(AMPS), len(dirs), 2)
    assert np.all(hits[:, :1] == hits[:, :1, :1])
    lon, lat = hp.vec2ang(dirs, lonlat=True)
    np.savez_compressed(OUT/'directions.npz', hits=hits, lon=lon, lat=lat, amplitudes=AMPS,
                        seed=SEED, thresholds=cuts)
    print(hits.mean(axis=(0, 2)))


if __name__ == '__main__':
    main()
