"""拓展与交叉验证：双模 Purcell 模型、HOM 背景的独立估计与 Fig. 3 / Fig. 4 一致性检验。

本模块建立在 ``hom_analysis`` 的复现结果之上，只包含超出论文原始做法的分析：

1. 把第二个腔模（论文补充材料给出两模间隔 50 GHz）加入 Purcell 模型，
   定量解释 Fig. 2(a) 正失谐一侧的不对称；
2. 由直方图的峰间谷区独立估计每 bin 的背景计数（补充材料 4.3 的思路），
   使 3(c) 的背景不再是自由参数；
3. 把直方图算出的可见度与 Fig. 4 的 ``Main_plot`` 逐点比对，做交叉验证；
4. 用自由参数 ``A``、``beta`` 检验 Eq. (1) 是否需要修正，并给出分配置残差。
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from . import hom_analysis as ha

#: 论文补充材料给出的两个腔模间隔（GHz）：Fig. S3 中 M1 与 M2 的间距。
SECOND_MODE_GHZ = 50.0

#: 各面板的背景估计窗口：以"离最近峰中心的距离"（ns）划分。
#: 窗口由谷区剖面（``valley_profiles``）确定：
#: 3(b) 的 ±5–6 ns 处有反射回波（补充材料 4.1），故只取 2.5–4.5 ns；
#: 3(c) 的寿命长、bin 宽 0.5 ns，峰尾延伸到约 4 ns，故取 4.5–6.5 ns；
#: 3(e)/3(f) 谷区在 3 ns 以外均平坦，取 3–6.5 ns。
BACKGROUND_WINDOWS: dict[str, tuple[float, float]] = {
    "3(b)": (2.5, 4.5),
    "3(c)": (4.5, 6.5),
    "3(e)": (3.0, 6.5),
    "3(f)": (3.0, 6.5),
}

#: 四个面板在 Fig. 4 ``Main_plot`` 中对应的列，以及"共振点"的取法。
#: 增强 XX 使寿命比降到最小，增强 X 使其升到最大，故取寿命比的极小/极大值。
PANEL_SERIES: dict[str, tuple[str, str]] = {
    "3(b)": ("EnhXX_CollXX", "min"),
    "3(c)": ("EnhXX_CollX", "only"),
    "3(e)": ("EnhX_CollXX", "only"),
    "3(f)": ("EnhX_CollX", "max"),
}


# ---------------------------------------------------------------------------
# Fig. 2：双模 Purcell 模型
# ---------------------------------------------------------------------------


def purcell_lifetime_two_mode(
    detuning_ghz: np.ndarray | float,
    tau_bare_ps: float,
    g1_ghz: float,
    g2_ghz: float,
    kappa_ghz: float,
    split_ghz: float = SECOND_MODE_GHZ,
) -> np.ndarray:
    """双模 Purcell 模型下的寿命（ps）。

    在 Eq. (3) 上再加一个洛伦兹模，两模间隔 ``split_ghz``：

        1/τ(Δ) = 1/τ_bare + g1²κ/(Δ² + (κ/2)²)
                          + g2²κ/((Δ - split)² + (κ/2)²)

    第二个模位于更高频率（正失谐一侧），与 Fig. 2(a) 中正失谐方向被额外
    增强的实验现象一致。
    """
    detuning_ghz = np.asarray(detuning_ghz, dtype=float)
    gamma_bare = 1.0 / (tau_bare_ps * 1e-3)
    gamma_cavity = g1_ghz**2 * kappa_ghz / (detuning_ghz**2 + (kappa_ghz / 2.0) ** 2)
    gamma_cavity += g2_ghz**2 * kappa_ghz / (
        (detuning_ghz - split_ghz) ** 2 + (kappa_ghz / 2.0) ** 2
    )
    return 1e3 / (gamma_bare + gamma_cavity)


def fit_two_mode_purcell(
    detuning_ghz: np.ndarray,
    lifetime_ps: np.ndarray,
    split_ghz: float = SECOND_MODE_GHZ,
    p0: tuple[float, float, float, float] = (400.0, 12.0, 6.0, 30.0),
) -> dict[str, object]:
    """用双模模型拟合寿命–失谐曲线，返回参数、误差与 RMSE。"""
    model = lambda x, tb, g1, g2, k: purcell_lifetime_two_mode(x, tb, g1, g2, k, split_ghz)
    popt, pcov = curve_fit(
        model,
        np.asarray(detuning_ghz, dtype=float),
        np.asarray(lifetime_ps, dtype=float),
        p0=p0,
        bounds=([50.0, 0.1, 0.0, 3.0], [2000.0, 60.0, 60.0, 200.0]),
        maxfev=40000,
    )
    residual = lifetime_ps - purcell_lifetime_two_mode(detuning_ghz, *popt, split_ghz)
    return {
        "tau_bare_ps": float(popt[0]),
        "g1_ghz": float(popt[1]),
        "g2_ghz": float(popt[2]),
        "kappa_ghz": float(popt[3]),
        "split_ghz": split_ghz,
        "errors": np.sqrt(np.diag(pcov)),
        "rmse_ps": float(np.sqrt(np.mean(residual**2))),
        "popt": popt,
        "model": purcell_lifetime_two_mode,
    }


def compare_purcell_models() -> pd.DataFrame:
    """把单模与双模拟合并列，展示第二个腔模带来的改善。"""
    data = ha.load_lifetime()
    rows = []
    for key, column, label in [
        ("2a", "Lifetime XX (ps)", "2(a) XX"),
        ("2b", "Lifetime X (ps)", "2(b) X"),
    ]:
        df = data[key]
        x = df.iloc[:, 0].to_numpy()
        y = df[column].to_numpy()
        one = ha.fit_purcell_curve(x, y, p0=(320.0, 12.0, 30.0))
        two = fit_two_mode_purcell(x, y)
        rows.append(
            {
                "曲线": label,
                "τ_bare 单模 (ps)": one["tau_bare_ps"],
                "g 单模 (GHz)": one["g_ghz"],
                "κ 单模 (GHz)": one["kappa_ghz"],
                "RMSE 单模 (ps)": one["rmse_ps"],
                "τ_bare 双模 (ps)": two["tau_bare_ps"],
                "g1 (GHz)": two["g1_ghz"],
                "g2 (GHz)": two["g2_ghz"],
                "κ (GHz)": two["kappa_ghz"],
                "RMSE 双模 (ps)": two["rmse_ps"],
            }
        )
    return pd.DataFrame(rows)


def bootstrap_purcell(n_boot: int = 2000, seed: int = 0) -> dict[str, float]:
    """用 bootstrap 重采样估计两个 Purcell 因子的不确定度。

    裸寿命取另一面板的中位数、共振寿命取本面板的最小值，两个量各自对
    测量点做有放回重采样。
    """
    data = ha.load_lifetime()
    x_bare = data["2a"]["Lifetime X (ps)"].to_numpy()
    xx_bare = data["2b"]["Lifetime XX (ps)"].to_numpy()
    xx_on = data["2a"]["Lifetime XX (ps)"].to_numpy()
    x_on = data["2b"]["Lifetime X (ps)"].to_numpy()

    rng = np.random.default_rng(seed)
    f_xx, f_x = [], []
    for _ in range(n_boot):
        f_xx.append(np.median(rng.choice(xx_bare, xx_bare.size)) / np.min(rng.choice(xx_on, xx_on.size)))
        f_x.append(np.median(rng.choice(x_bare, x_bare.size)) / np.min(rng.choice(x_on, x_on.size)))

    f_xx = np.array(f_xx)
    f_x = np.array(f_x)
    return {
        "F_XX": float(np.median(f_xx)),
        "F_XX_err_lo": float(np.median(f_xx) - np.percentile(f_xx, 16)),
        "F_XX_err_hi": float(np.percentile(f_xx, 84) - np.median(f_xx)),
        "F_X": float(np.median(f_x)),
        "F_X_err_lo": float(np.median(f_x) - np.percentile(f_x, 16)),
        "F_X_err_hi": float(np.percentile(f_x, 84) - np.median(f_x)),
    }


# ---------------------------------------------------------------------------
# 背景的独立估计
# ---------------------------------------------------------------------------


def distance_to_peaks(tau: np.ndarray, period: float = ha.PERIOD_NS) -> tuple[np.ndarray, np.ndarray]:
    """返回每个时间 bin 到最近峰中心的距离，以及该峰的编号 k。"""
    k = np.round(np.asarray(tau, dtype=float) / period)
    return np.abs(np.asarray(tau, dtype=float) - k * period), k


def background_estimate(
    tau: np.ndarray,
    counts: np.ndarray,
    window: tuple[float, float],
    period: float = ha.PERIOD_NS,
) -> dict[str, object]:
    """用峰间谷区估计每 bin 的背景计数。

    只统计 ``window`` 内（离最近峰中心的距离）且不属于中心峰的 bin，取平均
    值与标准误；这些 bin 距离所有峰都足够远，指数尾部可以忽略。

    Parameters
    ----------
    tau, counts : ndarray
        直方图时间轴与符合计数。
    window : (float, float)
        取用的距离区间（ns），例如 ``(2.5, 4.5)``。
    """
    distance, k = distance_to_peaks(tau, period)
    lo, hi = window
    mask = (k != 0) & (distance >= lo) & (distance <= hi)
    values = np.asarray(counts, dtype=float)[mask]
    return {
        "bg": float(values.mean()),
        "err": float(values.std(ddof=1) / np.sqrt(values.size)),
        "n_bins": int(values.size),
        "window": window,
    }


def valley_profiles(
    edges: tuple[tuple[float, float], ...] = (
        (0.0, 0.5),
        (0.5, 1.0),
        (1.0, 2.0),
        (2.0, 3.0),
        (3.0, 4.0),
        (4.0, 5.0),
        (5.0, 6.0),
        (6.0, 6.6),
    ),
    hists: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """给出各面板"计数随离峰距离"的剖面，用于判断背景窗口与回波。

    剖面平坦且计数不随距离变化的一段才是纯背景；3(b) 在 5–6 ns 处的
    抬高对应补充材料 4.1 提到的反射回波。
    """
    hists = hists or ha.load_hom_histograms()
    rows = []
    for name, df in hists.items():
        tau = df["tau (ns)"].to_numpy()
        counts = df["Counts Copol"].to_numpy()
        distance, k = distance_to_peaks(tau)
        for lo, hi in edges:
            mask = (k != 0) & (distance >= lo) & (distance < hi)
            if mask.any():
                rows.append(
                    {
                        "面板": name,
                        "距离区间 (ns)": f"{lo:g}–{hi:g}",
                        "平均计数/bin": float(counts[mask].mean()),
                        "bin 数": int(mask.sum()),
                    }
                )
    return pd.DataFrame(rows)


def analyze_panel_with_background(
    panel: str,
    tau: np.ndarray,
    copol: np.ndarray,
    crosspol: np.ndarray | None,
    window: tuple[float, float] | None = None,
) -> dict[str, object]:
    """对单个面板同时给出"不扣背景"与"扣背景"的可见度。

    背景误差通过有限差分传播到 ``V_raw``：分别用 ``bg ± σ_bg`` 重算
    ``V_raw``，取半宽作为背景项的系统误差，再与 Poisson 误差相加。
    """
    info = ha.PANEL_INFO[panel]
    window = window or BACKGROUND_WINDOWS[panel]
    bg = background_estimate(tau, copol, window)

    no_bg = ha.hom_visibility(tau, copol, crosspol, method=str(info["method"]))
    with_bg = ha.hom_visibility(
        tau, copol, crosspol, method=str(info["method"]), background_per_bin=bg["bg"]
    )

    v_plus = ha.hom_visibility(
        tau, copol, crosspol, method=str(info["method"]),
        background_per_bin=bg["bg"] + bg["err"],
    )["V_raw"]
    v_minus = ha.hom_visibility(
        tau, copol, crosspol, method=str(info["method"]),
        background_per_bin=max(bg["bg"] - bg["err"], 0.0),
    )["V_raw"]
    sigma_bg = abs(float(v_plus) - float(v_minus)) / 2.0

    sigma_raw = float(np.hypot(float(with_bg["sigma"]), sigma_bg))
    corrected = ha.corrected_visibility(
        float(with_bg["V_raw"]), sigma_raw,
        g2=float(info["g2"]), g2_err=float(info["g2_err"]),
    )
    return {
        "panel": panel,
        "background": bg,
        "no_bg": no_bg,
        "with_bg": with_bg,
        "sigma_bg": sigma_bg,
        "corrected": corrected,
    }


def final_table() -> pd.DataFrame:
    """汇总四个面板：不扣背景与扣背景的原始/修正可见度，并与论文对比。"""
    hists = ha.load_hom_histograms()
    rows = []
    for panel in ("3(b)", "3(c)", "3(e)", "3(f)"):
        df = hists[panel]
        cross = df["Counts Crosspol"].to_numpy() if "Counts Crosspol" in df else None
        res = analyze_panel_with_background(
            panel, df["tau (ns)"].to_numpy(), df["Counts Copol"].to_numpy(), cross
        )
        paper = ha.PAPER_VALUES[panel]
        no_bg_corr = ha.corrected_visibility(
            float(res["no_bg"]["V_raw"]), float(res["no_bg"]["sigma"]),
            g2=float(ha.PANEL_INFO[panel]["g2"]),
            g2_err=float(ha.PANEL_INFO[panel]["g2_err"]),
        )
        sigma_total = float(
            np.hypot(res["corrected"]["sigma"], paper["corr_err"])
        )
        rows.append(
            {
                "面板": panel,
                "实验配置": ha.PANEL_INFO[panel]["description"],
                "背景/bin": res["background"]["bg"],
                "±": res["background"]["err"],
                "V_raw（无背景）": res["no_bg"]["V_raw"],
                "V_raw（扣背景）": res["with_bg"]["V_raw"],
                "V_HOM（无背景）": no_bg_corr["V_HOM"],
                "V_HOM（扣背景）": res["corrected"]["V_HOM"],
                "σ_HOM": res["corrected"]["sigma"],
                "论文 V_HOM": paper["corr"],
                "论文 σ": paper["corr_err"],
                "偏差/σ": (res["corrected"]["V_HOM"] - paper["corr"]) / sigma_total,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 交叉验证：直方图 vs Fig. 4
# ---------------------------------------------------------------------------


def _reference_point(main: pd.DataFrame, panel: str) -> dict[str, float]:
    """从 ``Main_plot`` 中取出与某面板对应的共振点（或唯一一点）。"""
    column, rule = PANEL_SERIES[panel]
    sub = main[["Lifetime ratio", column]].dropna()
    if rule == "min":
        row = sub.loc[sub["Lifetime ratio"].idxmin()]
    elif rule == "max":
        row = sub.loc[sub["Lifetime ratio"].idxmax()]
    else:
        row = sub.iloc[0]
    return {"ratio": float(row["Lifetime ratio"]), "V": float(row[column])}


def cross_validation_table(finals: pd.DataFrame | None = None) -> pd.DataFrame:
    """把直方图独立算出的 V_HOM 与 Fig. 4 的 ``Main_plot`` 逐点比对。"""
    finals = finals if finals is not None else final_table()
    main = ha.load_hom_vs_ratio()["main"]
    rows = []
    for _, row in finals.iterrows():
        panel = str(row["面板"])
        ref = _reference_point(main, panel)
        sigma = float(row["σ_HOM"])
        rows.append(
            {
                "面板": panel,
                "Fig. 4 列": PANEL_SERIES[panel][0],
                "寿命比": ref["ratio"],
                "Fig. 4 V": ref["V"],
                "直方图 V（无背景）": float(row["V_HOM（无背景）"]),
                "直方图 V（扣背景）": float(row["V_HOM（扣背景）"]),
                "σ_HOM": sigma,
                "ΔV（扣背景）": float(row["V_HOM（扣背景）"]) - ref["V"],
                "偏差/σ": (float(row["V_HOM（扣背景）"]) - ref["V"]) / sigma,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Eq. (1) 的检验
# ---------------------------------------------------------------------------


def eq1_general(ratio: np.ndarray | float, amplitude: float, beta: float) -> np.ndarray:
    """带自由参数的 Eq. (1)：``V = A / (1 + (τ_XX/τ_X)^β)``。"""
    return amplitude / (1.0 + np.asarray(ratio, dtype=float) ** beta)


def eq1_free_fit(main: pd.DataFrame | None = None) -> dict[str, float]:
    """拟合自由参数 ``A``、``beta``，检验数据是否支持原式的 (1, 1)。"""
    main = main if main is not None else ha.load_hom_vs_ratio()["main"]
    points = ha.collect_fig4_points(main)
    ratio = np.array([p["ratio"] for p in points])
    value = np.array([p["V"] for p in points])
    popt, pcov = curve_fit(eq1_general, ratio, value, p0=(1.0, 1.0))
    perr = np.sqrt(np.diag(pcov))
    residual = value - eq1_general(ratio, *popt)
    return {
        "A": float(popt[0]),
        "A_err": float(perr[0]),
        "beta": float(popt[1]),
        "beta_err": float(perr[1]),
        "rmse": float(np.sqrt(np.mean(residual**2))),
        "rmse_eq1": float(np.sqrt(np.mean((value - ha.eq1_visibility(ratio)) ** 2))),
        "n_points": int(ratio.size),
    }


def per_series_rmse(main: pd.DataFrame | None = None) -> pd.DataFrame:
    """按实验配置分解 Eq. (1) 的残差，定位偏差来自哪一组数据。"""
    main = main if main is not None else ha.load_hom_vs_ratio()["main"]
    points = ha.collect_fig4_points(main)
    labels = {
        "EnhXX_CollXX": "增强并收集 XX",
        "EnhXX_CollX": "增强 XX、收集 X",
        "EnhX_CollX": "增强并收集 X",
        "EnhX_CollXX": "增强 X、收集 XX",
    }
    rows = []
    for column, info in labels.items():
        sub = [p for p in points if p["series"] == column]
        ratio = np.array([p["ratio"] for p in sub])
        value = np.array([p["V"] for p in sub])
        residual = value - ha.eq1_visibility(ratio)
        rows.append(
            {
                "配置": info,
                "点数": int(ratio.size),
                "RMSE": float(np.sqrt(np.mean(residual**2))),
                "平均残差": float(np.mean(residual)),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 数据质控
# ---------------------------------------------------------------------------


def peak_spacing_quality(hists: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """实测每个面板的峰间距是否等于 13.1 ns。

    在 ``k·13.1 ns`` 附近 ±1 ns 内找局部极大，统计峰位相对标称位置的偏差。
    """
    hists = hists or ha.load_hom_histograms()
    rows = []
    for name, df in hists.items():
        tau = df["tau (ns)"].to_numpy()
        counts = df["Counts Copol"].to_numpy()
        offsets = []
        for k in range(-6, 7):
            mask = np.abs(tau - k * ha.PERIOD_NS) <= 1.0
            if mask.any():
                offsets.append(float(tau[mask][np.argmax(counts[mask])] - k * ha.PERIOD_NS))
        rows.append(
            {
                "面板": name,
                "bin 宽度 (ns)": float(np.median(np.diff(tau))),
                "峰位平均偏差 (ns)": float(np.mean(offsets)),
                "峰位偏差标准差 (ns)": float(np.std(offsets)),
                "峰数": len(offsets),
            }
        )
    return pd.DataFrame(rows)
