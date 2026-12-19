# 数据分析思维 · 期末项目：量子点级联双光子 HOM 干涉复现

从公开原始数据出发，复现 **PRL 137, 073603 (2026)** 关于量子点双激子级联中"不可分辨光子"的实验结果。全部计算与交互演示在 [`notebooks/HOM_reproduction.ipynb`](notebooks/HOM_reproduction.ipynb) 中完成，拓展与交叉验证的纯计算部分在 [`src/extension.py`](src/extension.py)。完整分析报告见 [`report/期末报告.md`](report/期末报告.md)。

## 论文与数据

- **论文**：T. L. Baltisberger, F. Salusti, M. R. Hogg *et al.*, *Indistinguishable Photons from a Two-Photon Cascade*, Phys. Rev. Lett. **137**, 073603 (2026). arXiv:2512.16617（含补充材料）。
- **数据**：[Zenodo record 21164931](https://zenodo.org/records/21164931)，CC BY 4.0，928 KB，包含论文 Fig. 2–4 的原始数值。
- 论文 PDF 已放在 [`paper/`](paper)，原始 Excel 数据在 [`data/raw/`](data/raw)。

## 主要结果

| 复现项 | 论文值 | 本复现值 | 说明 |
|---|---|---|---|
| Purcell 因子 $F_P(XX)$ | 6.9 | **6.88** | 由 2(b) 的裸 XX 寿命与 2(a) 的最短 XX 寿命之比得到 |
| Purcell 因子 $F_P(X)$ | 11.2 | **11.22** | 由 2(a) 的裸 X 寿命与 2(b) 的最短 X 寿命之比得到 |
| Fig. 3(b) $V_{\rm HOM}$ | $94\pm2\%$ | **$94.8\pm2.0\%$** | 高光通量，增强并收集 XX |
| Fig. 3(c) $V_{\rm HOM}$ | $82\pm6\%$ | **$78.5\pm4.8\%$** | 扣背景后 0.5σ 一致（不扣背景为 69.8%），见 §7 |
| Fig. 3(e) $V_{\rm HOM}$ | $12\pm3\%$ | **$11.8\pm2.4\%$** | 低光通量，增强 X、收集 XX |
| Fig. 3(f) $V_{\rm HOM}$ | $15\pm1\%$ | **$15.9\pm0.7\%$** | 高光通量，增强并收集 X |
| Fig. 4 与 Eq. (1) 的 RMSE | — | **0.028** | 33 个点，跨两个数量级的寿命比 |
| 直方图 vs Fig. 4 的交叉验证 | — | **四配置最大偏差 0.7σ** | 两条独立数据路径自洽，见 §8 |
| Eq. (1) 的自由参数检验 | $(A,\beta)=(1,1)$ | **$A=0.987\pm0.009$，$\beta=0.970\pm0.030$** | 无需修正原式，见 §8.2 |

![Fig. 2 复现](figures/fig2_lifetime.png)

## 复现内容

1. **Fig. 2（Purcell 效应）**：画出 X、XX 寿命随腔失谐的变化；从两个面板互为"远失谐参考"，按 $F_P=\tau_{\rm bare}/\tau_{\rm on\hbox{-}res}$ 得到 6.88 与 11.22；用论文 Eq. (2)–(3) 的单模洛伦兹模型做有效拟合（RMSE ≈ 4 ps），并讨论第二个腔模造成的偏差。
2. **Fig. 3（HOM 可见度）**：复现四个面板的原始符合计数直方图；按补充材料 4.2 节的定义计算 $V_{\rm raw}=1-n_\parallel/n_\perp$（高光通量）或 $1-2n_\parallel$（低光通量），再用 $(1-\epsilon)^{-2}(1+2g^{(2)}(0))(R^2+T^2)/(2RT)$ 修正得到 $V_{\rm HOM}$。3(c) 的背景不再当作自由参数，而由 §7 的峰间谷区独立估计。
3. **Fig. 4（普适关系）**：把 33 个 $( \tau_{XX}/\tau_X, V)$ 点与 Eq. (1) 的无参数曲线 $V=1/(1+\tau_{XX}/\tau_X)$ 对比，并复现两个插图。
4. **交互演示**：`ipywidgets` 滑块可调 Purcell 模型的 $g,\kappa,\tau_{\rm bare}$、HOM 积分窗口/参考峰/背景、以及寿命比到可见度的 Eq. (1) 计算。
5. **拓展与交叉验证**（`src/extension.py`）：用双模 Purcell 模型解释 Fig. 2(a) 的不对称（残差 3.8 → 1.8 ps）；从谷区估计背景，使 3(c) 回到 0.5σ；把直方图结果与 Fig. 4 的 `Main_plot` 逐点比对；用自由参数 $A,\beta$ 检验 Eq. (1)。

![Fig. 4 复现](figures/fig4_visibility_ratio.png)

![背景的独立估计](figures/fig5_background_estimate.png)

![直方图与 Fig. 4 的交叉验证](figures/fig6_cross_validation.png)

## 项目结构

```
data-analysis-final-project/
├── data/
│   ├── raw/                    # 原始 Excel（CC BY 4.0）
│   │   ├── Figure_2.xlsx
│   │   ├── Figure_3.xlsx
│   │   └── Figure_4.xlsx
│   └── README.md               # 数据字典与来源
├── paper/                      # 论文 PDF（arXiv 版含补充材料；PRL 版）
├── notebooks/
│   └── HOM_reproduction.ipynb  # 主复现 notebook（含交互控件、拓展与交叉验证）
├── report/
│   └── 期末报告.md             # 完整分析报告（Markdown，可导出 PDF）
├── src/
│   ├── __init__.py
│   ├── hom_analysis.py         # 数据读取、窗口积分、可见度、误差、修正、模型
│   └── extension.py            # 双模 Purcell 模型、背景估计、交叉验证、Eq. (1) 检验
├── figures/                    # notebook 生成的图与汇总 CSV
├── requirements.txt
├── LICENSE
└── README.md
```

## 快速开始

```bash
git clone <this-repo>
cd data-analysis-final-project
pip install -r requirements.txt
jupyter notebook notebooks/HOM_reproduction.ipynb
```

从头到尾运行即可复现全部图与数值。也可以命令行执行：

```bash
jupyter nbconvert --to notebook --execute --inplace \
  notebooks/HOM_reproduction.ipynb
```

在 GitHub 上直接查看 notebook 时，静态图与数值表已保存在 notebook 输出中；交互控件需要在本地 Jupyter 中运行。

## 方法要点

**可见度与寿命比**（论文 Eq. (1)）：

$$
V=\frac{1}{1+\tau_{XX}/\tau_X}.
$$

**Purcell 修正的寿命**（Eq. (2)–(3)）：

$$
\frac{1}{\tau}=\frac{1}{\tau_{\rm bare}}+\frac{g^2\kappa}{(\omega-\omega_{\rm cav})^2+(\kappa/2)^2}.
$$

**HOM 归一化**：取 $\tau=0$ 附近 13.1 ns 窗口的中心计数，除以 10 个边峰（$k=\pm2,\dots,\pm6$）在同一宽度窗口内的平均计数，得到 $n_\parallel$；交叉偏数据给出 $n_\perp$。高光通量用 $V_{\rm raw}=1-n_\parallel/n_\perp$，低光通量用 $V_{\rm raw}=1-2n_\parallel$。

**装置与纯度修正**：

$$
V_{\rm HOM}=(1-\epsilon)^{-2}(1+2g^{(2)}(0))\frac{R^2+T^2}{2RT}V_{\rm raw},
$$

其中 $1-\epsilon=98.5\pm1\%$，$R:T=0.525:0.475$，$g^{(2)}(0)$ 取补充材料 Fig. S4 的面板对应值（2.3%、1.1%、2.1%、0.8%）。

**背景的独立估计**（notebook §7）：远离峰中心的谷区只剩背景。把计数按"离最近峰中心的距离"分箱，在平坦段取平均作为每 bin 背景 $b$，中心峰与边峰同时扣除；$b$ 的误差用 $\pm\sigma_b$ 重算 $V_{\rm raw}$ 后传播。3(b) 在 ±5–6 ns 处有反射回波（补充材料 4.1），故只取 2.5–4.5 ns；3(c) 的峰尾延伸到约 4 ns，取 4.5–6.5 ns。

**双模 Purcell 模型**（notebook §4.4）：在 Eq. (3) 上再加一个间隔 50 GHz 的洛伦兹模。2(a) 的拟合残差由 3.8 ps 降到 1.8 ps，$\tau_{\rm bare}$ 由 317 ps 变为 242 ps，更接近 2(b) 独立给出的 262 ps；2(b) 的第二模自动收敛到 0。

## 已知差异与局限

- **3(c) 的背景**：扣背景后 $78.5\pm4.8\%$，与论文 $82\pm6\%$ 相差 0.5σ，中心值仍低 3.5 个百分点。谷区在 4.5–6.5 ns 内并不完全平坦（0.35–0.50 counts/bin），窗口选择带来约 $\pm0.06$ counts/bin 的系统误差；背景值由数据给出，没有用论文值反推。
- **3(c) 与 Eq. (1) 的偏差**：该点（寿命比 0.078）比 Eq. (1) 的预言低约 0.11–0.14，论文自身的 82% 也比 93% 低同样的量。这说明低光通量下的 X 光子除了背景之外还可能有别的去相干来源，公开数据不足以进一步分解。
- **Eq. (3) 与双模模型仍是有效模型**：双模模型固定 50 GHz 间隔并让两模共享 $\kappa$，没有拟合腔线型的非洛伦兹部分；2(b) 的双模拟合退化为单模。Purcell 因子仍按论文定义从两个面板读取。
- **Fig. 4 无逐点误差**：`Main_plot` 未提供误差列，RMSE 是点值与 Eq. (1) 的偏差，不等同于 $\chi^2$；直方图误差只含 Poisson 与背景项，不含边峰选择等系统误差。
- 补充材料中的 $g^{(2)}(\tau)$ 原始数据不在本次三个 Excel 文件中，因此纯度修正直接采用论文报告的 $g^{(2)}(0)$ 数值。

## 引用与许可

- 复现代码：MIT License（见 [`LICENSE`](LICENSE)）。
- 原始数据：CC BY 4.0，版权归论文作者；使用请引用论文与 Zenodo 记录。
- 论文 PDF 仅用于学术复现，版权归 American Physical Society / 作者所有。
