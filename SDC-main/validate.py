"""Secondary checks. No refitting or use of the checks for parameter choice."""
from experiment import *

d=pd.read_csv(OUT/'holdout_by_track.csv')
inv=pd.read_csv(OUT/'inventory.csv')
assert (OUT/'selection.txt').read_text().strip()=='3 3'
def compare(name,scene,v):
    e=np.asarray(v)
    a,b=e.mean(0)
    return dict(test=name,scene=scene,n=len(e),MA=a,OPT=b,gain_pct=100*(a-b)/a)
tests=[]
checks=[]
res=[]
for scene in SCENES:
    a=d[(d.scene==scene)&(d.method=='MA')].set_index(['collection','phone'])
    b=d[(d.scene==scene)&(d.method=='OPT')].set_index(['collection','phone'])
    assert (a.n==b.n).all()
    v=np.column_stack([a.rmse,b.rmse])
    tests.append(compare('at_least_30_points',scene,v[a.n>=30]))
    tests.append(compare('equal_collection_weight',scene,pd.DataFrame(v,index=a.index).groupby(level=0).mean().values))
    tests.append(compare('pooled_RMSE',scene,[np.sqrt(np.average(v**2,weights=a.n,axis=0))]))
    # Mean RMSE by method, then percent reduction. Paired test rows in same order.
for p in paths():
    raw=read(p)
    t,x=raw['t'],raw['xyz']
    fixed,blocks,flag,filled=preprocess(t,x)
    for ix in blocks:
        dt=np.diff(t[ix])/1000
        assert (dt>0).all() and (dt<=1.5).all()
        assert np.all(np.linalg.norm(np.diff(fixed[ix],axis=0),axis=1)<=65*dt+8+1e-7)
    if p.parent.parent.name[:4]<'2023':continue
    folder,phone=p.parent.parent.name,p.parent.name
    track=np.load(OUT/'tracks'/(folder+'__'+phone+'.npz'))
    ids=np.searchsorted(t,track['utc'])
    assert (t[ids]==track['utc']).all()
    for scene in SCENES:
        mask=track[scene]
        if not mask.any():continue
        part=d[(d.collection==folder)&(d.phone==phone)&(d.scene==scene)].set_index('method')
        err=track['err'][mask,1:3]
        np.testing.assert_allclose(np.sqrt((err**2).mean(0)),part.loc[['MA','OPT'],'rmse'],rtol=1e-7)
        keep=mask&~filled[ids]
        if keep.any():
            ma,opt=np.sqrt((track['err'][keep,1:3]**2).mean(0))
            checks.append((scene,ma,opt))
        res.append(dict(collection=folder,phone=phone,scene=scene,n=mask.sum(),
            MA=part.loc['MA','rmse'],OPT=part.loc['OPT','rmse'],
            gain_pct=100*(1-part.loc['OPT','rmse']/part.loc['MA','rmse'])))
for scene in SCENES:
    tests.append(compare('exclude_interpolated_from_scoring',scene,[(a,b) for s,a,b in checks if s==scene]))
save(pd.DataFrame(res),'track_gains')
save(pd.DataFrame(tests),'sensitivity')
print(pd.DataFrame(tests).round(4).to_string(index=False))
print('All checks passed')

