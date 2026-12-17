# 真实 GPS 轨迹去噪主实验

直接打开 report.html。四张 SVG 图已内嵌，浏览器可离线阅读。主实验报告.md 和 figures/ 下的 PNG 可供课程记录和课件使用。报告文字、图例和案例说明对应本次固定数据；如更换数据或参数，需重新核对这些说明。

## 复现

将 SDC-main 和 sdc2023 并列放置，原始目录结构保留为 sdc2023/train/采集目录/手机型号/。本次运行环境为 Python 3、NumPy 2.3.5 和 pandas 3.0.1。进入 SDC-main 后依次运行下列命令。

~~~sh
python -B experiment.py
python -B validate.py
python -B figures.py
python -B report.py
~~~

- experiment.py 读取 156 条带 GT 的轨迹，执行 240 组稠密求解及残差一致性检查，完成开发集选参、测试、未清洗对照、配对统计。data.py 自动在同级 SDC-input-cache 缓存所需的坐标和时间。原始数据及缓存未打包。
- python -B experiment.py --initial 可单独复现未做插值后速度复核的初版结果，写入 results/initial/。初版与正式版选出的窗口和 λ 相同。
- validate.py 核对所有清洗段的相邻距离和时间间隔，逐条复核保存的位置误差、生成敏感性对照。
- figures.py 生成 SVG，report.py 生成离线报告和 Markdown。可选运行 node render.cjs 生成 2400 × 1400 PNG，需已安装 Playwright 与 Chrome。成品已附 PNG。

## 结果文件

| results 下的文件 | 内容 |
|---|---|
| inventory.csv | 156 条轨迹的划分、匹配数、标记数、插值、保留数、场景点数 |
| selection.txt | 开发集选定的窗口宽度与 λ |
| development.csv、development_by_track.csv | 开发集总体和逐轨迹的五种窗口、十九档 λ 及清洗基线 |
| holdout.csv、holdout_by_track.csv | 测试集四个范围、六种输入与方法的汇总及逐轨迹指标 |
| paired.csv | 采集目录配对重采样，提升值、相对提升率、95% 区间、获胜数 |
| track_gains.csv | 每条测试轨迹分场景的配对 RMSE 和相对降幅 |
| unclean.csv、unclean_by_track.csv | 不清洗直接处理全部匹配点的对照 |
| sensitivity.csv | 只评未插值点、场景至少 30 点、目录等权和所有点合并的对照。n 表示汇总单元数，合并所有点时为 1 |
| tracks/*.npz | 每条测试轨迹保留时刻的局部平面坐标、逐点水平误差、速度、航向和场景掩码 |

场景 all、fast、stop、turn 分别对应全程、高速直行、停车、转弯。各场景先筛选满足条件的时刻，评分时按轨迹等权，不把不同片段拼成连续轨迹。turn_rmse 在 all 和 turn 中有效，其他场景留空。S 需要两个相邻速度，分段边界无定义。P50、P95 为每条轨迹先计算分位数再等权平均。

clean 是清洗后尚未平滑的 WLS，MA 和 OPT 共用 clean。raw、raw_MA、raw_OPT 取清洗前输入，holdout 表按主实验保留时刻评分，unclean 表按全部可匹配时刻评分。开发集 MA3 等表示窗口宽度，L3 等表示 λ。paired 的 gain 为绝对改善值，within2_pct 的 gain 以百分点计；gain_pct 为相对改善百分数，正数表示优化胜出。全程表的 turn_rmse 与转弯表的 rmse 使用相同数据，独立抽样产生的区间端点可能有蒙特卡洛误差。

NPZ 中 xy 的形状为 [时刻, 7, 2]，依次为 GT、clean、MA、OPT、raw、raw_MA、raw_OPT。二维坐标以首个匹配 GT 为原点，单位米，供展示。err 不含 GT 列，基于每个时刻的 GT 局部水平平面计算。utc 单位毫秒。勿跨断采或清洗边界直接对保存的数组做差分，应按 experiment.py 的分段逻辑处理。

