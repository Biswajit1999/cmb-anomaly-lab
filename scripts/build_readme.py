"""Render the research landing page from the executed numerical outputs."""
from pathlib import Path
import json

root=Path(__file__).resolve().parents[1]
r=json.loads((root/'results/baseline/results.json').read_text())
m=json.loads((root/'results/masked_sky/results.json').read_text())
p=json.loads((root/'results/primordial/results.json').read_text())
v=json.loads((root/'results/extension_validation.json').read_text())
c=json.loads((root/'results/conditional/results.json').read_text())
mb=m['variants']['baseline']
rows=[]
for key,label in [('cut_sky_s_half','Large-angle correlation, $S^W_{1/2}$'),('masked_variance','Masked temperature variance'),('pseudo_parity','Mask-dependent even/odd power'),('hemisphere_max_contrast','Maximum hemisphere contrast (24-axis search)')]:
    s=mb['statistics'][key]
    rows.append(f"| {label} | {s['observed']:.5g} | {s['p']:.5f} | {s['ci95'][0]:.5f}–{s['ci95'][1]:.5f} |")
map_table='\n'.join(rows)
text=r'''# Cosmic Microwave Background Analysis · CMB Anomaly Lab

### Planck data, large-angle anomalies, mathematical physics and reproducible Python

[![Numerical validation](https://github.com/Biswajit1999/cmb-anomaly-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/Biswajit1999/cmb-anomaly-lab/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![Research release](https://img.shields.io/badge/Research-v0.3.0-287f91.svg)](CITATION.cff)

**Author: [Biswajit Jana](https://github.com/Biswajit1999)** · Updated 9 November 2026 · Independent, open research

**[Project website](https://biswajit1999.github.io/cmb-anomaly-lab/)** · **[Open in Google Colab](https://colab.research.google.com/github/Biswajit1999/cmb-anomaly-lab/blob/main/notebooks/Planck_CMB_Research_Lab.ipynb)** · **[Read the executed notebook](https://biswajit1999.github.io/cmb-anomaly-lab/notebooks/Planck_CMB_Research_Lab.html)**

The [notebook](notebooks/Planck_CMB_Research_Lab.ipynb) contains 40 explanatory/code cells, including **19 code cells actually executed with real Planck data**, all with saved outputs and no errors. Execution took place in a local Python kernel; the notebook is compatible with Google Colab. [Execution audit](notebooks/execution_audit.json). The website belongs to this repository, independently of the author's portfolio.

**New advanced notebook:** [read 13 additional executed code cells](https://biswajit1999.github.io/cmb-anomaly-lab/notebooks/Planck_CMB_Advanced_Inference.html) · [open in Colab](https://colab.research.google.com/github/Biswajit1999/cmb-anomaly-lab/blob/main/notebooks/Planck_CMB_Advanced_Inference.ipynb) · [execution audit](notebooks/advanced_execution_audit.json). It runs the full conditional and injection analysis, with actual saved outputs from a local Python kernel.

Why does the oldest observable light contain so little correlation at large angular separations? Do low quadrupole power, odd/even imbalance and hemispherical differences tell us several things, or repeat information from the same few modes? Would suppressing primordial long-wavelength power actually improve the fit once the model search is counted?

This repository investigates these questions using **official Planck PR3 numerical measurements**, spherical harmonics, Gaussian sky simulations, explicit search calibration and **CAMB Boltzmann transfer calculations**. It provides a study path for students and inspectable methods, numerical outputs and limitations for researchers.

**Research status:** completed, reproducible exploratory study under specified idealized models. The results do not establish a new physical mechanism. This is independently authored software and analysis, not an official Planck analysis or an affiliated collaboration product. AI coding and drafting assistance is disclosed in [AUTHORS.md](AUTHORS.md).

![Blue-orange full-sky rendering of measured Planck SMICA temperature](results/maps/planck_fullsky.png)

*Measured component-separated temperature anisotropy, ESA / Planck Collaboration; distributed by NASA/IPAC IRSA. Our blue-orange rendering shows temperature deviations, not individual galaxies. This is an unmasked display; the [confidence-masked companion](results/maps/planck_blue_orange_masked.png) shows excluded regions. Display pixel averaging is separate from the quantitative map estimator.*

## Start here

| Your purpose | Read or run |
|---|---|
| Learn what the CMB image measures | [Physical introduction](#what-the-cmb-image-measures) and [study path](#a-study-path-through-the-project) |
| Read the scientific work | **[Illustrated research PDF](reports/cmb-anomaly-lab.pdf)** · [same report in Markdown](reports/research-report.md) |
| Inspect equations and assumptions | [Spectral methods](docs/methods.md) · [map estimators and closure](docs/map-methods.md) · [primordial transfer model](docs/primordial-model.md) |
| Examine the actual outputs | [Spectral results](results/baseline/SUMMARY.md) · [measured-sky results](results/masked_sky/SUMMARY.md) · [primordial model results](results/primordial/results.json) |
| Reproduce everything | [Installation and commands](#reproduce-the-study) · [versioned protocols](config/) · [source data provenance](data/manifest.json) |
| Study the literature | [Annotated primary-source reading guide](docs/literature-review.md) · [hypotheses and conclusions](docs/research-agenda.md) |
| Reuse or cite the work | [Citation and credit](#citation-and-credit) · [CITATION.cff](CITATION.cff) |

## What the CMB image measures

The cosmic microwave background is nearly uniform thermal radiation. The maps studied here show tiny **temperature anisotropies** around its mean. Most of the primary temperature pattern was imprinted when photons last scattered in the early universe; subsequent propagation also changes it.

A hot or cold pixel is not a one-to-one density measurement. Intrinsic photon perturbations, gravitational redshifts, velocities and integrated propagation effects all contribute. Connecting the sky to primordial curvature perturbations requires transfer physics.

We expand the field into angular modes:

$$T(\hat n)=\sum_{\ell m}a_{\ell m}Y_{\ell m}(\hat n),\qquad \widehat C_\ell=\frac{1}{2\ell+1}\sum_m|a_{\ell m}|^2.$$

Low multipoles represent broad sky patterns; high multipoles represent finer angular structure. Since we observe only one cosmic sky, even a perfect instrument leaves **cosmic variance**:

$$\frac{(2\ell+1)\widehat C_\ell}{C_\ell}\sim\chi^2_{2\ell+1},\qquad \mathrm{Var}(\widehat C_\ell)=\frac{2C_\ell^2}{2\ell+1}.$$

The sky map, the measured power-spectrum estimates and a theoretical spectrum are different objects. The code keeps their provenance and roles explicit. Processed Planck products are original scientific measurements for this analysis; we do not claim to have reduced raw detector time streams.

## Five questions, connected experiments

| Question | Implemented experiment | Interpretation |
|---|---|---|
| Why is the quadrupole weak? | Exact chi-square benchmark; conditional simulations | Measures rarity and shared information, not a cause |
| Why are large-angle correlations small? | Spectral Legendre reconstruction and a separately calibrated masked SMICA estimator | Exposes estimator and sky-cut dependence |
| Is odd/even power imbalance unusual? | Full-sky parity proxy, cutoff search and masked pseudo-parity | Distinguishes fixed tests, selected tests and mask-dependent power |
| Is large-scale power distributed asymmetrically? | Total variance and a 24-axis hemisphere search on measured and simulated skies | Adds a phase-sensitive diagnostic with its direction-search cost |
| Does an explicit primordial alternative do better? | CAMB TT/TE/EE transfer, finite parameter search and 100,000-sky calibration | Tests a physical power-spectrum hypothesis and its polarization consequences |

The first four diagnostics are also studied jointly rather than multiplying their nominal p-values. Low correlations and low variance can partly reflect the same quadrupole.

__ADVANCED_RESULTS__

## Can a power dipole find weaker signals?

[Read the executed comparison](https://biswajit1999.github.io/cmb-anomaly-lab/notebooks/Detector_Comparison.html) · [Run in Colab](https://colab.research.google.com/github/Biswajit1999/cmb-anomaly-lab/blob/main/notebooks/Detector_Comparison.ipynb) · [Paired scores](results/detectors/paired.csv) · [Calibration and validation](results/detectors/null.csv)

At A = 0.10 the power dipole detected 99 of 1,024 injected signals and the 24-axis search detected 83. The paired gain was 1.56 percentage points (95% bootstrap interval −0.39 to +3.52). Only A = 0.30 gave a pointwise interval entirely above zero. This exploratory comparison reuses the same base skies and one injection direction. Neither detector crossed its 5% threshold on the Planck map.

![Detection rates and paired bootstrap intervals](results/detectors/comparison.png)

Run python scripts/compare_detectors.py after the map setup to reproduce the scores. The nine-cell notebook audits the archived results without downloading the FITS map.

### Weak signals across 48 directions

On 4,096 fresh skies, the hemisphere search and power dipole detected 5.36% and 5.51% of signals at A = 0.05. Both rose above their own false-alarm rates. The difference in gains cleared zero only at A = 0.30 across 36 simultaneous comparisons. See the [direction map](results/detectors/direction_map.png), [rates](results/detectors/direction_rates.csv) and [intervals](results/detectors/direction_summary.json). Run `python scripts/direction_scan.py` followed by `python scripts/summarize_directions.py` to reproduce this extension.

### Filtered quadratic detector

At A = 0.05 the new detector recovered 8.85% of injections across 48 directions, compared with 5.96% and 6.06% for the two earlier searches on the same 4,096 fresh skies. Its advantage over both baselines was resolved from 0.03 upward. [Directional rates](results/detectors/filtered_rates.csv) · [Intervals](results/detectors/filtered.json) · [Python](scripts/filtered_scan.py)

## Results from the measured sky

The map experiment uses **4,096 reference skies and 4,096 independent calibration skies**. Each is analysed under three processing choices. Native SMICA harmonics are extracted before resolution reduction; the baseline has a 5 degree beam, NSIDE=32 and a 0.95 mask-fraction threshold. Monopole and dipole are fitted on the retained pixels for every observed or simulated sky.

| Baseline map diagnostic | Observed | Tail probability | 95% Monte Carlo interval |
|---|---:|---:|---:|
__MAP_TABLE__

S has units microkelvin to the fourth; variance has units microkelvin squared; the other statistics are dimensionless. The first three probabilities are lower tails; the contrast uses an upper tail **after** maximizing across the declared directions.

The baseline four-diagnostic family gives **p=__MAP_FAMILY__**. Including all twelve columns across the baseline, stricter mask and broader beam gives **p=__ALL_FAMILY__**. These are calibrations of those declared families, not a universal correction for every statistic previously tried in cosmology.

![Cut-sky correlation from measured SMICA and matched Gaussian maps](results/masked_sky/figures/cut_sky_correlation.png)

*SciencePlots figure. Shading gives pointwise simulation ranges, not a simultaneous confidence band. The finite-band mask-normalized correlation estimator and its projection are defined in [map methods](docs/map-methods.md).*

The separate spectrum experiment contains **100,000 reference and 100,000 calibration spectra**. Its quadrupole p≈0.047, spectral S1/2 p≈0.075 and fixed parity p≈0.010 describe a different estimator from the map table. Conditioning on the measured quadrupole changes spectral S1/2 p from **0.0752 to 0.4842**. The difference between spectrum and cut-sky results is scientifically relevant; choosing the smallest result without its processing context is not justified.

## A physical model tested, including an unexciting answer

We modify the primordial curvature spectrum through a positive suppression shape:

$$\mathcal P_\mathcal R(k)=A_s(k/k_*)^{n_s-1}[1-Ae^{-(k/k_c)^2}],\quad 0\le A\le1.$$

CAMB propagates it through the same transfer physics for temperature and polarization:

$$C_\ell^{XY}=4\pi\int d\ln k\,\mathcal P_\mathcal R(k)\Delta_\ell^X(k)\Delta_\ell^Y(k),\quad X,Y\in\{T,E\}.$$

The best of **161 distinct grid models** improves the ideal low-ell TT likelihood proxy by only **2 ΔlnL≈__IMPROVEMENT__**. Repeating the full grid search on **100,000 null spectra** gives **p≈__MODEL_P__**. This study finds **no compelling preference for this suppression model**. Its fitted parameters are not presented as measured inflationary parameters or as Bayesian evidence.

![CAMB primordial model fit and calibrated parameter search](results/primordial/figures/primordial_search.png)

The model also produces EE and TE predictions. We export the Gaussian EE expectation conditioned on the observed TT power, because polarization is correlated with temperature. **No measured polarization likelihood is analysed here.** See the [derivation and assumptions](docs/primordial-model.md) and [prediction table](results/primordial/predictions.csv).

## Reproduce the study

Python 3.10 or later. Linux, macOS or WSL is recommended for the full HEALPix/CAMB stack. The small published spectrum files are versioned; the original SMICA FITS download is about 2 GB and excluded from Git.

```bash
git clone https://github.com/Biswajit1999/cmb-anomaly-lab.git
cd cmb-anomaly-lab
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,maps,physics,report]'
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2

python scripts/download_data.py --with-map
python -m pytest -q
cmb-lab
python scripts/validate_run.py
python scripts/render_planck_map.py
python scripts/analyze_maps.py
python scripts/analyze_primordial.py
python scripts/validate_extensions.py
python scripts/analyze_conditional.py
python scripts/validate_conditional.py
python scripts/build_readme.py
python scripts/build_report.py
```

For a quick spectral smoke check, use `cmb-lab --quick`; it writes to `results/quick` and preserves the full results. `analyze_maps.py --quick` uses 32 skies per batch and still needs the real map; it is only an execution check, not a useful significance estimate.

In Windows PowerShell the activation command is `.venv\Scripts\Activate.ps1`; environment variables use `$env:OMP_NUM_THREADS='2'` and `$env:OPENBLAS_NUM_THREADS='2'`. Use WSL if HEALPix or CAMB wheels are unavailable for your native Python platform.

An executed-environment version snapshot is in [requirements-lock.txt](requirements-lock.txt). Source hashes, input hashes, package versions, seeds, search grids and sample counts are recorded alongside results. Intermediate `.npz` caches are ignored; scripts recreate them. The PDF and README are generated from the executed JSON outputs.

### Notebook and website maintenance

The notebook pins the scientific code to commit `47282e0e5f2b1c63f2bdbae87c213a453d133a8e` so later website edits do not change its experiment. In a fresh Colab session, its setup cell clones that revision. The original 2 GB map remains downloadable from the official archive; the site serves generated outputs rather than mirroring it.

The advanced notebook independently pins `ec7803de36dd44bb7ebb08cc10412f9ac8055ef1`. Run `python scripts/execute_notebook.py --notebook Planck_CMB_Advanced_Inference` to execute its 13 cells; add `--export-only` to refresh the HTML while preserving outputs. `scripts/build_advanced_notebook.py` creates an unexecuted notebook pinned to the current commit, so do not run it as a routine website build. The release combines 41 executed code cells across three notebooks.

Install notebook tooling with `python -m pip install -e '.[notebook]'`. `scripts/execute_notebook.py` executes and saves every cell; after newer commits it uses an isolated pinned checkout. `--export-only` preserves executed outputs and rebuilds the HTML view. `scripts/build_notebook.py` regenerates the source notebook and clears its saved outputs, so follow it with execution before publishing.

The static website is packaged by `scripts/package_site.py`, checked by `scripts/validate_web_artifacts.py`, and deployed by the repository's GitHub Pages workflow. The author's portfolio is a separate project.

## Validation and numerical limits

- **33 numerical tests:** analytic distributions, quadrature, projection invariance, pixel-pair addition theorem, dense-covariance closure, harmonic sampling, likelihood algebra, conditional polarization, fixed-power harmonic moments, Haar isotropy, rotation invariance, simultaneous coverage and injection response.
- **18,432 new null/randomization realizations**, split into reference, calibration and held-out validation sets under three distinct hypotheses; **5,120 paired injected maps** measure detector sensitivity. [Validation](results/conditional/validation.json).
- **100,000 additional spectra** with an independent seed reproduce the primary spectral probabilities; see [validation](results/validation.json).
- **2,048 additional maps** independently check baseline map tail probabilities; see [extension validation](results/extension_validation.json).
- **Analytic variance closure:** the baseline map ensemble mean differs from its prediction by __CLOSURE_Z__ Monte Carlo standard errors.
- **Numerical sensitivity:** doubled integration nodes, correlation-bandlimit and pixel-quadrature checks; doubled CAMB accuracy at the selected model.
- **Scientific figures:** SciencePlots `science`, `no-latex` and `bright` styles; PNG previews and vector PDF plot exports. Equations use Matplotlib mathtext, so a system LaTeX install is not required.

Simulation counting intervals are not the entire uncertainty budget. The map null includes the mask and nuisance-mode projection but omits realistic instrument noise, residual foregrounds, component-separation uncertainty and cosmological-parameter uncertainty. The spectral and CAMB likelihood calculations use published TT points with idealized full-sky sampling assumptions. The hard-mask correlation has a declared finite harmonic bandlimit. The code does not claim an official Planck anomaly significance.

The analyses are retrospective and literature motivated. Different releases and instruments observe the same cosmic sky. A low p-value is not the probability that a theory is false. Spectral power suppression alone does not establish anisotropy. The spectral, map and physical-model results are **not combined into a project-wide discovery claim**.

## A study path through the project

1. **Radiation and perturbations:** distinguish a blackbody mean temperature from temperature anisotropies; learn why density, velocity and gravitational terms contribute.
2. **Angular statistics:** derive spherical harmonics, C-ell versus D-ell, cosmic variance and Legendre correlation. Work through [spectral methods](docs/methods.md) and the analytic tests.
3. **Observed skies:** follow the FITS units, HEALPix ordering, beam/pixel windows, masking and nuisance projection in [map methods](docs/map-methods.md).
4. **Inference:** compare local tails, conditional ensembles, finite searches and analytic closure. Read the [results](results/masked_sky/SUMMARY.md) alongside their assumptions.
5. **Physical alternatives:** trace primordial P(k) through transfer functions and inspect the [CAMB model test](docs/primordial-model.md). Explain why fitting TT implies correlated polarization predictions.
6. **Critical reading:** compare the arguments in [the annotated literature guide](docs/literature-review.md); distinguish known methods, reproduced numerical findings and genuinely untested hypotheses.

## Project structure

```text
config/              Versioned spectral, map and primordial protocols
data/                Official small spectra, download manifest and interpretation
src/cmb_lab/         Statistics, masked-sky operators, primordial model, plots
scripts/             Executable analyses, independent checks, README/PDF builders
tests/               Mathematical and numerical validation
results/baseline/    Spectrum ensembles, dependence and search results
results/masked_sky/  Measured map statistics, calibration CSV and figures
results/primordial/  CAMB parameter grid, polarization predictions and figures
results/conditional/ Fixed-power/rotation ensembles, envelopes, injection recovery
reports/             Illustrated PDF, Markdown report and rendered equations
docs/                Derivations, literature, hypothesis ledger
notebooks/           Executed notebook, HTML view and execution audit
site/                Research website styling and map interaction
```

## Citation and credit

Use the GitHub **Cite this repository** action or [CITATION.cff](CITATION.cff). A concise software citation is:

> Jana, Biswajit (2026). *CMB Anomaly Lab: Reproducible Planck Large-Angle Temperature Experiments*, version 0.3.0. https://github.com/Biswajit1999/cmb-anomaly-lab

Cite **ESA / the Planck Collaboration** for measurements, **NASA/IPAC IRSA** for distribution, **HEALPix/healpy** for spherical-map calculations, **CAMB** for transfer functions and **SciencePlots** for figure styling. Primary scientific references and reading-depth labels are in the [literature guide](docs/literature-review.md).

The MIT license covers original project code and prose. Third-party data and software retain their own terms. Please report reproducibility issues with the command, package versions, configuration and relevant numerical output through [GitHub Issues](https://github.com/Biswajit1999/cmb-anomaly-lab/issues). Scientific corrections and independently checked reproductions are welcome.
'''
text=text.replace('__MAP_TABLE__',map_table).replace('__MAP_FAMILY__',f"{mb['family']['p']:.4f}").replace('__ALL_FAMILY__',f"{m['all_variants_family']['p']:.4f}").replace('__IMPROVEMENT__',f"{p['best_twice_log_likelihood_improvement']:.3f}").replace('__MODEL_P__',f"{p['search_calibrated_p']['p']:.3f}").replace('__CLOSURE_Z__',f"{mb['variance_closure']['standard_errors']:.2f}")
labels={'gaussian':'Gaussian theory','fixed_power':'Measured powers fixed','rotation':'Measured pattern rotated'}
advanced=['## Beyond low power: new conditional experiments','',
    'Do the masked-sky anomalies contain information beyond the measured angular powers? Does orientation relative to the Galactic mask matter? We now separate these questions with three distinct ensembles and test detection sensitivity with injected signals.','',
    '| Null hypothesis | S lower tail | Variance lower tail | Pseudo-parity lower tail | Hemisphere upper tail |',
    '|---|---:|---:|---:|---:|']
for name,e in c['ensembles'].items():
    advanced.append('| '+labels[name]+' | '+' | '.join(f"{e['statistics'][k]['p']:.4f}" for k in ['cut_sky_s_half','masked_variance','pseudo_parity','hemisphere_max_contrast'])+' |')
advanced += ['', '**18,432 realizations:** each ensemble uses 1,024 reference, 4,096 calibration and 1,024 held-out validation skies. Fixed-power sampling preserves every measured C-ell while randomizing harmonic directions; global Haar rotations preserve the whole pattern. These are different conditional questions, not three estimates to combine into one significance.', '',
    '![Conditional morphology and orientation comparisons](results/conditional/figures/conditional_tails.png)','',
    '**Simultaneous correlation envelopes** cover the declared 121-angle grid, with independent calibration and held-out coverage checks. **5,120 paired injected maps** measure the 24-axis hemisphere test\'s detection power at five toy modulation amplitudes. Modulation is applied after smoothing; this is not an inferred primordial amplitude.', '',
    f"**What the new run adds:** correlation S has p={c['ensembles']['fixed_power']['statistics']['cut_sky_s_half']['p']:.4f} with the measured powers fixed and p={c['ensembles']['rotation']['statistics']['cut_sky_s_half']['p']:.4f} over rotated copies of the measured pattern. The hemisphere test detects only {100*c['injection']['rows'][2]['detection']['rate']:.1f}% of toy A=0.10 injections at its nominal 5% threshold. Thus this detector has weak power for that illustrative signal; a nondetection cannot exclude it.", '',
    'The conditional models use processed full-sky SMICA coefficients, including uncertain Galactic regions. Filtering before masking can mix information across mask boundaries. Conditional simulations do not remove this systematic uncertainty.', '',
    '[Derivation and research context](docs/conditional-methods.md) · [Results and figures](results/conditional/SUMMARY.md) · [Validation](results/conditional/validation.json) · [Numerical files](results/conditional/) · [Advanced notebook](notebooks/Planck_CMB_Advanced_Inference.ipynb)', '']
text=text.replace('__ADVANCED_RESULTS__','\n'.join(advanced))
(root/'README.md').write_text(text,encoding='utf-8')
print('Built README.md from executed results')
