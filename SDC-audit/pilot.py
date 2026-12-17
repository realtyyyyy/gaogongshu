"""开发集三条轨迹的示例试算，固定参数，不用于最终性能结论。"""
from pathlib import Path
import numpy as np
import pandas as pd
from audit import ROOT, WLS, load

CASES = ['2020-08-13-21-42-us-ca-mtv-sf-280',
         '2021-08-24-20-32-us-ca-mtv-h',
         '2021-04-02-20-43-us-ca-mtv-f']


def project_at_gt(gt):
    """WGS84 参考位置与逐点东、北方向单位向量，仅用于评价。"""
    lat, lon = np.deg2rad(gt[['LatitudeDegrees','LongitudeDegrees']].to_numpy().T)
    h = gt.AltitudeMeters.to_numpy()
    sl, cl = np.sin(lat), np.cos(lat)
    so, co = np.sin(lon), np.cos(lon)
    f = 1/298.257223563
    e2 = f*(2-f)
    N = 6378137/np.sqrt(1-e2*sl**2)
    ref = np.column_stack(((N+h)*cl*co,(N+h)*cl*so,(N*(1-e2)+h)*sl))
    east = np.column_stack((-so,co,np.zeros_like(so)))
    north = np.column_stack((-sl*co,-sl*so,cl))
    return ref, east, north


def regularized(y, lam):
    """等间隔三坐标共用五对角 Cholesky 分解。"""
    n = len(y)
    a = np.full(n,1.,float)
    b,c = np.zeros(n),np.zeros(n)
    a[:-2]+=lam
    a[1:-1]+=4*lam
    a[2:]+=lam
    b[1:-1]-=2*lam
    b[2:]-=2*lam
    c[2:]+=lam
    z = y-y[0]
    for i in range(n):
        if i>=2:
            c[i]/=a[i-2]
            z[i]-=c[i]*z[i-2]
        if i>=1:
            b[i]=(b[i]-c[i]*b[i-1])/a[i-1]
            z[i]-=b[i]*z[i-1]
        a[i]=np.sqrt(a[i]-b[i]**2-c[i]**2)
        z[i]/=a[i]
    for i in reversed(range(n)):
        if i+1<n:
            z[i]-=b[i+1]*z[i+1]
        if i+2<n:
            z[i]-=c[i+2]*z[i+2]
        z[i]/=a[i]
    return z+y[0]


def trial(folder):
    path=ROOT/folder/'pixel5'/'ground_truth.csv'
    _, obs, gt = load(path)
    assert (np.diff(obs.index)==1000).all()
    assert gt.index.isin(obs.index).all()
    idx = obs.index.get_indexer(gt.index)
    y = obs[WLS].to_numpy()
    ref,east,north = project_at_gt(gt)
    angle = ((gt.BearingDegrees.shift(-2)-gt.BearingDegrees.shift(2)+180)%360-180).abs()
    bend = ((gt.SpeedMps>=2)&(angle>=30)).to_numpy()
    methods = {'WLS':y, 'MA5':pd.DataFrame(y).rolling(5,center=True,min_periods=1).mean().to_numpy(),
               'lambda=1':regularized(y,1), 'lambda=100':regularized(y,100)}
    for label, z in methods.items():
        delta = z[idx]-ref
        error = np.hypot((delta*east).sum(1),(delta*north).sum(1))
        yield dict(collection=folder,phone='pixel5',method=label,n=len(error),
                   rmse_m=np.sqrt(np.mean(error**2)),p50_m=np.median(error),
                   p95_m=np.percentile(error,95),max_m=error.max(),turn_points=bend.sum(),
                   turn_rmse_m=np.sqrt(np.mean(error[bend]**2)))


if __name__=='__main__':
    data=pd.DataFrame([result for folder in CASES for result in trial(folder)])
    print(data.round(3).to_string(index=False))
    data.to_csv(Path(__file__).with_name('pilot.csv'),index=False,encoding='utf-8-sig',float_format='%.6f')
