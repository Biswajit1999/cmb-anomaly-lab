"""Replay the published skies and compare two blind modulation searches."""
import json
from pathlib import Path

import healpy as hp
import matplotlib.pyplot as plt
import numpy as np

from analyze_maps import prepare
from cmb_lab.conditional import modulate_smoothed_sky, upper_threshold
from cmb_lab.data import load_spectra
from cmb_lab.map_statistics import MapEstimator, gaussian_alm, transfer
from cmb_lab.plots import BLUE, RED, save, style
from cmb_lab.statistics import dl_to_cl

ROOT = Path(__file__).resolve().parents[1]


def power_dipole(est, sky):
    """Fit intercept and Cartesian slopes to squared retained residuals."""
    y = est.project(sky)[est.mask]
    power = y**2
    return (est.pinv @ power)[1:] / power.mean()


def whitened_scores(reference, vectors):
    center = reference.mean(axis=0)
    chol = np.linalg.cholesky(np.cov(reference.T))
    return np.linalg.norm(np.linalg.solve(chol, (vectors-center).T), axis=0)


def run():
    cfg = json.loads((ROOT/'config/conditional_analysis.json').read_text())
    source = json.loads((ROOT/'data/manifest.json').read_text())['smica']
    alm, fraction = prepare(ROOT, cfg, source)
    est = MapEstimator(fraction >= cfg['mask_min_fraction'], cfg['correlation_lmax'], cfg['axis_nside'])
    _, tt = load_spectra(ROOT, cfg['input_lmax'])
    cl = np.zeros(cfg['input_lmax']+1)
    cl[2:] = dl_to_cl(tt[:, 0], tt[:, 1])
    window = transfer(cfg['nside'], cfg['input_lmax'], cfg['smoothing_fwhm_deg'])

    def sky(coefficients):
        return hp.alm2map(hp.almxfl(coefficients, window), cfg['nside'], pol=False)

    seeds = np.random.SeedSequence(cfg['seed']).spawn(4)
    rng = np.random.default_rng(seeds[0])
    old = ROOT/'results/conditional'
    baseline = np.loadtxt(old/'gaussian_statistics.csv', delimiter=',', skiprows=1)
    vectors = []
    for row in baseline:
        field = sky(gaussian_alm(cl, rng))
        if int(row[0]) % 256 == 0:
            np.testing.assert_allclose(est.evaluate(field)[0][3], row[-1], atol=1e-10)
        vectors.append(power_dipole(est, field))
    vectors = np.array(vectors)
    ref = vectors[baseline[:, 1] == 0]
    scores = whitened_scores(ref, vectors)
    null = np.column_stack((baseline[:, -1], scores))
    cal = null[baseline[:, 1] == 1]
    valid = null[baseline[:, 1] == 2]
    cuts = np.array([upper_threshold(x, cfg['alpha']) for x in cal.T])
    real = sky(alm)
    observed = np.array([est.evaluate(real)[0][3], whitened_scores(ref, power_dipole(est, real)[None])[0]])
    axis = hp.ang2vec(*cfg['injection_axis_lon_lat_deg'], lonlat=True)
    amps = cfg['injection_amplitudes']
    rng = np.random.default_rng(seeds[3])
    trials = np.loadtxt(old/'injection_trials.csv', delimiter=',', skiprows=1)
    paired = np.empty((len(trials), len(amps), 2))
    for i, row in enumerate(trials):
        field = sky(gaussian_alm(cl, rng))
        for j, a in enumerate(amps):
            test = modulate_smoothed_sky(field, est.vec, axis, a)
            paired[i, j] = est.evaluate(test)[0][3], whitened_scores(ref, power_dipole(est, test)[None])[0]
    np.testing.assert_allclose(paired[:, :, 0], trials[:, 1:1+len(amps)], rtol=1e-9, atol=1e-10)
    out = ROOT/'results/detectors'
    out.mkdir(exist_ok=True)
    np.savetxt(out/'null.csv', np.column_stack((baseline[:, :2], null)), delimiter=',',
               header='id,split,hemisphere,dipole', comments='', fmt=['%d','%d','%.15g','%.15g'])
    np.savetxt(out/'paired.csv', np.column_stack((np.repeat(np.arange(len(trials)), len(amps)),
               np.tile(amps, len(trials)), paired.reshape(-1, 2))), delimiter=',',
               header='id,A,hemisphere,dipole', comments='', fmt=['%d','%.2f','%.15g','%.15g'])
    report(out, amps, cal, valid, paired, cuts, observed, cfg['alpha'])


def report(out, amps, cal, valid, paired, cuts, observed, alpha):
    # Resample whole rows, retaining the paired detectors and all amplitudes.
    rng = np.random.default_rng(20261218)
    boot = []
    for _ in range(4000):
        sample = cal[rng.integers(len(cal), size=len(cal))]
        thresholds = [upper_threshold(x, alpha) for x in sample.T]
        rates = (paired[rng.integers(len(paired), size=len(paired))] > thresholds).mean(axis=0)
        boot.append(rates[:, 1] - rates[:, 0])
    bounds = np.quantile(boot, [.025, .975], axis=0)
    hits = paired > cuts
    rates = hits.mean(axis=0)
    delta = rates[:, 1]-rates[:, 0]
    rows = []
    for j, a in enumerate(amps):
        h, d = hits[:, j].T
        rows.append(dict(A=a, hemisphere=float(h.mean()), dipole=float(d.mean()),
                         dipole_only=int((d & ~h).sum()), hemisphere_only=int((h & ~d).sum()),
                         difference=float(delta[j]), interval=bounds[:, j].tolist()))
    result = dict(order=['hemisphere', 'dipole'], thresholds=cuts.tolist(),
                  validation_false_alarm=(valid > cuts).mean(axis=0).tolist(),
                  observed=observed.tolist(), upper_p=((1+(cal >= observed).sum(axis=0))/(1+len(cal))).tolist(),
                  rows=rows)
    (out/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
    style()
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6), layout='constrained')
    for k, (name, color) in enumerate(zip(['24 axes', 'Power dipole'], [BLUE, RED])):
        ax[0].plot(amps, rates[:, k]*100, 'o-', color=color, label=name)
    ax[0].axhline(alpha*100, ls=':', color='gray')
    ax[0].set(ylabel='Detections (%)', title='Blind searches')
    ax[0].legend()
    ax[1].axhline(0, color='gray', ls=':')
    ax[1].vlines(amps, *bounds*100, color=BLUE)
    ax[1].plot(amps, delta*100, 'o', color=BLUE)
    ax[1].set(ylabel='Difference (percentage points)', title='Power dipole minus 24 axes')
    for panel in ax:
        panel.set(xlabel='Injected amplitude A', xticks=amps)
    save(fig, out, 'comparison')


if __name__ == '__main__':
    run()
