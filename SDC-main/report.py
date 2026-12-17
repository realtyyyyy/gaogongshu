"""Build a portable HTML report and a Markdown copy from the saved tables."""
from data import BASE,pd,np
from html import escape

out=BASE/'results'
load=lambda name:pd.read_csv(out/(name+'.csv'))
html=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>真实 GPS 轨迹去噪主实验</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1070px;padding:40px 4% 90px;color:#142e43;background:#fff;font:16px/1.85 "Segoe UI","Microsoft YaHei",sans-serif}
h1{font-size:clamp(26px,4vw,38px);margin:8px 0 22px;line-height:1.45}h2{font-size:24px;border-top:1px solid #c9d7e0;margin:44px 0 14px;padding-top:20px;break-after:avoid}
h3{font-size:18px;margin:24px 0 8px}p{margin:10px 0;color:#334f60}strong{color:#006f61}header{color:#007969;font-weight:600;letter-spacing:1px}
blockquote{border-left:4px solid #007969;padding:14px 20px;background:#eff8f6;margin:18px 0;font-size:18px}
div{overflow:auto;margin:15px 0}table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{text-align:right;padding:8px 11px;border-bottom:1px solid #e2e9ed}td:first-child,th:first-child{text-align:left}
th{background:#e9f1f4;color:#24465a}tr:nth-child(even){background:#f7f9fb}tr.focus{background:#e5f6f1;color:#006f61;font-weight:600}
figure{margin:28px 0 16px;border:1px solid #dce6ea;break-inside:avoid;overflow:auto}svg{width:100%;height:auto;min-width:680px;display:block}pre{overflow:auto;background:#f3f6f8;padding:15px 20px;font:18px/1.6 Cambria,serif}
@media print{body{font-size:12px;padding:0}table{font-size:11px}svg{min-width:0}td,th{padding:4px 6px}div{overflow:visible}h2{margin-top:20px}tr{break-inside:avoid}}
</style><body><header>高级工程数学　 /　 Google Smartphone Decimeter Challenge 2023–2024</header>''']
md=[]
def write(t,tag='p'):
    html.append(f'<{tag}>{escape(t)}</{tag}>')
    md.append({'h1':'# ','h2':'## ','h3':'### ','blockquote':'> ','pre':'    '}.get(tag,'')+t+'\n')
def title(t):write(t,'h2')
def fig(i):
    html.append('<figure>'+(BASE/'figures'/f'fig{i}.svg').read_text(encoding='utf8')+'</figure>')
    md.append(f'![图 {i}](figures/fig{i}.png)\n')
def table(head,rows,highlight=()):
    html.append('<div><table><thead><tr>'+''.join(f'<th>{x}</th>' for x in head)+'</tr></thead><tbody>')
    md.extend(['| '+' | '.join(head)+' |','|'+'---|'*len(head)])
    for row in rows:
        html.append(('<tr class="focus">' if row[0] in highlight else '<tr>')+''.join(f'<td>{x}</td>' for x in row)+'</tr>')
        md.append('| '+' | '.join(map(str,row))+' |')
    md.append('')
    html.append('</tbody></table></div>')

H=load('holdout').set_index(['scene','method'])
P=load('paired').set_index(['scene','metric'])
D=load('development')
write('真实 GPS 轨迹去噪：移动平均与二阶差分凸优化','h1')
write('在 54 条测试轨迹上，三点移动平均的全程水平 RMSE 为 3.759 米，凸优化（λ = 3）为 3.636 米，平均减少 0.123 米。高速直行的改善最大，停车时的精度改善最小。','blockquote')
write('两种方法都使用前后时刻的观测，适用于离线处理。主结果使用相同的清洗输入和评分时刻。每条手机轨迹独立计算指标，再对轨迹等权平均。')
title('1　测试集总体结果')
rows=[]
for k,label in [('rmse','全程 RMSE（米）'),('mae','平均距离 MAE（米）'),('p50','P50（米）'),('p95','P95（米）'),('within2_pct','误差 < 2 米占比'),('smooth','平滑度 S（米/秒）'),('turn_rmse','弯道 RMSE（米）')]:
    p=P.loc['all',k]
    vals=[H.loc[('all',m),k] for m in ['clean','MA','OPT']]
    vals=[f'{v:.2f}%' if k=='within2_pct' else f'{v:.3f}' for v in vals]
    rows.append([label,*vals,f'+{p.gain:.3f} 个百分点' if k=='within2_pct' else f'↓ {p.gain_pct:.2f}%',f'{int(p.wins)}/54'])
table(['指标','清洗后 WLS','三点平均','凸优化','相对移动平均','优化胜出'],rows,['全程 RMSE（米）'])
write('对越小越好的指标，提升率为 (MA − OPT) / MA × 100%，使用未舍入的组均值计算。命中率报告百分点差。P50、P95 是逐轨迹分位数的均值。平滑度 S 越小表示相邻速度变化越小，须与 GT 误差结合解读。')
write('按采集目录配对重采样 10,000 次（种子 202312），全程 RMSE 降幅的 95% 百分位区间为 2.33% 至 4.40%，绝对降幅为 0.086 至 0.169 米。同一目录的手机在重采样时始终一起抽取，保留原有的轨迹权重。区间只描述当前样本和分析规则下的抽样不确定性。')
title('2　三种驾驶场景')
labels={'fast':'高速直行','stop':'停车','turn':'转弯'}
rows=[]; detail=[]
for k,label in labels.items():
    c=H.loc[k,'clean']
    p=P.loc[k,'rmse']
    s=P.loc[k,'smooth']
    rows.append([label,int(c.tracks),f'{int(c.samples):,}',f'{c.rmse:.3f}',f'{p.MA:.3f}',f'{p.OPT:.3f}',f'{p.gain_pct:.2f}%',f'{int(p.wins)}/{int(p.tracks)}'])
    detail.append([label,f'{p.pct_low:.2f}% 至 {p.pct_high:.2f}%',f'{s.MA:.3f}',f'{s.OPT:.3f}',f'{s.gain_pct:.2f}%'])
table(['场景','轨迹','点数','清洗后 WLS','三点平均','凸优化','RMSE 降幅','优化胜出'],rows)
table(['场景','RMSE 降幅 95% 区间','移动平均 S','凸优化 S','S 降幅'],detail)
write('上表的定位误差单位为米，S 单位为米/秒。全程包含其余运动状态。同一条轨迹可贡献不同片段，各场景的轨迹数不能相加。停车时 S 降低 68.48%，RMSE 仅降低 1.23%，说明抑制短时抖动后仍存在位置偏差。')
write('以 GT 标记场景，仅用于评分。要求中心前后各两步的间隔为 0.8 至 1.2 秒。航向差取首尾方向间的最小夹角，处理 0° 与 360° 的环绕。高速直行要求中心速度 ≥ 22 米/秒且航向差 < 5°。停车要求连续五点速度均 ≤ 0.5 米/秒。转弯要求中心速度 ≥ 2 米/秒且航向差 ≥ 30°。弯道保真度以这些位置的水平 RMSE 衡量。')
write('图 1 和图 2 取测试集中按日期排序的首条 Pixel 5 轨迹，每个场景展示其中最长的连续片段。图例中的原始 WLS 为清洗前观测。')
fig(1);fig(2)
title('3　参数选择与误差分布')
write('从本地 train 目录按采集年份拆分。2020 至 2022 年的 41 个目录、102 条轨迹用于调参。2023 年的 24 个目录、54 条轨迹用于测试。官方 test 缺少 GT，未参与评估。选参按开发集平均全程 RMSE 最低确定，所有场景共用同一对参数。')
fig(3)
write('三点平均在五个窗口中表现最好。凸优化的全程最优档为 λ = 3，弯道最优档为 λ = 1。λ 从 3 增到 100 时，开发集 S 继续减小，但弯道 RMSE 从 2.660 米增到 7.918 米。')
fig(4)
write('箱线图显示每条轨迹的 RMSE。最难的一条测试轨迹来自 2023-09-06-00-01-us-ca-routen 的 sm-g955f，凸优化后全程 RMSE 仍为 10.315 米。弯道上仅 40 条轨迹胜出，因此整体改善不能保证每处转弯都更准确。')
title('4　异常处理与覆盖率')
write('每个时间戳只保留一个有限的 WLS 解。坐标提取、异常判断、插值、分段与平滑均不使用 GT。正式评分以 utcTimeMillis 和 UnixTimeMillis 严格匹配，不根据误差大小删点。')
table(['数据组','轨迹','GT 点','匹配 WLS','异常标记','插值后评分','最终评分','有效段'],[
 ['开发集',102,'171,715','171,672',583,285,'171,331',157],
 ['测试集',54,'79,956','79,917','2,300',875,'78,373',209]])
write('异常标记按 WLS 时间轴统计。测试集 79,917 个匹配点中保留 98.07%，其中 875 点是短缺口插值结果。被分段规则排除的 1,544 点包含部分过短片段的正常点。受影响最大的是 2023-09-06-18-04-us-ca 的 sm-s908b，仅保留 541 / 1,427 个匹配点。')
write('① 在 WGS84 下剔除绝对椭球高超过 1,000 米的解。对每点检查前后各三个邻点，至少两个邻点须在 3.1 秒内且三维距离 ≤ 65Δt + 8 米。阈值针对本批车辆数据，山地或不同采样频率下需复核。')
write('② 若左右有效邻点的总间隔 ≤ 2.2 秒且距离 ≤ 60Δt + 5 米，中心位置偏离二者线性插值超过 25 米则标记为尖峰。原始观测间隔 > 1.5 秒直接分段。段内仅当两个可靠端点相隔 ≤ 3.1 秒时，按时间线性补齐中间已标记的点，不做外推。')
write('③ 初版处理后发现相邻异常解能互相提供支持。检查过首轮结果后，增加插值后的相邻距离复核，按同一 65Δt + 8 米阈值切段，最终只保留至少五个点的段。此修订仅使用 WLS，两种方法共用。测试集已用于质量检查，仍需新批次数据独立复核。')
write('④ 用每段或每条轨迹的局部米制坐标计算。平滑对东、北、天三轴分别使用同一线性算子，转换回 ECEF 后，取估计与 GT 的差在各时刻 GT 切平面上的东、北分量，计算水平距离。GT 高度按椭球高解释。')
title('5　稳健性与未清洗对照')
table(['全程评分条件','移动平均 RMSE（米）','凸优化 RMSE（米）','降幅'],[
 ['初版清洗，未复核残余跳变','3.942','3.824','3.01%'],
 ['最终清洗，同一批评分点','3.759','3.636','3.28%'],
 ['评分排除插值点','3.733','3.608','3.34%'],
 ['每个采集目录等权','3.705','3.594','2.99%'],
 ['汇总所有点再计算 RMSE','3.969','3.844','3.15%']])
write('初版有 78,385 个匹配评分点，复核后减少 12 个，参数选择未变。仅保留至少 30 个场景点的轨迹时，高速直行的降幅为 6.46%（24 条），停车为 1.23%（54 条），弯道为 1.94%（53 条）。')
write('极端跳变会污染邻近点。使用清洗前的完整序列作为输入，仅在主实验相同的 78,373 个时刻评分，原始 WLS、移动平均、凸优化的轨迹平均 RMSE 分别为 1,440.09、1,035.99、962.59 米。这些均值受极端异常轨迹支配。未清洗且使用全部 79,917 个匹配点的结果另见 results/unclean.csv。')
title('6　数学模型与实现核验')
write('移动平均采用居中奇数窗口，两端只平均段内可用点。凸优化以 Y 表示清洗后的局部米制坐标，逐段最小化以下目标。')
write('F(X) = ‖X − Y‖²_F + λ ‖DX‖²_F     →     (I + λDᵀD) X = Y','pre')
write('在 1 秒等间隔数据上，D 的每一行是连续三点上的 (1, −2, 1)。其他间隔按秒计算相邻速度之差，系数为 (1/Δt₁, −1/Δt₁ − 1/Δt₂, 1/Δt₂)。λ ≥ 0 时系数矩阵严格正定。程序按行累加 DᵀD 的三个下三角带，带状 Cholesky 分解后前代、回代求唯一解，全程不显式求逆。')
write('用 6 种长度、等间隔与非等间隔、20 个 λ（含 0）共 240 组样例，与显式构造 D 的稠密线性求解器对照，并检查正规方程残差。全部通过。')
write('平滑度 S 为段内水平相邻速度差的均方根，按中心点归入场景，不跨缺口。1 秒采样时与二阶位置差分的数值一致。各段使用段首局部水平面。测试集中共有 77,977 个可计算 S 的中心点。')
title('附表　开发集参数扫描')
rows=[]
for _,r in D[D.scene=='all'].iterrows():
    name='清洗后 WLS' if r.method=='clean' else ('窗口 '+r.method[2:] if r.method.startswith('MA') else 'λ = '+r.method[1:])
    rows.append([name,f'{r.rmse:.4f}',f'{r.turn_rmse:.4f}',f'{r.smooth:.4f}'])
table(['方法或参数','全程 RMSE（米）','弯道 RMSE（米）','S（米/秒）'],rows,['窗口 3','λ = 3'])
write('本实验使用用户提供的 SDC 2023–2024 数据。上述结果仅涉及所列采集批次和设备，不适用于推断所有手机或所有道路的定位精度。')
(BASE/'report.html').write_text('\n'.join(html)+'</body></html>',encoding='utf8')
(BASE/'主实验报告.md').write_text('\n'.join(md),encoding='utf8')

