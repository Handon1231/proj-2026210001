# 数据分析思维 · 期末项目

本仓库是《数据分析思维》课程的期末项目，包含两个**相互独立、可单独运行**的部分：

| 部分 | 内容 | 载体 |
|---|---|---|
| [01-course-report](01-course-report/) | 第 4、5 章课堂汇报：从 CSV 到图、坐标轴陷阱、拉格朗日插值、方差与总能量 | 4 个 Jupyter Notebook + 2 份汇报 PDF + 3 份数据 |
| [02-quantum-dot-hom-reproduction](02-quantum-dot-hom-reproduction/) | 量子点级联双光子 HOM 干涉文献复现（PRL 2026） | 主复现 Notebook + 原始数据 + 论文 + 可复用分析模块 |

两部分共享仓库根目录的说明、许可证与忽略规则，但依赖和运行方式彼此独立。第二部分有更详细的独立说明，见 [02-quantum-dot-hom-reproduction/README.md](02-quantum-dot-hom-reproduction/README.md)。

## 项目结构

```
data-analysis-final-project/
├── README.md                        # 本文件：总览
├── LICENSE                          # MIT（数据与论文除外）
├── .gitignore
├── requirements.txt                 # 一次安装两部分依赖
│
├── 01-course-report/                # 第一部分：课堂汇报
│   ├── README.md                    # 部分说明、数据字典、结论
│   ├── requirements.txt
│   ├── notebooks/
│   │   ├── 4.1_从csv到图.ipynb
│   │   ├── 4.2_自动坐标轴陷阱.ipynb
│   │   ├── 5.2_拉格朗日插值.ipynb
│   │   └── 5.3_方差与总能量.ipynb
│   ├── data/
│   │   ├── N4_global_four_round_trace.csv
│   │   ├── energy_axis_trap.csv
│   │   └── exact_first_peak_summary.csv
│   ├── slides/
│   │   ├── 数据分析思维_第4章_数据可视化_课堂汇报.pdf
│   │   └── 数据分析思维_第5章_数据拟合模型_课堂汇报.pdf
│   └── figures/                     # notebook 生成的图
│
└── 02-quantum-dot-hom-reproduction/ # 第二部分：文献复现
    ├── README.md                    # 复现细节、公式、结果表
    ├── requirements.txt
    ├── data/raw/                    # Zenodo 原始 Excel
    ├── paper/                       # PRL 论文 PDF（含补充材料）
    ├── notebooks/HOM_reproduction.ipynb
    ├── src/hom_analysis.py          # 数据读取、可见度、误差、Purcell 模型
    └── figures/                     # 复现图与 summary CSV
```

## 成果预览

第一部分：从 CSV 到图，以及“自动坐标轴”造成的视觉陷阱。

![从 CSV 到图](01-course-report/figures/energy_and_variance.png)

![自动坐标轴陷阱](01-course-report/figures/axis_trap_compare.png)

第二部分：量子点级联中 X/XX 寿命随腔失谐的变化，以及 HOM 可见度与寿命比的普适关系。

![Purcell 效应复现](02-quantum-dot-hom-reproduction/figures/fig2_lifetime.png)

![HOM 普适关系复现](02-quantum-dot-hom-reproduction/figures/fig4_visibility_ratio.png)

## 快速开始

环境要求：Python ≥ 3.10。

```bash
git clone <your-repo-url>
cd data-analysis-final-project
pip install -r requirements.txt
jupyter lab
```

只运行其中一部分时，也可以单独安装：

```bash
# 第一部分：课堂汇报
pip install -r 01-course-report/requirements.txt
jupyter lab 01-course-report/notebooks/

# 第二部分：文献复现
pip install -r 02-quantum-dot-hom-reproduction/requirements.txt
jupyter lab 02-quantum-dot-hom-reproduction/notebooks/HOM_reproduction.ipynb
```

> GitHub 上直接查看 notebook 时，图、数值和表格来自已保存的输出；`ipywidgets` 交互控件需要在本地 Jupyter 中运行。第二部分从头到尾执行一次即可重新生成全部图与数值。

## 两部分概要

### 01 课堂汇报：可视化与模型拟合

- **4.1 从 CSV 到图**：用 `numpy.genfromtxt` 读取 N=4 四轮全局协议轨迹，完成最小值/最大值/均值/标准差统计，并画出能量与方差随时间的演化。强调坐标轴标签、单位、网格、线宽和 200 dpi 导出。
- **4.2 自动坐标轴陷阱**：同一组数据，Matplotlib 自动纵轴只显示 1e-7 量级的波动，看起来“剧烈振荡”；手动把纵轴设为从 0 开始，才能看出真实幅度。结论：画图前先问“零点在哪里”。
- **5.2 拉格朗日插值**：插值多项式严格穿过每个数据点，但会振荡和外推爆炸。结论：完美拟合训练点不等于发现规律，不要外推。
- **5.3 方差与总能量**：方差随 N 近似幂律增长（α≈1.87，log-log R²≈0.996）；总能量用线性与幂律拟合的 R² 都超过 0.99。用 E/N 的极限区分“广延/非广延”：线性模型 E/N→常数，幂律模型 E/N→0。结论：R² 高不代表模型正确，要看物理极限和机制。

### 02 文献复现：量子点级联 HOM 干涉

从 Zenodo 公开数据复现 PRL **137**, 073603 (2026) 的主要结果：

- Purcell 因子：$F_P(XX)=6.88$、$F_P(X)=11.22$（论文 6.9、11.2）。
- HOM 可见度：3(b) $93.9\pm2.0\%$、3(e) $11.5\pm2.4\%$、3(f) $15.6\pm0.7\%$，与论文一致；3(c) 为 $69.8\pm5.9\%$，差异来自公开数据未包含背景记录，notebook 第 5.3 节做了定量说明。
- 寿命比–可见度普适关系：33 个点对 Eq. (1) 的 RMSE 为 0.028。

详细公式、误差传播、交互控件和数据字典见 [第二部分 README](02-quantum-dot-hom-reproduction/README.md)。

## 数据与文献来源

- 第一部分数据为课程汇报所用的模拟/轨迹数据，列定义见 [01-course-report/README.md](01-course-report/README.md)。
- 第二部分原始数据来自 [Zenodo record 21164931](https://zenodo.org/records/21164931)（CC BY 4.0）；论文 PDF 仅用于学术复现，版权归 APS/作者所有。

## 许可证

代码采用 MIT License，见 [LICENSE](LICENSE)。第二部分原始数据采用 CC BY 4.0；论文 PDF 与第一部分课件 PDF 的版权归原权利人所有，仅用于课程学习与学术复现。
