from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent / 'sdc2023' / 'train'
WLS = [f'WlsPosition{c}EcefMeters' for c in 'XYZ']


def load(path):
    source = pd.read_csv(path.parent / 'device_gnss.csv', usecols=['utcTimeMillis', *WLS])
    truth = pd.read_csv(path).sort_values('UnixTimeMillis').set_index('UnixTimeMillis')
    assert truth.index.is_unique and truth[['LatitudeDegrees','LongitudeDegrees']].notna().all().all()
    obs = source.dropna().drop_duplicates().sort_values('utcTimeMillis').set_index('utcTimeMillis')
    assert obs.index.is_unique, path
    assert np.isfinite(obs[WLS].values).all()
    return source, obs, truth


def audit(path):
    source, obs, truth = load(path)
    matched = truth.join(obs,how='inner')
    folder = path.parent.parent.name
    delta = np.diff(matched.index)
    speed = matched.SpeedMps
    heading = matched.BearingDegrees
    angle = ((heading.shift(-2)-heading.shift(2)+180)%360-180).abs()
    regular = pd.Series(delta,index=matched.index[1:]).between(800,1200).reindex(matched.index,fill_value=False)
    turn = (angle>=30) & (speed>=2) & regular.rolling(4).min().shift(-2).eq(1)
    return dict(collection=folder,phone=path.parent.name,
                split='development' if folder[:4]<'2023' else 'holdout',
                gnss_rows=len(source),raw_epochs=source.utcTimeMillis.nunique(),
                wls_epochs=len(obs),gt_epochs=len(truth),matched=len(matched),
                gt_unmatched=len(truth)-len(matched),wls_unmatched=len(obs)-len(matched),
                median_dt_ms=np.median(delta),min_dt_ms=delta.min(),max_dt_ms=delta.max(),
                gaps_gt_1500ms=(delta>1500).sum(),dt_outside_950_1050ms=((delta<950)|(delta>1050)).sum(),
                speed_median_mps=speed.median(),fast_ge_22mps=(speed>=22).sum(),
                stopped_le_0_5mps=(speed<=0.5).sum(),turn_centers=turn.sum(),
                min_wls_radius_m=np.linalg.norm(obs[WLS].values,axis=1).min())


if __name__ == '__main__':
    data = pd.DataFrame([audit(p) for p in sorted(ROOT.glob('*/*/ground_truth.csv'))])
    data.to_csv(BASE / 'inventory.csv', encoding='utf-8-sig', index=False, float_format='%.3f')
    print(data.groupby('split').agg({'collection':'nunique','phone':'size','gt_epochs':'sum','matched':'sum','gt_unmatched':'sum','wls_unmatched':'sum','gaps_gt_1500ms':'sum','dt_outside_950_1050ms':'sum','turn_centers':'sum'}).to_string())
    print(data.describe().T.to_string())
