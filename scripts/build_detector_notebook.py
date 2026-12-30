"""Execute a lightweight audit against the archived matched scores."""
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
from nbconvert import HTMLExporter

root = Path(__file__).resolve().parents[1]
md, code = nb.v4.new_markdown_cell, nb.v4.new_code_cell
book = nb.v4.new_notebook(metadata={'authors':[{'name':'Biswajit Jana'}]}, cells=[
md(r"""# Can a power dipole detect weaker signals?
**Biswajit Jana · CMB Anomaly Lab**

At amplitude 0.10 the dipole caught 16 more signals across 1,024 matched skies. Is that gain distinguishable from simulation noise?

This notebook recomputes the comparison from archived scores. [Run in Colab](https://colab.research.google.com/github/Biswajit1999/cmb-anomaly-lab/blob/main/notebooks/Detector_Comparison.ipynb) or [inspect the map pipeline](https://github.com/Biswajit1999/cmb-anomaly-lab/blob/3b21b77e21bb1512518c1a112bc544b19bf9d253/scripts/compare_detectors.py). To regenerate the scores from verified SMICA data, follow the repository's map setup and run `python scripts/compare_detectors.py`.

## Why square the field?
For a smoothed isotropic field with variance $\sigma^2$, modulation along $\hat p$ changes the expected power before masking and projection,

$$E[T_A^2(\hat n)] = \sigma^2 [1+2A(\hat n\cdot\hat p)+A^2(\hat n\cdot\hat p)^2].$$

The linear term suggests a dipole. After removing the retained sky's temperature monopole and dipole, fit an intercept and three Cartesian slopes to squared residuals. Divide the slopes by mean residual power to obtain $b$. The score is

$$D=\sqrt{(b-\bar b)^T\Sigma^{-1}(b-\bar b)}.$$

We estimate the mean and covariance from 1,024 reference skies. A separate set of 4,096 skies calibrates each score empirically. The original score maximizes the absolute normalized variance contrast across 24 axes. Neither search receives the injection direction."""),
code("""from pathlib import Path
import json
from urllib.request import urlopen
import numpy as np
from IPython.display import Image, display

base = 'https://raw.githubusercontent.com/Biswajit1999/cmb-anomaly-lab/4eb1c5a79afda31d69e2d0b13461ab996906a2b9/results/detectors/'
def read(name):
    path = Path('results/detectors') / name
    if path.exists():
        return path.read_bytes()
    with urlopen(base + name, timeout=60) as response:
        return response.read()

null, trials = [np.loadtxt(read(f).splitlines(), delimiter=',', skiprows=1)
                for f in ('null.csv','paired.csv')]
record = json.loads(read('comparison.json'))
print('Null rows, injection rows', len(null), len(trials))"""),
md("""## Calibrate before inspecting detections
Split 1 sets the thresholds. Split 2 checks false alarms. The measured scores come from the masked Planck PR3 SMICA temperature map. Count ties conservatively in the upper tail."""),
code("""cal, valid = [null[null[:,1]==s, 2:] for s in (1,2)]
def thresholds(x):
    rank = int(np.ceil(.95*(len(x)+1)))
    return np.partition(x, rank-1, axis=0)[rank-1]
cuts = thresholds(cal)
print('Columns: hemisphere, dipole')
print('Thresholds', cuts)
print('Held-out false alarms', (valid>cuts).mean(0))
print('Measured upper-tail p', (1+(cal>=record['observed']).sum(0))/(len(cal)+1))"""),
md("""## Preserve each sky across amplitudes
Each base sky appears five times. Count disagreements directly so detections shared by both methods cancel in the difference."""),
code("""amps = np.unique(trials[:,1])
grid = trials.reshape(-1,len(amps),4)
assert np.all(grid[:,:,0] == np.arange(len(grid))[:,None])
assert np.all(grid[:,:,1] == amps)
scores = grid[:,:,2:]
h,d = (scores>cuts).transpose(2,0,1)
print(' A    hemisphere  dipole  dipole only  hemisphere only')
for a,x,y in zip(amps,h.T,d.T):
    print(f'{a:.2f} {x.sum():9d} {y.sum():9d} {(y & ~x).sum():10d} {(x & ~y).sum():13d}')"""),
md("""## How stable is the difference?
Resample calibration rows and base skies independently. Keep the two methods together and recompute both thresholds in every draw. The 95% percentile intervals are pointwise and conditional on the fitted reference covariance."""),
code("""rng = np.random.default_rng(20261218)
diff = []
for _ in range(4000):
    cut = thresholds(cal[rng.integers(len(cal),size=len(cal))])
    sample = scores[rng.integers(len(scores),size=len(scores))]
    rates = (sample>cut).mean(0)
    diff.append(rates[:,1]-rates[:,0])
ci = np.quantile(diff,[.025,.975],axis=0).T
np.testing.assert_allclose(ci,[row['interval'] for row in record['rows']])
for a,gain,(lo,hi) in zip(amps,d.mean(0)-h.mean(0),ci):
    print(f'A={a:.2f}   {100*gain:+.2f} points   [{100*lo:+.2f}, {100*hi:+.2f}]')
display(Image(data=read('comparison.png'),width=850))"""),
md("""## What the comparison supports
At 0.10 the interval crosses zero. At 0.30 the gain is 5.08 percentage points, with a pointwise interval of 2.25 to 8.59 points. Only the strongest tested signal has an interval entirely above zero. These exploratory comparisons reuse the original simulations and cover one Galactic direction (225°, −27°) after 5° smoothing. The intervals omit uncertainty in the reference fit and any adjustment for scanning amplitudes. Realistic noise and foreground residuals could change performance. Neither observed score crosses its own 5% threshold. Weak detection power limits what we can exclude.""")])
book.cells.extend([
md("""## Does sensitivity depend on sky direction?

We froze the two cutoffs and fitted covariance from the first study. We drew 4,096 independent Gaussian skies (seed 7481301), then reused each sky across 48 rotated HEALPix pixel centres and ten amplitudes. Antipodes reverse the sign of the injected modulation. The blind tests never receive its direction. [Map simulation code](https://github.com/Biswajit1999/cmb-anomaly-lab/blob/3b21b77e21bb1512518c1a112bc544b19bf9d253/scripts/direction_scan.py)

Projection is linear. Projecting the four maps $T, n_xT, n_yT, n_zT$ once per sky lets us evaluate every modulated second moment with a four-dimensional quadratic form. The generator checks 15 cases against direct pixel calculations. Here we recompute the statistics from the archived binary decisions."""),
code("""from io import BytesIO
from scipy.stats import norm
with np.load(BytesIO(read('directions.npz')), allow_pickle=False) as z:
    hits, angles, a = z['hits'], np.c_[z['lon'],z['lat']], z['amplitudes']
    np.testing.assert_allclose(cuts,z['thresholds'])
assert np.all(hits[:,0] == hits[:,0,:1])
per_sky = hits.mean(axis=2)
power = per_sky.mean(axis=0)
print('A       hemisphere   dipole')
for amp,(h,d) in zip(a,power):
    print(f'{amp:.3f}     {h:.2%}      {d:.2%}')"""),
md(r"""## How much survives the false-alarm correction?

Average the 48 decisions within sky $i$ before computing a standard error. For each nonzero amplitude compare both detectors with their own zero-signal controls, compare their raw rates, and compare their gains. For each contrast $X$ use $\bar X \pm z_{1-0.05/(2\times36)}s_X/\sqrt{4096}$. These approximate Bonferroni intervals span 36 contrasts, conditional on the original calibration. This exploratory family was defined after inspecting rates."""),
code("""lift = per_sky-per_sky[:,:1]
x = np.dstack([lift, per_sky[:,:,1]-per_sky[:,:,0], lift[:,:,1]-lift[:,:,0]])[:,1:]
mid = x.mean(0)
radius = norm.isf(.025/36)*x.std(0,ddof=1)/np.sqrt(len(x))
bounds = np.stack([mid,mid-radius,mid+radius],axis=-1)
np.testing.assert_allclose(bounds,json.loads(read('direction_summary.json'))['intervals'])
for name, low in zip(['Hemisphere gain','Dipole gain','Raw gap','Gain difference'],bounds[:,:,1].T):
    print(name, 'positive lower bound at', a[1:][low>0])
display(Image(data=read('weak_signals.png'),width=850))"""),
md("""## Inspect the direction map

The points are trial directions in Galactic coordinates. The colours show detection frequency. Mask geometry, detector response and simulation noise can all contribute to the spread. The extremes are descriptive and selected from 48 positions."""),
code("""idx = np.flatnonzero(np.isclose(a,.10))[0]
direction_rates = hits[:,idx].mean(0)
for label, col in zip(['Hemisphere','Dipole'], direction_rates.T):
    print(label, f'{col.min():.2%} to {col.max():.2%}')
display(Image(data=read('direction_map.png'),width=850))"""),
md("""## What can we detect?

At A = 0.03 only the hemisphere search shows a resolved increase over its own baseline. That alone does not establish a difference between detectors. At 0.05 both respond, yet both miss about 95% of signals. At 0.10 the original one-direction gap of 1.56 points falls to 0.22 points on average in this fresh sample. Only at 0.30 does the dipole have a resolved advantage after baseline subtraction. No direction-specific discovery or physical amplitude estimate follows from these simulations.""")])
book.cells.extend([
md(r"""## A filtered quadratic detector

The earlier tests use local temperature variance. Here we weight modes by their expected smoothed power. For projected temperature $T$ on retained pixels, let $y=wT$ with a tapered mask $w$. The score vector is

$$q=\sum_p \hat n_p y_p (Fy)_p,\qquad F_\ell=(C_\ell W_\ell^2)^{-1}\quad (12\leq\ell\leq64).$$

Other weights vanish. The taper is the clipped 10° Gaussian-smoothed mask raised to the fourth power. This harmonic filter approximates inverse covariance weighting on the cut sky. The [simulation code](https://github.com/Biswajit1999/cmb-anomaly-lab/blob/4eb1c5a79afda31d69e2d0b13461ab996906a2b9/scripts/filtered_scan.py) fits the vector mean and covariance on 1,024 skies, then calibrates its Mahalanobis distance on 4,096 separate skies. The same four projected fields used above produce all injected scores through quadratic forms. Twelve direct calculations check the shortcut."""),
code("""with np.load(BytesIO(read('filtered.npz')),allow_pickle=False) as data:
    decisions = data['hits']
    cal = data['calibration']
    observed = data['observed'].item()
    np.testing.assert_allclose(data['thresholds'][-1], thresholds(cal))
    np.testing.assert_allclose(data['lon'],angles[:,0])
    np.testing.assert_allclose(data['lat'],angles[:,1])
print('Planck score, threshold, upper-tail p', observed, thresholds(cal),
      (1+np.sum(cal>=observed))/(len(cal)+1))
assert decisions.shape == (4096,10,48,3)
assert np.all(decisions[:,0]==decisions[:,0,:1])
rates = decisions.mean(axis=2)
print('Amplitude, hemisphere, dipole, filtered (%)')
print(np.round(np.c_[a,100*rates.mean(0)],3))"""),
md("""## Paired sensitivity on fresh skies

The three detectors see the same 4,096 new skies at every direction and amplitude. Subtract each detector's zero-signal rate within each sky. Compare the filtered gain with each earlier gain at nine nonzero amplitudes. The approximate simultaneous 95% intervals use a Bonferroni correction for 18 comparisons, conditional on fitted parameters and thresholds."""),
code("""gains = rates[:,1:]-rates[:,:1]
delta = gains[:,:,2:]-gains[:,:,:2]
mean = delta.mean(0)
margin = norm.isf(.025/18)*delta.std(0,ddof=1)/np.sqrt(len(delta))
limits = np.stack([mean-margin,mean+margin],axis=-1)
np.testing.assert_allclose(limits,json.loads(read('filtered.json'))['gain_intervals'])
print('Amplitude, lower and upper bounds in percentage points for both comparisons')
print(np.round(np.c_[a[1:],100*limits.reshape(9,4)],3))
directional = decisions.mean(0)
np.testing.assert_allclose(directional.reshape(-1,3),
    np.loadtxt(read('filtered_rates.csv').splitlines(),delimiter=',',skiprows=1)[:,3:])
display(Image(data=read('filtered.png'),width=850))"""),
md("""At 0.03 the filtered gain exceeds both alternatives on average. At 0.05 the filtered detector still misses about 91% of injections. Its detection frequency ranges from 6.37% to 12.96% across the 48 directions. The comparison uses ideal Gaussian skies with modulation applied after smoothing. Real foregrounds and noise could change the benefit of upweighting small scales. The Planck score has an upper-tail probability of 0.251 under this model.""")])
NotebookClient(book, kernel_name='python3', timeout=120).execute(cwd=str(root))
path = root/'notebooks/Detector_Comparison.ipynb'
nb.write(book, path)
html,_ = HTMLExporter(template_name='lab').from_notebook_node(book)
path.with_suffix('.html').write_text(html.replace('<title>Notebook</title>', '<title>CMB detector comparison | Biswajit Jana</title>'),encoding='utf-8')
