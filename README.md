# 高级工程数学 · GPS 轨迹去噪

利用二阶差分凸二次优化平滑手机 GNSS 轨迹，比较移动平均与凸优化在高速直行、停车和转弯时的表现。

[主实验报告](SDC-main/主实验报告.md) · [实验结果表格](SDC-main/results/) · [高清图片与矢量图](SDC-main/figures/) · [核心算法](SDC-main/experiment.py) · [模拟演示](GPS-demo/README.md)

## 主要结果

在 Google Smartphone Decimeter Challenge 2023–2024 的带真值数据中，以 2020 至 2022 年的 102 条手机轨迹选参，用 2023 年的 54 条手机轨迹测试。两种方法共用清洗后的 78,373 个定位点。按轨迹分别计算指标，再等权平均。

| 评价指标 | 三点移动平均 | 凸优化 λ = 3 | 降幅 |
|---|---:|---:|---:|
| 全程水平 RMSE（米） | 3.759 | 3.636 | 3.28% |
| 高速直行 RMSE（米） | 3.075 | 2.888 | 6.08% |
| 停车 RMSE（米） | 4.608 | 4.551 | 1.23% |
| 转弯 RMSE（米） | 3.258 | 3.184 | 2.30% |
| 相邻水平速度差的均方根（米/秒） | 1.595 | 0.848 | 46.81% |

两种方法都使用前后时刻的观测，适用于离线处理。初轮检查后补充了插值后的异常跳变复核，初版结果与敏感性分析见[完整报告](SDC-main/主实验报告.md)。

![开发集的平滑参数与定位误差](SDC-main/figures/fig3.png)

## 运行与复现

- 下载仓库后，双击 [GPS-demo/index.html](GPS-demo/index.html) 可离线运行模拟实验。双击 [SDC-main/report.html](SDC-main/report.html) 可离线阅读含四张图的主实验报告。
- [SDC-audit](SDC-audit/) 包含数据检查和早期三条 Pixel 5 轨迹的试算。主实验使用 [SDC-main](SDC-main/) 中的程序和参数。
- 复现实验需要自行准备 Google Smartphone Decimeter Challenge 2023–2024 数据。将训练数据放到仓库根目录的 `sdc2023/train/采集目录/手机型号/`，每个手机目录需有 `device_gnss.csv` 和 `ground_truth.csv`。仓库不包含原始数据、输入缓存及逐点 NPZ 文件，运行实验后会生成缓存和逐点结果。
- 推荐使用 Python 3.11 或 3.12。进入仓库根目录运行以下命令。

```sh
python -m pip install -r requirements.txt
cd SDC-main
python -B experiment.py
python -B validate.py
python -B figures.py
python -B report.py
```

[复现说明与表格字段](SDC-main/README.md) 介绍了数值验证、补充实验和可选的 PNG 导出步骤。
