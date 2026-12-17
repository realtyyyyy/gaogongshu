"""SDC 主实验。python -B experiment.py；仅依赖 NumPy 和 pandas。"""
from data import BASE, paths, read, np, pd

OUT=BASE/'results'
OUT.mkdir(exist_ok=True)
WIN=[3,5,7,9,11]
GRID=[0.001,0.003,0.01,0.03,0.1,0.2,0.3,0.5,0.7,1,1.5,2,3,5,10,30,100,300,1000]
SCENES=['all','fast','stop','turn']
METRICS=['rmse','mae','p50','p95','within2_pct','smooth','turn_rmse']
A=6378137.
F=1/298.257223563
E=F*(2-F)

def basis(phi,theta):
    s,c=np.sin(phi),np.cos(phi)
    u,v=np.sin(theta),np.cos(theta)
    return np.stack([np.stack([-u,v,np.zeros_like(u)],-1),
                     np.stack([-s*v,-s*u,c],-1),np.stack([c*v,c*u,s],-1)],-2)

def llh(x):
    """ECEF -> latitude, longitude, height (WGS84)."""
    a,b,z=x.T
    r=np.hypot(a,b)
    phi=np.arctan2(z,r*(1-E))
    for _ in range(5):
        N=A/np.sqrt(1-E*np.sin(phi)**2)
        phi=np.arctan2(z+E*N*np.sin(phi),r)
    return phi,np.arctan2(b,a),r/np.cos(phi)-A/np.sqrt(1-E*np.sin(phi)**2)

def reference(g):
    phi,theta=np.deg2rad(g[:,:2]).T
    N=A/np.sqrt(1-E*np.sin(phi)**2)
    h=g[:,2]
    r=(N+h)*np.cos(phi)
    return np.column_stack((r*np.cos(theta),r*np.sin(theta),(N*(1-E)+h)*np.sin(phi))),basis(phi,theta)

def spans(t):
    # Only adjacent observations within 1.5 seconds are treated as contiguous.
    return np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>1500)+1)

def preprocess(t,x,recheck=True):
    """No GT. Reject physically implausible heights, isolated points and spikes."""
    ok=np.abs(llh(x)[2])<=1000
    support=np.zeros(len(t),int)
    for k in (1,2,3):
        dt=(t[k:]-t[:-k])/1000
        pair=(ok[k:]&ok[:-k]&(dt<=3.1)&
              (np.linalg.norm(x[k:]-x[:-k],axis=1)<=65*dt+8))
        support[k:]+=pair
        support[:-k]+=pair
    ok &= support>=2
    # Test deviation from time-interpolated neighbours only if the two agree on a plausible speed.
    w=((t[1:-1]-t[:-2])/(t[2:]-t[:-2]))[:,None]
    d=x[2:]-x[:-2]
    spike=(ok[2:]&ok[:-2]&((t[2:]-t[:-2])<=2200)&
           (np.linalg.norm(d,axis=1)<=60*(t[2:]-t[:-2])/1000+5)&
           (np.linalg.norm(x[1:-1]-x[:-2]-w*d,axis=1)>25))
    ok[1:-1] &= ~spike
    fixed=x.copy()
    filled=np.zeros(len(t),bool)
    groups=[]
    for s in spans(t):
        good=s[ok[s]]
        if not len(good): continue
        for block in np.split(good,np.flatnonzero(np.diff(t[good])>3100)+1):
            ix=np.arange(block[0],block[-1]+1)
            if len(ix)<5: continue
            repair=ix[~ok[ix]]
            for j in range(3):
                fixed[repair,j]=np.interp(t[repair],t[block],x[block,j])
            # Consecutive bad fixes can support each other. Never smooth across
            # an implausible jump left after repair. Keep the same speed bound.
            jumps=np.linalg.norm(np.diff(fixed[ix],axis=0),axis=1)>65*np.diff(t[ix])/1000+8
            parts=np.split(ix,np.flatnonzero(jumps)+1) if recheck else [ix]
            for part in parts:
                if len(part)>=5:
                    filled[part]=~ok[part]
                    groups.append(part)
    return fixed,groups,~ok,filled

def bands(t):
    # D[i,:] = [1/dt_left, -(1/dt_left+1/dt_right), 1/dt_right].
    # dt in seconds, normalized to 1 s. Exact [1,-2,1] on a 1 Hz grid.
    inv=1000./np.diff(t)
    u,w=inv[:-1],inv[1:]
    return u,-u-w,w

def optimum(y,t,lambdas):
    """Solve (I + λ D.T @ D) X = Y for every λ, by banded Cholesky.
    The leading axis is time, second axis λ, final axis E/N/U. No cyclic padding."""
    n=len(y)
    ls=np.asarray(lambdas,dtype=float)[None,:]
    assert (ls>=0).all() and (np.diff(t)>0).all()
    u,v,w=[a[:,None] for a in bands(t)]
    a=np.ones((n,ls.size))
    b=np.zeros_like(a)
    c=np.zeros_like(a)
    a[:-2]+=ls*u*u
    a[1:-1]+=ls*v*v
    a[2:]+=ls*w*w
    b[1:-1]+=ls*u*v
    b[2:]+=ls*v*w
    c[2:]+=ls*u*w
    z=np.broadcast_to((y-y[0])[:,None,:],(n,ls.size,y.shape[1])).copy()
    for i in range(n):
        if i>=2:
            c[i]/=a[i-2]
            z[i]-=c[i,:,None]*z[i-2]
        if i>=1:
            b[i]=(b[i]-c[i]*b[i-1])/a[i-1]
            z[i]-=b[i,:,None]*z[i-1]
        a[i]=np.sqrt(a[i]-b[i]**2-c[i]**2)
        z[i]/=a[i,:,None]
    for i in range(n-1,-1,-1):
        if i+1<n: z[i]-=b[i+1,:,None]*z[i+1]
        if i+2<n: z[i]-=c[i+2,:,None]*z[i+2]
        z[i]/=a[i,:,None]
    return z+y[0]

def selftest():
    rng=np.random.default_rng(24)
    for n in (1,2,3,7,37,103):
        for variable in (True,False):
            t=np.arange(n)*1000
            if variable: t+=rng.integers(-120,120,n)
            y=rng.normal(size=(n,3))
            D=np.diff(np.diff(np.eye(n),axis=0)/(np.diff(t)[:,None]/1000),axis=0)
            L=[0]+GRID
            z=optimum(y,t,L)
            for j,lam in enumerate(L):
                H=np.eye(n)+lam*D.T@D
                np.testing.assert_allclose(z[:,j],np.linalg.solve(H,y),atol=1e-9,rtol=1e-9)
                np.testing.assert_allclose(H@z[:,j],y,atol=1e-8)
    print('240 dense-solver and optimality checks passed',flush=True)

def predict(x,t,groups,windows,lams):
    # Translate and rotate to a single orthonormal local frame. Keep U as well as E,N.
    # Because the same linear smoother acts on all axes, transforming back is lossless.
    anchor=x[groups[0][0]]
    R=basis(*llh(anchor)[:2])
    out=np.full((len(x),1+len(windows)+len(lams),3),np.nan)
    for ix in groups:
        y=(x[ix]-anchor)@R.T
        out[ix,0]=x[ix]
        pref=np.vstack((np.zeros(3),np.cumsum(y,axis=0)))
        k=np.arange(len(y))
        for j,m in enumerate(windows):
            lo=np.maximum(0,k-m//2)
            hi=np.minimum(len(y),k+m//2+1)
            out[ix,j+1]=((pref[hi]-pref[lo])/(hi-lo)[:,None])@R+anchor
        out[ix,1+len(windows):]=optimum(y,t[ix],lams)@R+anchor
    return out

def masks(t,g,valid):
    v=g[:,3]
    head=g[:,4]
    angle=np.abs((np.roll(head,-2)-np.roll(head,2)+180)%360-180)
    regular=np.zeros(len(t),bool)
    regular[2:-2]=np.convolve((np.abs(np.diff(t)-1000)<=200).astype(int),np.ones(4),'valid')==4
    return dict(all=valid,fast=valid&regular&(v>=22)&(angle<5),
                stop=valid&regular&(np.convolve((v<=.5).astype(int),np.ones(5),'same')==5),
                turn=valid&regular&(v>=2)&(angle>=30))

def score(t,points,groups,gt_t,gt,methods,meta,extra=False):
    i,j=np.intersect1d(t,gt_t,assume_unique=True,return_indices=True)[1:]
    ref,B=reference(gt)
    y=points[i]
    valid=np.isfinite(y[:,0,0])
    assert np.isfinite(y).all(axis=(1,2)).tolist()==valid.tolist()
    sets=masks(gt_t,gt,np.isin(gt_t,t[i[valid]]))
    # Errors in instantaneous horizontal plane. Include repaired epochs in scoring.
    err=np.linalg.norm(np.einsum('nij,nkj->nki',B[j,:2],y-ref[j,None,:]),axis=2)
    smooth=np.full(points.shape[:2],np.nan)
    for ix in groups:
        if len(ix)<3: continue
        velocity=np.diff(points[ix],axis=0)/(np.diff(t[ix])[:,None,None]/1000)
        # Project velocity changes onto the horizontal plane of the local WLS frame.
        rot=basis(*llh(points[ix[0],0])[:2])
        smooth[ix[1:-1]]=np.linalg.norm(np.diff(velocity,axis=0)@rot[:2].T,axis=2)
    rows=[]
    for key,flag in sets.items():
        sel=flag[j]
        if not sel.any():continue
        e=err[sel]
        s=smooth[i[sel]]
        q=np.percentile(e,[50,95],axis=0)
        sm=np.sqrt(np.nansum(s*s,axis=0)/np.maximum(np.isfinite(s).sum(0),1))
        sm[~np.isfinite(s).any(0)]=np.nan
        turn=sel&sets['turn'][j]
        tr=np.sqrt(np.mean(err[turn]**2,axis=0)) if turn.any() else np.full(len(methods),np.nan)
        vals=[np.sqrt((e**2).mean(0)),e.mean(0),q[0],q[1],(e<2).mean(0)*100,sm,tr]
        for k,m in enumerate(methods):
            rows.append(dict(**meta,scene=key,method=m,n=len(e),n_smooth=int(np.isfinite(s[:,k]).sum()),
                             **{name:v[k] for name,v in zip(METRICS,vals)}))
    if extra:
        # Return all matched, retained points for reproducible plotting.
        use=j[valid]
        a=ref[use[0]]
        loc=(np.concatenate([ref[use,None,:],y[valid]],axis=1)-a)@B[use[0],:2].T
        np.savez_compressed(OUT/'tracks'/(meta['collection']+'__'+meta['phone']+'.npz'),
            xy=loc,utc=gt_t[use],err=err[valid],speed=gt[use,3],heading=gt[use,4],
            **{k:v[use] for k,v in sets.items()})
    return rows


def save(d,name):
    d.to_csv(OUT/(name+'.csv'),index=False,float_format='%.9g',encoding='utf-8-sig')

def paired(test):
    rng=np.random.default_rng(202312)
    rows=[]
    for scene in SCENES:
        one=test[test.scene==scene]
        for metric in METRICS:
            wide=one.pivot(index=['collection','phone'],columns='method',values=metric)
            wide=wide[['MA','OPT']].dropna()
            if not len(wide):continue
            g=wide.groupby(level=0)
            ids=rng.integers(0,len(g),size=(10000,len(g)))
            # Paired cluster bootstrap. Keep phones from the same recording together.
            totals=g.sum().values[ids].sum(1)
            n=g.size().values[ids].sum(1)
            sign=1 if metric=='within2_pct' else -1
            improvement=sign*(totals[:,1]-totals[:,0])
            ci=np.percentile(improvement/n,[2.5,97.5])
            relci=np.percentile(100*improvement/totals[:,0],[2.5,97.5])
            ma,opt=wide.mean()
            diff=sign*(opt-ma)
            rows.append(dict(scene=scene,metric=metric,tracks=len(wide),clusters=len(g),MA=ma,OPT=opt,
                    gain=diff,low=ci[0],high=ci[1],gain_pct=100*diff/ma,pct_low=relci[0],pct_high=relci[1],
                    wins=int((sign*(wide.OPT-wide.MA)>0).sum())))
    return pd.DataFrame(rows)

def summary(d):
    return d.groupby(['scene','method'],sort=False).agg(tracks=('phone','size'),collections=('collection','nunique'),
        samples=('n','sum'),smooth_samples=('n_smooth','sum'),**{m:(m,'mean') for m in METRICS}).reset_index()

def main(recheck=True):
    selftest()
    (OUT/'tracks').mkdir(exist_ok=True)
    inventory=[]
    ablation=[]
    for split in ['development','holdout']:
        dev=split=='development'
        if dev:
            windows,lams=WIN,GRID
            names=['clean']+['MA'+str(k) for k in WIN]+['L'+str(k) for k in GRID]
        else:
            windows,lams=[mw],[lam]
            names=['clean','MA','OPT']
        rows=[]
        for p in paths():
            folder=p.parent.parent.name
            if (folder[:4]<'2023')!=dev:continue
            meta=dict(collection=folder,phone=p.parent.name)
            z=read(p)
            t,x=z['t'],z['xyz']
            clean,blocks,flag,filled=preprocess(t,x,recheck)
            pred=predict(clean,t,blocks,windows,lams)
            retained=np.isfinite(pred[:,0,0])
            assert np.isfinite(pred[retained]).all()
            if not dev:
                raw=predict(x,t,spans(t),windows,lams)
                ablation+=score(t,raw,spans(t),z['gt_t'],z['gt'],['raw','raw_MA','raw_OPT'],meta)
                # Uncleaned methods on the exact same evaluation times as the main experiment.
                raw[~retained]=np.nan
                pred=np.concatenate([pred,raw],axis=1)
            labels=names if dev else names+['raw','raw_MA','raw_OPT']
            scores=score(t,pred,blocks,z['gt_t'],z['gt'],labels,meta,not dev)
            rows+=scores
            n_match=np.isin(t,z['gt_t'])
            inventory.append(dict(**meta,split=split,epochs=int(z['n_epochs']),wls=len(t),gt=len(z['gt']),
                         matched=n_match.sum(),flagged=flag.sum(),interpolated=filled.sum(),segments=len(blocks),
                         dropped=(~retained).sum(),scored=(retained&n_match).sum(),repaired_scored=(filled&n_match).sum(),
                         **{s:sum(r['n'] for r in scores if r['scene']==s and r['method']=='clean') for s in SCENES[1:]}))
        df=pd.DataFrame(rows)
        save(df,split+'_by_track')
        agg=summary(df)
        save(agg,split)
        if dev:
            overall=agg[agg.scene=='all'].set_index('method').rmse
            mw=min(WIN,key=lambda w:overall['MA'+str(w)])
            lam=min(GRID,key=lambda k:overall['L'+str(k)])
            print('Selected',mw,lam,flush=True)
            (OUT/'selection.txt').write_text(f'{mw} {lam}\n',encoding='utf8')
        else:
            save(paired(df),'paired')
            print(agg[agg.scene=='all'].to_string(index=False))
    save(pd.DataFrame(inventory),'inventory')
    save(pd.DataFrame(ablation),'unclean_by_track')
    save(summary(pd.DataFrame(ablation)),'unclean')

if __name__=='__main__':
    import sys
    if '--initial' in sys.argv:
        OUT=OUT/'initial'
        OUT.mkdir(exist_ok=True)
        main(False)
    else:
        main()

