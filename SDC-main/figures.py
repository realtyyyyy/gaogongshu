"""Generate the four SVG publication figures from saved main-experiment results."""
from data import np,pd,BASE
from html import escape

OUT=BASE/'results'
FIG=BASE/'figures'
FIG.mkdir(exist_ok=True)
df=pd.read_csv(OUT/'holdout_by_track.csv')
dev=pd.read_csv(OUT/'development.csv')
example=next((OUT/'tracks').glob('2023-03*__pixel5.npz'))
z=dict(np.load(example))
assert np.all(np.diff(z['utc'])==1000)
ink='#152e42';gray='#50687a';grid='#dce6ec';green='#007969';blue='#3859b7';orange='#d17b36'
pal=[ink,orange,blue,green]
s=[]
def text(x,y,t,size=17,color=ink,weight=400,align='start'):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{align}">{escape(str(t))}</text>')
def line(x,y,r,b,c=grid,w=1,dash=''):
    s.append(f'<line x1="{x}" y1="{y}" x2="{r}" y2="{b}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash or "none"}"/>')
def dot(x,y,r,c=ink,o=1,stroke="none"):
    s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}" opacity="{o}" stroke="{stroke}" stroke-width="1.3"/>')
def rect(x,y,w,h,c,edge="none",o=1):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{edge}" stroke-width="2" fill-opacity="{o}"/>')
def path(x,y,c,w=3,dash='',op=1):
    pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in zip(x,y))
    s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="{w}" opacity="{op}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash or "none"}"/>')
def start(no,title,sub):
    s.clear()
    s.append('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" font-family="Arial, Microsoft YaHei, sans-serif">')
    rect(0,0,1200,700,'white')
    text(42,53,f'{no:02}',28,green,700)
    line(97,29,97,57,grid,2)
    text(118,53,title,29,ink,700)
    text(43,89,sub,17,gray)
    line(42,110,1158,110)
def end(no,note):
    line(42,642,1158,642)
    text(43,677,note,16,gray)
    (FIG/f'fig{no}.svg').write_text(''.join(s)+'</svg>',encoding='utf8')
def legend(keys,x,y,steps):
    for (name,c,d),step in zip(keys,steps):
        line(x,y-6,x+34,y-6,c,3.5,d)
        text(x+44,y,name,16)
        x+=step
def axes(box,xrange,yrange,xt,yt,log=False):
    l,t,r,b=box
    convert=np.log10 if log else np.asarray
    mn,mx=convert(xrange)
    X=lambda a:l+(r-l)*(convert(a)-mn)/(mx-mn)
    Y=lambda a:b-(b-t)*(np.asarray(a)-yrange[0])/(yrange[1]-yrange[0])
    rect(l,t,r-l,b-t,'#f8fafb')
    for a in xt:
        xx=X(a)
        line(xx,t,xx,b)
        text(xx,b+24,f'{a:g}',15,gray,400,'middle')
    for a in yt:
        yy=Y(a)
        line(l,yy,r,yy)
        text(l-13,yy+5,f'{a:g}',15,gray,400,'end')
    return X,Y
def longest(key):
    i=np.flatnonzero(z[key])
    return max(np.split(i,np.where(np.diff(i)>1)[0]+1),key=len)
keys=[('GT 真值',ink,'7 5'),('原始 WLS',orange,''),('三点平均',blue,'9 4'),('凸优化 λ = 3',green,'')]
def routes(X,Y,points,overview=False):
    for i,k in [(1,4),(2,2),(3,3),(0,0)]:
        a,b=points[:,k].T
        path(X(a),Y(b),pal[i],([1.6,4.8,3.7,2.6] if overview else [3.2,2,3,3.7])[i],keys[i][2],.85 if i==1 else 1)
        if not overview:
            for x,y in zip(X(a),Y(b)):dot(x,y,3.8 if i!=1 else 3.1,pal[i],stroke='white')
def fig1():
    start(1,'同一段车程中的高速直行、停车与转弯','2023-03-08-21-34-us-ca-mtv-u   /   Pixel 5     ·     1,102 个时刻     ·     上图为整条轨迹，下图为两个连续片段的水平误差')
    text(43,145,'全程轨迹  /  北向与东向距离（千米）',18,ink,600)
    legend(keys,542,144,[125,147,145,180])
    X,Y=axes((90,168,1140,368),(-.25,8.15),(-1.1,.5),range(9),[-1,-.5,0,.5])
    routes(X,Y,z['xy']/1000,True)
    for key,name,dx,dy in [('fast','高速直行',-90,-73),('stop','停车',-50,-120),('turn','转弯',4,-80)]:
        idx=longest(key)
        p=z['xy'][idx[len(idx)//2],0]/1000
        x,y=X(p[0]),Y(p[1])
        line(x,y,x+dx,y+dy,gray,1.6)
        dot(x,y,5,ink,stroke='white')
        text(x+dx,y+dy-8,name,16,ink,600,'middle')
    for l,key,title,upper in [(86,'fast','高速直行',6),(660,'stop','停车',8)]:
        i=longest(key)
        text(l,435,f'{title}   /   第 {i[0]}–{i[-1]} 秒',19,ink,600)
        text(l+475,435,'水平误差（米）',15,gray,400,'end')
        ticks=np.arange(i[0],i[-1]+1,11)
        X,Y=axes((l,454,l+475,602),(i[0],i[-1]),(0,upper),ticks,range(0,upper+1,2))
        for m,c in enumerate([3,1,2],1):
            path(X(i),Y(z['err'][i,c]),pal[m],2.6 if m>1 else 1.9,keys[m][2])
    end(1,'局部坐标原点为首个 GT 点。全程图中米级差异几乎重叠。下图横轴为相对起点的秒数，停车时仍可见持续的位置偏差。')

def fig2():
    start(2,'弯道放大图与逐秒定位误差','与图 1 同一车程   /   最长连续弯道片段及其前后各 1 秒     ·     圆点表示每秒采样位置')
    legend(keys,44,149,[144,167,163,180])
    i=longest('turn')
    u=np.arange(i[0]-1,i[-1]+2)
    p=z['xy'][u]-z['xy'][i[len(i)//2],0]
    print('zoom bounds:',p[:,[0,4,2,3]].min((0,1)),p[:,[0,4,2,3]].max((0,1)))
    text(85,198,'北向距离（米）',16,gray)
    X,Y=axes((85,216,685,596),(-28,5),(-9.4,11.5),range(-25,6,5),range(-8,12,4))
    routes(X,Y,p)
    text(684,198,'横轴为东向距离（米）',16,gray,400,'end')
    text(746,195,'GT 标记的转弯区间',21,ink,600)
    text(746,228,f'第 {i[0]}–{i[-1]} 秒，共 {len(i)} 个评分点',17,gray)
    e=(np.mean(z['err'][i]**2,axis=0))**.5
    for j,(label,col,k) in enumerate([('原始 WLS',orange,3),('三点平均',blue,1),('凸优化',green,2)]):
        y=273+46*j
        text(745,y,label,17,col,600)
        rect(850,y-14,47*e[k],13,col)
        text(1145,y,f'{e[k]:.3f} 米',17,ink,600,'end')
    text(746,420,'逐秒水平误差（米）',16,gray)
    X,Y=axes((772,443,1135,596),(i[0],i[-1]),(0,8),i,range(0,9,2))
    for j,k in enumerate([3,1,2],1):
        path(X(i),Y(z['err'][i,k]),pal[j],2.8,keys[j][2])
        for x,y in zip(X(i),Y(z['err'][i,k])):dot(x,y,3.5,pal[j])
    end(2,'左图以转弯中间时刻的 GT 为原点，东、北等比例显示。右侧条形为本段 RMSE，折线横轴为秒。全体轨迹结果见图 4。')


def fig3():
    start(3,'全程误差在 λ = 3 时最低，弯道误差在 λ = 1 时最低','开发集   /   102 条手机轨迹，19 档 λ     ·     每条轨迹先计算 RMSE，再等权平均     ·     横轴使用对数刻度')
    legend([('全程',green,''),('弯道',blue,'7 4')],44,150,[120,120])
    text(1155,150,'纵轴为平均水平 RMSE（米）',16,gray,400,'end')
    d=dev[(dev.scene=='all')&dev.method.str.startswith('L')]
    lam=d.method.str.slice(1).astype(float).to_numpy()
    for zoom in [False,True]:
        if zoom:
            text(710,204,'局部放大   /   λ 从 0.1 到 10',19,ink,600)
            X,Y=axes((725,232,1135,578),(.1,10),(2.45,3.35),[.1,.3,1,3,10],[2.5,2.7,2.9,3.1,3.3],True)
            mask=(lam>=.1)&(lam<=10)
        else:
            text(78,204,'完整扫描   /   λ 从 0.001 到 1000',19,ink,600)
            X,Y=axes((80,232,615,578),(.001,1000),(0,22),[.001,.01,.1,1,10,100,1000],[0,5,10,15,20],True)
            mask=lam>0
            rect(X(.1),Y(22),X(10)-X(.1),346,green,'none',.055)
        for col,c,dash in [('rmse',green,''),('turn_rmse',blue,'7 4')]:
            y=d[col].to_numpy()
            path(X(lam[mask]),Y(y[mask]),c,3.2,dash)
            for x1,y1 in zip(X(lam[mask]),Y(y[mask])):dot(x1,y1,4,c,stroke='white')
            if zoom:
                j=np.argmin(y)
                xx,yy=X(lam[j]),Y(y[j])
                dot(xx,yy,6,c,stroke='white')
                text(xx-4,yy-19,f'λ={lam[j]:g}  ·  {y[j]:.3f} m',16,c,700,'middle')
        text(X(1 if zoom else 1),628,'平滑强度 λ',15,gray,400,'middle')
    end(3,'按全程 RMSE 选择参数，两种方法均只在开发集调参。继续增大 λ 会削弱转向，λ = 100 时弯道 RMSE 已升至 7.918 米。')

def fig4():
    start(4,'凸优化降低了典型误差，个别轨迹仍有较大偏差','2023 年测试集   /   24 个采集目录，54 条手机轨迹     ·     每个散点代表一条轨迹的水平 RMSE（米）')
    rng=np.random.default_rng(2401)
    for l,key,title in [(83,'all','全程'),(659,'turn','弯道')]:
        text(l,157,title+'误差分布',21,ink,600)
        text(l+475,157,'数字为中位数（米）',15,gray,400,'end')
        X,Y=axes((l,189,l+475,555),(0,3),(0,14),[],range(0,15,2))
        for j,(name,c,caption) in enumerate([('clean',orange,'清洗后 WLS'),('MA',blue,'三点平均'),('OPT',green,'凸优化')]):
            v=df[(df.method==name)&(df.scene==key)].rmse.values
            a,m,b=np.percentile(v,[25,50,75])
            inside=v[(v>=a-1.5*(b-a))&(v<=b+1.5*(b-a))]
            x=X(j+.5)-13
            line(x,Y(inside.min()),x,Y(inside.max()),c,2)
            for f in [inside.min(),inside.max()]:line(x-11,Y(f),x+11,Y(f),c,2)
            rect(x-24,Y(b),48,Y(a)-Y(b),c,c,.19)
            line(x-24,Y(m),x+24,Y(m),ink,3)
            for y in v:dot(x+rng.uniform(34,63),Y(y),3,c,.56)
            text(x+13,582,caption,16,ink,500,'middle')
            text(x+13,611,f'{m:.3f}',20,c,700,'middle')
    end(4,'箱体表示第 25 至 75 百分位，中线为中位数，须线延伸到 1.5 倍四分位距内的最远观测。右侧散点保留全部极端值。')

if __name__=='__main__':
    fig1(); fig2(); fig3(); fig4()

