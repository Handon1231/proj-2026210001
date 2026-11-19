# 01 · 课堂汇报：数据可视化与模型拟合

本部分是《数据分析思维》第 4、5 章课堂汇报所用的脚本与幻灯片的整理版，对应两份 PDF：

- [第 4 章 数据可视化 课堂汇报 PDF](slides/数据分析思维_第4章_数据可视化_课堂汇报.pdf)
- [第 5 章 数据拟合模型 课堂汇报 PDF](slides/数据分析思维_第5章_数据拟合模型_课堂汇报.pdf)

四个 notebook 都是独立可运行的演示，彼此不依赖；数据统一放在 `data/`，生成的图统一放在 `figures/`。

## 目录结构

```
01-course-report/
├── README.md
├── requirements.txt
├── notebooks/
│   ├── 4.1_从csv到图.ipynb
│   ├── 4.2_自动坐标轴陷阱.ipynb
│   ├── 5.2_拉格朗日插值.ipynb
│   └── 5.3_方差与总能量.ipynb
├── data/
│   ├── N4_global_four_round_trace.csv
│   ├── energy_axis_trap.csv
│   └── exact_first_peak_summary.csv
├── slides/
│   ├── 数据分析思维_第4章_数据可视化_课堂汇报.pdf
│   └── 数据分析思维_第5章_数据拟合模型_课堂汇报.pdf
└── figures/
    ├── energy_and_variance.png
    └── axis_trap_compare.png
```

## Notebook 一览

| Notebook | 对应章节 | 主要内容 | 关键结论 |
|---|---|---|---|
| [4.1_从csv到图.ipynb](notebooks/4.1_从csv到图.ipynb) | 第 4 章 数据可视化 | 读取 CSV → 基本统计 → 双子图；设置标题、坐标轴、单位、网格、线宽，200 dpi 导出 | 一张图的信息量取决于是否交代了“画的是什么、单位是什么、零点和范围在哪里” |
| [4.2_自动坐标轴陷阱.ipynb](notebooks/4.2_自动坐标轴陷阱.ipynb) | 第 4 章 数据可视化 | 生成仅有 1e-7 量级波动的能量轨迹；对比自动纵轴与从 0 开始的纵轴 | 自动缩放会把微小波动放大成“剧烈振荡”；纵轴范围是可视化叙事的一部分 |
| [5.2_拉格朗日插值.ipynb](notebooks/5.2_拉格朗日插值.ipynb) | 第 5 章 数据拟合与模型 | 用拉格朗日多项式穿过全部数据点，比较插值曲线与真实曲线 | 插值能“完美拟合”训练点，但会振荡、外推爆炸；完美拟合 ≠ 发现规律 |
| [5.3_方差与总能量.ipynb](notebooks/5.3_方差与总能量.ipynb) | 第 5 章 数据拟合与模型 | 对精确对角化汇总数据做 log-log 幂律拟合、线性拟合与 E/N 分析 | $R^2$ 高不代表模型正确；线性模型给出 $E/N\to$ 常数（广延），幂律模型给出 $E/N\to0$（非广延），要结合物理极限判断 |

## 图示

4.1 的输出：能量与方差随时间的演化。

![能量与方差](figures/energy_and_variance.png)

4.2 的对照：自动纵轴把 1e-7 的波动画成“剧烈振荡”，手动从 0 开始则几乎是一条直线。

![自动坐标轴陷阱](figures/axis_trap_compare.png)

## 数据字典

### `data/N4_global_four_round_trace.csv`

N=4 四轮全局协议的一条时间轨迹，共 6001 行数据、3 列。文件开头有两行以 `#` 开头的说明（列名 + 参数备注），notebook 读取时跳过。

| 列名 | 含义 | 单位/范围 |
|---|---|---|
| `t_omega0` | 无量纲时间 $t\omega_0$ | 0 – 4.46×10⁶ |
| `E_battery` | 电池/激发态布居对应的能量 | 0 – 4 |
| `Var_H_B` | 电池部分哈密顿量的方差 | 0 – 2 |

用途：4.1 演示从原始 CSV 到出版级图的完整流程；也可用于说明“先统计、再画图”。

### `data/energy_axis_trap.csv`

4.2 现场生成的对照数据，共 2401 行、2 列：

| 列名 | 含义 |
|---|---|
| `t` | 时间，0 – 12 |
| `E` | 几乎恒定的能量，仅在 1e-7 量级有微小波动 |

4.2 会重新生成并覆盖该文件；保留它是为了让读者无需先跑 notebook 也能查看数据格式。

### `data/exact_first_peak_summary.csv`

精确对角化后“首次峰值”汇总，共 10 行、4 列，包含两种协议（`parallel_dimers`、`global_four_round`）在 N=4、6、8、10、12 下的结果：

| 列名 | 含义 |
|---|---|
| `protocol` | 协议名称 |
| `N` | 自旋/格点数 |
| `mean_var_H_B` | 电池部分哈密顿量方差的均值 |
| `E_peak` | 首次峰值处的能量 |

用途：5.3 的幂律/线性拟合与 E/N 讨论。

## 复现要点

5.3 的主要输出（与 notebook 保存结果一致）：

- 方差–N 的 log-log 幂律：$\alpha \approx 1.872$，$R^2 \approx 0.9955$。
- 总能量线性拟合：$E \approx 0.7745N + 0.5156$，$R^2 \approx 0.9972$。
- 总能量幂律拟合：$E \approx 1.0703N^{0.8854}$，$R^2 \approx 0.9942$。
- 对一条纯直线做幂律拟合也能得到 $R^2 \approx 0.9999$。因此不能只看 $R^2$，还要看 $E/N$ 的渐近行为：线性模型 $E/N\to0.7745$（常数），幂律模型 $E/N\to0$。

## 运行方式

```bash
pip install -r requirements.txt
jupyter lab notebooks/
```

Notebook 会自动定位本部分根目录（含 `data/` 与 `notebooks/` 的目录），因此从 `notebooks/` 或 `01-course-report/` 启动都可以。运行 4.1 和 4.2 会在 `figures/` 中重新生成图片；运行 4.2 会重写 `data/energy_axis_trap.csv`。

## 说明

- 本部分用于课堂演示，重点是数据分析思维：先看数据、再选图、再解释；以及“拟合好”与“模型对”的区别。
- PDF 是课堂汇报幻灯片的静态版本，notebook 是可执行、可修改的配套脚本。
- 课件 PDF 版权归原作者/课程所有，仅用于课程学习。
