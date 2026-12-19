"""量子点级联双光子 HOM 干涉数据复现：分析工具库。

对应论文
    T. L. Baltisberger, F. Salusti, M. R. Hogg et al.,
    "Indistinguishable Photons from a Two-Photon Cascade",
    Phys. Rev. Lett. 137, 073603 (2026); arXiv:2512.16617.

数据
    Zenodo record 21164931 (CC BY 4.0)，包含 Figure_2.xlsx / Figure_3.xlsx /
    Figure_4.xlsx 三个文件，即论文 Fig. 2–4 的原始数据。

本模块只做"从原始数据到论文图/数值"的计算，不包含任何绘图代码，便于测试与复用。
所有时间单位为 ns（寿命原始数据为 ps，读取后保持 ps，需要时再换算）。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

# ---------------------------------------------------------------------------
# 基本常量与路径
# ---------------------------------------------------------------------------

#: 激光脉冲重复周期。HOM 直方图的相邻峰间距，也是论文选取积分窗口的依据。
PERIOD_NS = 13.1

#: 论文使用的半窗口宽度：13.1 ns / 2 = 6.55 ns。
HALF_WINDOW_NS = PERIOD_NS / 2.0

#: 归一化参考峰：k = ±2 … ±6 共 10 个边峰（k = ±1 与中心峰相邻，受峰重叠影响）。
DEFAULT_SIDE_KS: tuple[int, ...] = (-6, -5, -4, -3, -2, 2, 3, 4, 5, 6)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

#: 论文报告的数值（PRL 版）。raw 为图注中的 raw（已按分束器与经典可见度修正），
#: corr 为进一步做 g2(0) 修正后的值。
PAPER_VALUES: dict[str, dict[str, float]] = {
    "3(b)": {"raw": 0.90, "raw_err": 0.02, "corr": 0.94, "corr_err": 0.02},
    "3(c)": {"raw": 0.80, "raw_err": 0.06, "corr": 0.82, "corr_err": 0.06},
    "3(e)": {"raw": 0.11, "raw_err": 0.03, "corr": 0.12, "corr_err": 0.03},
    "3(f)": {"raw": 0.15, "raw_err": 0.01, "corr": 0.15, "corr_err": 0.01},
}

#: 四个面板对应的实验配置与 g2(0)（补充材料 Fig. S4）。
PANEL_INFO: dict[str, dict[str, object]] = {
    "3(b)": {
        "enhanced": "XX",
        "collected": "XX",
        "method": "ratio",          # 有共偏/交叉偏数据
        "g2": 0.023,
        "g2_err": 0.002,
        "description": "增强并收集 XX（高光通量）",
    },
    "3(c)": {
        "enhanced": "XX",
        "collected": "X",
        "method": "2n",             # 只有共偏数据
        "g2": 0.011,
        "g2_err": 0.001,
        "description": "增强 XX、收集 X（低光通量）",
    },
    "3(e)": {
        "enhanced": "X",
        "collected": "XX",
        "method": "2n",
        "g2": 0.021,
        "g2_err": 0.004,
        "description": "增强 X、收集 XX（低光通量）",
    },
    "3(f)": {
        "enhanced": "X",
        "collected": "X",
        "method": "ratio",
        "g2": 0.008,
        "g2_err": 0.001,
        "description": "增强并收集 X（高光通量）",
    },
}

#: 装置修正参数：经典可见度 1-epsilon、分束器反射/透射比。
EPSILON = 0.015
EPSILON_ERR = 0.010
BS_R = 0.525
BS_T = 0.475

#: 论文 Fig. 2 报告的两个 Purcell 因子。
PAPER_PURCELL = {"XX": 6.9, "X": 11.2}


# ---------------------------------------------------------------------------
# 数据读取
# ---------------------------------------------------------------------------


def load_lifetime() -> dict[str, pd.DataFrame]:
    """读取 Fig. 2 寿命-失谐数据。

    返回
    ----
    dict
        ``{"2a": DataFrame, "2b": DataFrame}``。列分别为
        ``f_c - f_XX (GHz)`` / ``f_c - f_X (GHz)``、``Lifetime X (ps)``、
        ``Lifetime XX (ps)``。
    """
    path = DATA_DIR / "Figure_2.xlsx"
    return {
        "2a": pd.read_excel(path, sheet_name="2(a)"),
        "2b": pd.read_excel(path, sheet_name="2(b)"),
    }


def load_hom_histograms() -> dict[str, pd.DataFrame]:
    """读取 Fig. 3 的四个 HOM 直方图。

    返回
    ----
    dict
        键为 ``"3(b)"`` 等；每个 DataFrame 含 ``tau (ns)``、``Counts Copol``，
        高光通量面板额外含 ``Counts Crosspol``。
    """
    path = DATA_DIR / "Figure_3.xlsx"
    return {
        name: pd.read_excel(path, sheet_name=name)
        for name in ("3(b)", "3(c)", "3(e)", "3(f)")
    }


def load_hom_vs_ratio() -> dict[str, pd.DataFrame]:
    """读取 Fig. 4 可见度-寿命比数据。

    返回
    ----
    dict
        ``{"main": DataFrame, "inset_X": DataFrame, "inset_XX": DataFrame}``。
        ``main`` 的四个数值列是修正后的 V（论文用 Eq. (1) 对比的就是它）。
    """
    path = DATA_DIR / "Figure_4.xlsx"
    return {
        "main": pd.read_excel(path, sheet_name="Main_plot"),
        "inset_X": pd.read_excel(path, sheet_name="inset_X"),
        "inset_XX": pd.read_excel(path, sheet_name="inset_XX"),
    }


# ---------------------------------------------------------------------------
# Fig. 2：Purcell 效应与寿命
# ---------------------------------------------------------------------------


def purcell_factors() -> dict[str, float]:
    """由两个面板互为"远失谐参考"计算 Purcell 因子。

    物理依据
    --------
    Fig. 2(a) 把腔扫过 XX 跃迁，此时 X 远离腔共振（论文的裸寿命测量中
    腔失谐约 690 GHz），寿命未被改变，故 ``τ_X,bare`` 近似取 2(a) 中 X
    寿命的中位数；Fig. 2(b) 把腔扫过 X 跃迁，此时 XX 远失谐，
    ``τ_XX,bare`` 近似取 2(b) 中 XX 寿命的中位数。

    Purcell 因子定义为 ``F_P = τ_bare / τ_on-res``。
    """
    data = load_lifetime()
    d2a, d2b = data["2a"], data["2b"]

    tau_x_bare = float(np.median(d2a["Lifetime X (ps)"]))
    tau_xx_bare = float(np.median(d2b["Lifetime XX (ps)"]))
    tau_xx_on = float(d2a["Lifetime XX (ps)"].min())
    tau_x_on = float(d2b["Lifetime X (ps)"].min())

    return {
        "tau_X_bare_ps": tau_x_bare,
        "tau_XX_bare_ps": tau_xx_bare,
        "tau_XX_onres_ps": tau_xx_on,
        "tau_X_onres_ps": tau_x_on,
        "F_XX": tau_xx_bare / tau_xx_on,
        "F_X": tau_x_bare / tau_x_on,
    }


def purcell_lifetime_ps(
    detuning_ghz: np.ndarray | float,
    tau_bare_ps: float,
    g_ghz: float,
    kappa_ghz: float,
) -> np.ndarray:
    """单模洛伦兹 Purcell 模型的寿命（ps）。

    对应论文 Eq. (2)–(3)：

        1/τ(Δ) = 1/τ_bare + g²κ / (Δ² + (κ/2)²)

    这里 g、κ、Δ 全部取普通频率（GHz），因此等式两边的时间单位为 ns；
    若用角频率，则 g、κ、Δ 同时乘以 2π，比值形式不变。
    """
    detuning_ghz = np.asarray(detuning_ghz, dtype=float)
    gamma_bare = 1.0 / (tau_bare_ps * 1e-3)  # ns^-1
    gamma_purcell = g_ghz**2 * kappa_ghz / (detuning_ghz**2 + (kappa_ghz / 2.0) ** 2)
    return 1e3 / (gamma_bare + gamma_purcell)


def fit_purcell_curve(
    detuning_ghz: np.ndarray,
    lifetime_ps: np.ndarray,
    p0: tuple[float, float, float] = (350.0, 10.0, 30.0),
) -> dict[str, object]:
    """对一条寿命-失谐曲线拟合 Eq. (3) 的有效单模模型。

    注意：这是"有效模型"。真实样品存在第二个腔模（论文指出 Fig. 2(a) 正失谐
    一侧的不对称即来源于此），因此拟合出的 ``tau_bare`` 不会严格等于由另一个
    面板得到的裸寿命。
    """
    popt, pcov = curve_fit(
        purcell_lifetime_ps,
        np.asarray(detuning_ghz, dtype=float),
        np.asarray(lifetime_ps, dtype=float),
        p0=p0,
        bounds=([50.0, 0.1, 1.0], [2000.0, 50.0, 200.0]),
        maxfev=20000,
    )
    perr = np.sqrt(np.diag(pcov))
    residual = lifetime_ps - purcell_lifetime_ps(detuning_ghz, *popt)
    return {
        "tau_bare_ps": popt[0],
        "g_ghz": popt[1],
        "kappa_ghz": popt[2],
        "errors": perr,
        "rmse_ps": float(np.sqrt(np.mean(residual**2))),
        "model": purcell_lifetime_ps,
        "popt": popt,
    }


# ---------------------------------------------------------------------------
# Fig. 3：HOM 直方图与可见度
# ---------------------------------------------------------------------------


def window_sum(
    tau: np.ndarray,
    counts: np.ndarray,
    center: float = 0.0,
    half_width: float = HALF_WINDOW_NS,
    background_per_bin: float = 0.0,
) -> float:
    """在 ``center ± half_width`` 内积分计数，并扣除每 bin 恒定的背景。"""
    mask = np.abs(tau - center) <= half_width
    return float(np.sum(counts[mask]) - background_per_bin * np.count_nonzero(mask))


def side_peak_stats(
    tau: np.ndarray,
    counts: np.ndarray,
    half_width: float = HALF_WINDOW_NS,
    ks: tuple[int, ...] = DEFAULT_SIDE_KS,
    background_per_bin: float = 0.0,
) -> dict[str, object]:
    """统计 10 个边峰的积分计数，给出均值与均值标准误。

    论文把中心峰计数归一化到边峰平均计数上，以消除缓慢的激光功率漂移。
    误差取 Poisson 统计：``σ_mean = sqrt(Σ N_i) / M``。
    """
    sums = np.array(
        [
            window_sum(tau, counts, center=k * PERIOD_NS, half_width=half_width,
                       background_per_bin=background_per_bin)
            for k in ks
        ],
        dtype=float,
    )
    # 负值（过度扣除背景）不应参与 Poisson 误差估计
    raw_sums = np.array(
        [
            window_sum(tau, counts, center=k * PERIOD_NS, half_width=half_width)
            for k in ks
        ],
        dtype=float,
    )
    mean = float(sums.mean())
    sem = float(np.sqrt(np.sum(np.maximum(raw_sums, 0.0))) / len(ks))
    return {"sums": sums, "mean": mean, "sem": sem, "ks": ks}


def hom_visibility(
    tau: np.ndarray,
    copol: np.ndarray,
    crosspol: np.ndarray | None = None,
    half_width: float = HALF_WINDOW_NS,
    ks: tuple[int, ...] = DEFAULT_SIDE_KS,
    method: str = "auto",
    background_per_bin: float = 0.0,
) -> dict[str, object]:
    """按论文补充材料 4.2 的定义计算原始 HOM 可见度。

    Parameters
    ----------
    tau, copol : ndarray
        时间轴与共偏振符合计数。
    crosspol : ndarray, optional
        交叉偏振符合计数；高光通量实验才有。
    half_width : float
        积分半窗口，默认 6.55 ns（13.1 ns 全窗口）。
    ks : tuple of int
        归一化参考峰编号，默认 ±2…±6。
    method : {"auto", "ratio", "2n"}
        * ``"ratio"``：``V_raw = 1 - n_par / n_perp``（有交叉偏数据）；
        * ``"2n"``：``V_raw = 1 - 2 n_par``（只有共偏数据）。
    background_per_bin : float
        每个时间 bin 扣除的常数背景计数。

    Returns
    -------
    dict
        含 ``V_raw``、``sigma``、``n_par``、``n_perp``、``side``（边峰统计）等。
    """
    if method == "auto":
        method = "ratio" if crosspol is not None else "2n"

    center_sum = window_sum(tau, copol, half_width=half_width,
                            background_per_bin=background_per_bin)
    # Poisson 误差应基于扣背景前的原始计数；背景扣除只改变中心值。
    center_raw = window_sum(tau, copol, half_width=half_width)
    side_par = side_peak_stats(tau, copol, half_width=half_width, ks=ks,
                               background_per_bin=background_per_bin)
    n_par = center_sum / side_par["mean"]

    # 相对误差：中心峰 Poisson + 边峰均值标准误
    rel_par = np.sqrt(
        1.0 / max(center_raw, 1.0)
        + (side_par["sem"] / side_par["mean"]) ** 2
    )

    result: dict[str, object] = {
        "method": method,
        "n_par": n_par,
        "side": side_par,
        "center_sum": center_sum,
        "half_width": half_width,
        "ks": ks,
        "background_per_bin": background_per_bin,
    }

    if method == "ratio":
        if crosspol is None:
            raise ValueError("ratio 方法需要 crosspol 数据")
        center_cross = window_sum(tau, crosspol, half_width=half_width,
                                  background_per_bin=background_per_bin)
        center_cross_raw = window_sum(tau, crosspol, half_width=half_width)
        side_perp = side_peak_stats(tau, crosspol, half_width=half_width, ks=ks,
                                    background_per_bin=background_per_bin)
        n_perp = center_cross / side_perp["mean"]
        rel_perp = np.sqrt(
            1.0 / max(center_cross_raw, 1.0)
            + (side_perp["sem"] / side_perp["mean"]) ** 2
        )
        ratio = n_par / n_perp
        result.update(
            {
                "n_perp": n_perp,
                "ratio": ratio,
                "V_raw": float(1.0 - ratio),
                "sigma": float(ratio * np.sqrt(rel_par**2 + rel_perp**2)),
            }
        )
    else:
        result.update(
            {
                "n_perp": float("nan"),
                "ratio": n_par,
                "V_raw": float(1.0 - 2.0 * n_par),
                "sigma": float(2.0 * n_par * rel_par),
            }
        )
    return result


def corrected_visibility(
    V_raw: float,
    sigma_raw: float,
    g2: float = 0.0,
    g2_err: float = 0.0,
    epsilon: float = EPSILON,
    epsilon_err: float = EPSILON_ERR,
    bs_r: float = BS_R,
    bs_t: float = BS_T,
) -> dict[str, float]:
    """把原始可见度修正到理想实验条件（补充材料 4.2）。

        V_HOM = (1-ε)^(-2) (1+2g2(0)) (R²+T²)/(2RT) · V_raw

    ``(1-ε)`` 为装置经典可见度，``g2(0)`` 为光子纯度，``R:T`` 为分束器分束比。
    误差按相对误差平方和传播。
    """
    factor = (
        (1.0 - epsilon) ** -2
        * (1.0 + 2.0 * g2)
        * (bs_r**2 + bs_t**2) / (2.0 * bs_r * bs_t)
    )
    rel_err_sq = (
        (2.0 * epsilon_err / (1.0 - epsilon)) ** 2
        + (2.0 * g2_err / (1.0 + 2.0 * g2)) ** 2
    )
    if V_raw != 0:
        rel_err_sq += (sigma_raw / V_raw) ** 2
    rel_err = float(np.sqrt(rel_err_sq))
    V = factor * V_raw
    return {"V_HOM": float(V), "sigma": float(abs(V) * rel_err), "factor": float(factor)}


def analyze_panel(
    tau: np.ndarray,
    copol: np.ndarray,
    crosspol: np.ndarray | None,
    method: str,
    g2: float,
    g2_err: float,
    half_width: float = HALF_WINDOW_NS,
    ks: tuple[int, ...] = DEFAULT_SIDE_KS,
    background_per_bin: float = 0.0,
) -> dict[str, object]:
    """对单个面板做"原始可见度 → 修正可见度"的完整计算。"""
    raw = hom_visibility(
        tau, copol, crosspol, half_width=half_width, ks=ks,
        method=method, background_per_bin=background_per_bin,
    )
    corr = corrected_visibility(
        float(raw["V_raw"]), float(raw["sigma"]), g2=g2, g2_err=g2_err
    )
    return {"raw": raw, "corr": corr}


def analyze_all_panels(
    half_width: float = HALF_WINDOW_NS,
    ks: tuple[int, ...] = DEFAULT_SIDE_KS,
    background_per_bin: float = 0.0,
) -> dict[str, dict[str, object]]:
    """对 Fig. 3 的四个面板批量计算，返回嵌套字典。"""
    hist = load_hom_histograms()
    out: dict[str, dict[str, object]] = {}
    for name, df in hist.items():
        info = PANEL_INFO[name]
        cross = df["Counts Crosspol"].to_numpy() if "Counts Crosspol" in df else None
        out[name] = analyze_panel(
            df["tau (ns)"].to_numpy(),
            df["Counts Copol"].to_numpy(),
            cross,
            method=str(info["method"]),
            g2=float(info["g2"]),
            g2_err=float(info["g2_err"]),
            half_width=half_width,
            ks=ks,
            background_per_bin=background_per_bin,
        )
    return out


# ---------------------------------------------------------------------------
# Fig. 4：V 与寿命比的普适关系
# ---------------------------------------------------------------------------


def eq1_visibility(ratio: np.ndarray | float) -> np.ndarray:
    """论文 Eq. (1)：``V = 1 / (1 + τ_XX/τ_X)``。"""
    return 1.0 / (1.0 + np.asarray(ratio, dtype=float))


def collect_fig4_points(
    main: pd.DataFrame,
) -> list[dict[str, object]]:
    """把 Fig. 4 主图的四列展开成 (寿命比, V, 类别) 记录列表。"""
    series = {
        "EnhXX_CollXX": "增强并收集 XX",
        "EnhXX_CollX": "增强 XX、收集 X",
        "EnhX_CollX": "增强并收集 X",
        "EnhX_CollXX": "增强 X、收集 XX",
    }
    points: list[dict[str, object]] = []
    for column, label in series.items():
        sub = main[["Lifetime ratio", column]].dropna()
        for _, row in sub.iterrows():
            points.append(
                {
                    "ratio": float(row["Lifetime ratio"]),
                    "V": float(row[column]),
                    "series": column,
                    "label": label,
                }
            )
    return points


def fig4_rmse(main: pd.DataFrame, ratio_min: float = 1e-3) -> dict[str, float]:
    """计算所有点到 Eq. (1) 的 RMSE 与残差统计。"""
    points = collect_fig4_points(main)
    ratios = np.array([p["ratio"] for p in points])
    values = np.array([p["V"] for p in points])
    mask = ratios > ratio_min
    residual = values[mask] - eq1_visibility(ratios[mask])
    return {
        "n_points": int(mask.sum()),
        "rmse": float(np.sqrt(np.mean(residual**2))),
        "mean_residual": float(np.mean(residual)),
        "max_abs_residual": float(np.max(np.abs(residual))),
    }


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------


def summary_table(
    half_width: float = HALF_WINDOW_NS,
    ks: tuple[int, ...] = DEFAULT_SIDE_KS,
    background_per_bin: float = 0.0,
) -> pd.DataFrame:
    """生成 "复现值 vs 论文值" 的对比表，供 notebook 直接展示。"""
    results = analyze_all_panels(half_width=half_width, ks=ks,
                                 background_per_bin=background_per_bin)
    rows = []
    for name in ("3(b)", "3(c)", "3(e)", "3(f)"):
        paper = PAPER_VALUES[name]
        info = PANEL_INFO[name]
        res = results[name]
        rows.append(
            {
                "面板": name,
                "实验配置": info["description"],
                "方法": res["raw"]["method"],
                "V_raw（复现）": res["raw"]["V_raw"],
                "σ_raw": res["raw"]["sigma"],
                "V_raw（论文）": paper["raw"],
                "σ_raw（论文）": paper["raw_err"],
                "V_corr（复现）": res["corr"]["V_HOM"],
                "σ_corr": res["corr"]["sigma"],
                "V_corr（论文）": paper["corr"],
                "σ_corr（论文）": paper["corr_err"],
            }
        )
    df = pd.DataFrame(rows)
    df["ΔV_raw"] = df["V_raw（复现）"] - df["V_raw（论文）"]
    df["ΔV_corr"] = df["V_corr（复现）"] - df["V_corr（论文）"]
    return df
