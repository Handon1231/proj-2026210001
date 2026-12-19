# 原始数据说明

## 来源

- **Zenodo record**：[21164931](https://zenodo.org/records/21164931)
- **DOI**：10.5281/zenodo.21164931
- **许可证**：CC BY 4.0
- **对应论文**：T. L. Baltisberger, F. Salusti, M. R. Hogg *et al.*, *Indistinguishable Photons from a Two-Photon Cascade*, Phys. Rev. Lett. **137**, 073603 (2026). arXiv:2512.16617.

三个文件即论文 Fig. 2、Fig. 3、Fig. 4 的作图数据，未做任何修改。

## 文件与工作表

### `Figure_2.xlsx`

| 工作表 | 行数 | 列 | 含义 |
|---|---|---|---|
| `2(a)` | 17 | `f_c - f_XX (GHz)`, `Lifetime X (ps)`, `Lifetime XX (ps)` | 腔扫过 XX 跃迁时，X 与 XX 的寿命 |
| `2(b)` | 30 | `f_c - f_X (GHz)`, `Lifetime X (ps)`, `Lifetime XX (ps)` | 腔扫过 X 跃迁时，X 与 XX 的寿命 |

### `Figure_3.xlsx`

HOM 符合计数直方图。时间轴范围 $-90$ 到 $+90$ ns，相邻峰间隔 13.1 ns。

| 工作表 | 行数 | bin 宽度 | 列 | 实验配置 |
|---|---|---|---|---|
| `3(b)` | 18001 | 0.01 ns | `tau (ns)`, `Counts Copol`, `Counts Crosspol` | 增强并收集 XX（高光通量） |
| `3(c)` | 361 | 0.5 ns | `tau (ns)`, `Counts Copol` | 增强 XX、收集 X（低光通量） |
| `3(e)` | 1801 | 0.1 ns | `tau (ns)`, `Counts Copol` | 增强 X、收集 XX（低光通量） |
| `3(f)` | 18001 | 0.01 ns | `tau (ns)`, `Counts Copol`, `Counts Crosspol` | 增强并收集 X（高光通量） |

### `Figure_4.xlsx`

| 工作表 | 行数 | 列 | 含义 |
|---|---|---|---|
| `Main_plot` | 33 | `Lifetime ratio`, `EnhXX_CollXX`, `EnhXX_CollX`, `EnhX_CollX`, `EnhX_CollXX` | 所有失谐下的寿命比与修正后 $V$；不同列的有效点数不同，`NaN` 表示未做该配置 |
| `inset_X` | 18 | `Cavity detuning (GHz)`, `Lifetime ratio`, `V HOM` | 腔扫过 X 时的插图数据 |
| `inset_XX` | 12 | `Cavity detuning (GHz)`, `Lifetime ratio`, `V HOM` | 腔扫过 XX 时的插图数据 |

## 使用注意

1. 不同面板的 bin 宽度不同，计算可见度时必须按时间窗口（$\pm6.55$ ns）选取，不能按固定 bin 数。
2. 边峰归一化只用 $k=\pm2,\dots,\pm6$ 共 10 个峰；$\pm1$ 与中心峰有部分重叠。
3. 低光通量面板的背景信息未包含在文件中；论文明确指出 3(c)（增强 XX、收集 X）做了背景扣除。本项目用峰间谷区独立估计背景，详见主 notebook §7。
4. 数据版权归原作者，使用时请引用上述论文与 Zenodo 记录。
