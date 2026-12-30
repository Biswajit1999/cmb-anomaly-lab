"""A quadratic modulation score using inverse spectrum weighting."""
from direction_scan import (AMPS, OUT, ROOT, MapEstimator, gaussian_alm, transfer,
                            prepare, load_spectra, dl_to_cl, power_dipole, scores)
from cmb_lab.conditional import upper_threshold
import healpy as hp
import numpy as np
import json


def quadratic(est, sky, taper, filt):
    # Project the four input fields before applying the mask taper.
    fields = sky[est.mask, None] * est.design
    fields -= est.design @ (est.pinv @ fields)
    maps = np.zeros((4, len(sky)))
    maps[:, est.mask] = fields.T * taper[est.mask]
    filtered = np.array([hp.alm2map(hp.almxfl(hp.map2alm(y, lmax=64, iter=0), filt),
                                    est.nside, pol=False) for y in maps])
    return np.einsum('ip,jp,pk->kij', maps, filtered, est.vec, optimize=True)


def main():
    cfg = json.loads((ROOT/'config/conditional_analysis.json').read_text())
    measured, fraction = prepare(ROOT, cfg, json.loads((ROOT/'data/manifest.json').read_text())['smica'])
    est = MapEstimator(fraction >= cfg['mask_min_fraction'], cfg['correlation_lmax'], cfg['axis_nside'])
    _, tt = load_spectra(ROOT, cfg['input_lmax'])
    cl = np.zeros(129)
    cl[2:] = dl_to_cl(tt[:,0], tt[:,1])
    window = transfer(32,128,5.)
    # Smooth the mask and suppress the boundary before harmonic filtering.
    taper = np.clip(hp.smoothing(est.mask.astype(float), fwhm=np.deg2rad(10), lmax=95),0,1)**4
    filt = np.zeros(65)
    filt[12:] = 1/(cl*window**2)[12:65]
    def synth(alm):
        return hp.alm2map(hp.almxfl(alm,window),32,pol=False)
    def draw(rng):
        return synth(gaussian_alm(cl,rng))
    rng = np.random.default_rng(np.random.SeedSequence(cfg['seed']).spawn(4)[0])
    ref = np.array([power_dipole(est,draw(rng)) for _ in range(1024)])
    transform = np.linalg.inv(np.linalg.cholesky(np.cov(ref.T)))
    old = json.loads((OUT/'comparison.json').read_text())
    with np.load(OUT/'directions.npz') as z:
        lon, lat = z['lon'], z['lat']
    dirs = hp.ang2vec(lon,lat,lonlat=True)
    weights = np.column_stack([np.ones(480),(AMPS[:,None,None]*dirs).reshape(-1,3)])
    seeds = np.random.SeedSequence(917346).spawn(3)
    def null(seed, n):
        gen = np.random.default_rng(seed)
        return np.array([quadratic(est,draw(gen),taper,filt)[:,0,0] for _ in range(n)])
    train = null(seeds[0], 1024)
    center = train.mean(0)
    whiten = np.linalg.inv(np.linalg.cholesky(np.cov(train.T)))
    def distance(q):
        return np.linalg.norm((q-center) @ whiten.T,axis=-1)
    cal = distance(null(seeds[1],4096))
    cuts = np.r_[old['thresholds'],upper_threshold(cal)]
    obs = distance(quadratic(est,synth(measured),taper,filt)[:,0,0])
    print('Calibration complete',cuts,obs,flush=True)
    hits = np.empty((4096,10,48,3),bool)
    gen = np.random.default_rng(seeds[2])
    for k in range(len(hits)):
        sky = draw(gen)
        q = quadratic(est,sky,taper,filt)
        vectors = np.einsum('ni,kij,nj->nk',weights,q,weights,optimize=True)
        if k < 3:
            for i in [0,73,255,479]:
                direct = quadratic(est,sky*(est.x@weights[i]),taper,filt)[:,0,0]
                np.testing.assert_allclose(vectors[i],direct,rtol=1e-9,atol=1e-7)
        pair = scores(est,sky,weights,ref.mean(0),transform)
        hits[k] = (np.column_stack([pair,distance(vectors)]) > cuts).reshape(10,48,3)
    assert (hits[:,0]==hits[:,0,:1]).all()
    np.savez_compressed(OUT/'filtered.npz', hits=hits, lon=lon,lat=lat,amplitudes=AMPS,
                        thresholds=cuts, calibration=cal, observed=obs)
    print(hits.mean((0,2)))


if __name__ == '__main__':
    main()
