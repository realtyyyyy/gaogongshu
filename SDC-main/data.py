"""Read only the SDC columns used in the experiment. Cache per phone outside the report."""
from pathlib import Path
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parent
TRAIN=BASE.parent/'sdc2023'/'train'
CACHE=BASE.parent/'SDC-input-cache'
WLS=[f'WlsPosition{c}EcefMeters' for c in 'XYZ']
GT=['LatitudeDegrees','LongitudeDegrees','AltitudeMeters','SpeedMps','BearingDegrees']

def read(path):
    a=path.parent/'device_gnss.csv'
    stem=path.parent.parent.name+'__'+path.parent.name
    cache=CACHE/(stem+'.npz')
    if not cache.exists() or cache.stat().st_mtime < max(p.stat().st_mtime for p in (path,a,Path(__file__))):
        CACHE.mkdir(exist_ok=True)
        df=pd.read_csv(a,usecols=['utcTimeMillis',*WLS])
        obs=df.dropna().drop_duplicates().set_index('utcTimeMillis').sort_index()
        gt=pd.read_csv(path,usecols=['UnixTimeMillis',*GT]).set_index('UnixTimeMillis').sort_index()
        assert obs.index.is_unique and gt.index.is_unique
        np.savez_compressed(cache,t=obs.index.to_numpy(np.int64),xyz=obs[WLS].to_numpy(float),
           gt_t=gt.index.to_numpy(np.int64),gt=gt[GT].to_numpy(float),n_epochs=df.utcTimeMillis.nunique())
    with np.load(cache,allow_pickle=False) as z:
        return dict(z)

def paths():
    files=sorted(TRAIN.glob('*/*/ground_truth.csv'))
    assert len(files)==156, 'Expected 156 phone tracks in sdc2023/train'
    return files

if __name__=='__main__':
    for p in paths():
        z=read(p)
        x=z['xyz']
        delta=np.linalg.norm(np.diff(x,axis=0),axis=1)
        if delta.max()>500:
            print(p.parent.parent.name,p.parent.name,'max 3D jump, m:',round(delta.max()),'over 500 m:',(delta>500).sum())

