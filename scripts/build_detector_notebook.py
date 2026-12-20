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

This notebook recomputes the comparison from archived scores. [Run in Colab](https://colab.research.google.com/github/Biswajit1999/cmb-anomaly-lab/blob/main/notebooks/Detector_Comparison.ipynb) or [inspect the map pipeline](https://github.com/Biswajit1999/cmb-anomaly-lab/blob/35291f0f6ed728b0b35ba0b42e11c5e2a1db7e29/scripts/compare_detectors.py). To regenerate the scores from verified SMICA data, follow the repository's map setup and run `python scripts/compare_detectors.py`.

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

base = 'https://raw.githubusercontent.com/Biswajit1999/cmb-anomaly-lab/35291f0f6ed728b0b35ba0b42e11c5e2a1db7e29/results/detectors/'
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
NotebookClient(book, kernel_name='python3', timeout=120).execute(cwd=str(root))
path = root/'notebooks/Detector_Comparison.ipynb'
nb.write(book, path)
html,_ = HTMLExporter(template_name='lab').from_notebook_node(book)
path.with_suffix('.html').write_text(html.replace('<title>Notebook</title>', '<title>CMB detector comparison | Biswajit Jana</title>'),encoding='utf-8')
