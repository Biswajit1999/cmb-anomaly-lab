"""Simultaneous uncertainty across amplitudes, clustered by base sky."""
from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm

from cmb_lab.plots import BLUE, RED, save, style

OUT = Path(__file__).resolve().parents[1]/'results/detectors'


def summarize(hits):
    rates = hits.mean(axis=2)
    lift = rates - rates[:, :1]
    contrasts = np.dstack((lift, rates[:, :, 1]-rates[:, :, 0], lift[:, :, 1]-lift[:, :, 0]))
    z = norm.ppf(1-.05/(2*4*(rates.shape[1]-1)))
    mean = contrasts.mean(0)
    margin = z*contrasts.std(0, ddof=1)/np.sqrt(len(hits))
    return rates.mean(0), np.stack([mean, mean-margin, mean+margin], axis=-1)


def main():
    data = np.load(OUT/'directions.npz')
    hits, a, lon, lat = [data[k] for k in ('hits','amplitudes','lon','lat')]
    rates, intervals = summarize(hits)
    by_dir = hits.mean(0)
    result = dict(skies=len(hits), directions=len(lon), amplitudes=a.tolist(),
                  rates=rates.tolist(), contrasts=['hemisphere lift','dipole lift','dipole minus hemisphere','difference in lifts'],
                  columns=['estimate','lower','upper'], intervals=intervals[1:].tolist(),
                  thresholds=data['thresholds'].tolist(), seed=int(data['seed']))
    (OUT/'direction_summary.json').write_text(json.dumps(result, indent=2)+'\n')
    np.savetxt(OUT/'direction_rates.csv', np.column_stack([np.repeat(a,len(lon)), np.tile(lon,len(a)),
               np.tile(lat,len(a)),by_dir.reshape(-1,2)]), delimiter=',',
               header='A,longitude_deg,latitude_deg,hemisphere,dipole',comments='',fmt='%.12g')
    print(np.round(np.c_[a, rates*100, intervals[:,:,1]*100],3))
    print(by_dir[6].min(0),by_dir[6].max(0))
    style()
    fig, axes = plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
    for k,(name,color) in enumerate(zip(['24 axes','Power dipole'],[BLUE,RED])):
        axes[0].plot(a,100*rates[:,k],'.-',color=color,label=name)
        axes[1].errorbar(a[1:7]+(k-.5)*.002,100*intervals[1:7,k,0],
                         yerr=100*(intervals[1:7,k,2]-intervals[1:7,k,0]),fmt='o',capsize=3,color=color)
    axes[0].axhline(5,color='gray',ls=':')
    axes[0].legend()
    axes[0].set(title='Average across 48 directions',ylabel='Detection rate (%)')
    axes[1].axhline(0,color='gray',ls=':')
    axes[1].set(title='Weak signals',ylabel='Gain over zero signal (points)')
    for ax in axes:
        ax.set_xlabel('Injected amplitude A')
    save(fig,OUT,'weak_signals')
    fig, axes = plt.subplots(1,2,figsize=(9,3.35),subplot_kw={'projection':'mollweide'},layout='constrained')
    values = 100*by_dir[6]
    for k,ax in enumerate(axes):
        ax.grid(alpha=.25)
        ax.set_xticks(np.deg2rad([-120,-60,0,60,120]),['120?','60?','0?','300?','240?'])
        im=ax.scatter(-np.deg2rad((lon+180)%360-180),np.deg2rad(lat),c=values[:,k],
                      vmin=values.min(),vmax=values.max(),s=48,cmap='viridis',zorder=3)
        ax.set_title(['24 axes','Power dipole'][k])
    fig.colorbar(im,ax=axes,orientation='horizontal',shrink=.72,label='Detection rate at A = 0.10 (%)')
    save(fig,OUT,'direction_map')


if __name__ == '__main__':
    main()

