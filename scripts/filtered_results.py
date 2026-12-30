"""Summarize paired gains with simultaneous intervals across nine amplitudes."""
from pathlib import Path
import json
import numpy as np
from scipy.stats import norm
import matplotlib.pyplot as plt
from cmb_lab.plots import style, save

out = Path(__file__).resolve().parents[1]/'results/detectors'
with np.load(out/'filtered.npz') as z:
    hits, a, lon, lat = [z[k] for k in ['hits','amplitudes','lon','lat']]
    observed = z['observed'].item()
    p = (1+np.sum(z['calibration']>=observed))/(1+len(z['calibration']))
    threshold = z['thresholds'][-1]
rates = hits.mean(2)
gain = rates[:,1:] - rates[:,:1]
diff = gain[:,:,2:] - gain[:,:,:2]
mean = diff.mean(0)
margin = norm.isf(.025/18)*diff.std(0,ddof=1)/np.sqrt(len(hits))
intervals = np.stack([mean-margin,mean+margin],axis=-1)
by_dir = hits.mean(0)
summary = dict(amplitudes=a.tolist(),rates=rates.mean(0).tolist(),gain_intervals=intervals.tolist(),
               observed=observed,threshold=threshold,p=p,minimum=by_dir.min(1).tolist(),
               maximum=by_dir.max(1).tolist())
(out/'filtered.json').write_text(json.dumps(summary,indent=2)+'\n')
np.savetxt(out/'filtered_rates.csv',np.column_stack([np.repeat(a,48),np.tile(lon,10),np.tile(lat,10),
           by_dir.reshape(-1,3)]),delimiter=',',header='A,longitude_deg,latitude_deg,hemisphere,dipole,filtered',
           comments='',fmt='%.12g')
print(np.round(100*np.c_[rates.mean(0),np.vstack([np.zeros(4),intervals.reshape(9,4)])],2))
print(observed,threshold,p,by_dir[4].min(0),by_dir[4].max(0))
style()
fig, axes = plt.subplots(1,2,figsize=(9,3.6),layout='constrained')
for k,label in enumerate(['24 axes','Power dipole','Filtered score']):
    axes[0].plot(a,100*rates.mean(0)[:,k],'o-',label=label,ms=3)
    axes[1].plot(np.arange(48),100*by_dir[4,:,k],'.',label=label)
axes[0].legend(fontsize=8)
axes[0].set(xlabel='Amplitude A',ylabel='Detection rate (%)',title='Mean over 48 directions')
axes[1].set(xlabel='Direction index in CSV (0–47)',ylabel='Detection rate (%)',title='Weak signal at A = 0.05')
save(fig,out,'filtered')
