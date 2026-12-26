#!/usr/bin/env python3
"""
EE439 Optical Communications — Publication-Quality DWDM Plotter (Python)
========================================================================
Generates IEEE/academic-grade 300 DPI PNG and vector PDF plots strictly from
YOUR REAL OptiSystem exported CSV/TXT files (Zero Fabrication Policy).

Expected input CSVs in `--data-dir` (matching `results/templates/*.csv`):
  1. wdm_analyzer_channels.csv  -> Fig 1: Signal Power, Noise Power & OSNR across 32 Extended C-band channels
  2. ber_channels_1_16_32.csv   -> Fig 2: Max Q-Factor & Min BER comparison for Ch 1, 16 (Center Pair), 32
  3. sweep_fiber_length.csv     -> Fig 3: Q-Factor & BER vs. SMF_Distance_km (plus optional Loop_Count / Total_Physical_Fiber_km)
  4. sweep_input_power.csv      -> Fig 4: Q-Factor & OSNR vs. Tx_Output_Power_dBm (noting -2 dB pre-loop MUX offset)

Prerequisites (install only after user confirmation):
  py -m pip install matplotlib pandas numpy

Usage:
  py scripts/plot_dwdm_results.py --data-dir results --out-dir results/figures
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
except ImportError as exc:
    print(f"[MISSING PACKAGE] {exc}")
    print("Install required plotting libraries with:")
    print("  py -m pip install matplotlib pandas numpy")
    print("OR run the ready-to-use MATLAB R2025b script immediately:")
    print("  scripts/plot_dwdm_results.m")
    sys.exit(1)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "grid.linestyle": "--",
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "legend.frameon": True,
        "legend.framealpha": 0.92,
    }
)


def _save_fig(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{stem}.png"
    pdf_path = out_dir / f"{stem}.pdf"
    fig.savefig(png_path, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"[SAVED] {png_path} and {pdf_path}")


def plot_wdm_channels(csv_path: Path, out_dir: Path) -> None:
    df = pd.read_csv(csv_path).dropna(subset=["Signal_Power_dBm", "Noise_Power_dBm", "OSNR_dB"])
    if df.empty:
        print(f"[SKIP] {csv_path.name} has no measured values yet.")
        return

    ch = df["Channel"]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=True)

    ax1.plot(ch, df["Signal_Power_dBm"], "-o", color="#1d4ed8", linewidth=1.8, markersize=4.5, label="Signal Power (dBm)")
    ax1.plot(ch, df["Noise_Power_dBm"], "-s", color="#64748b", linewidth=1.5, markersize=4.0, label="Noise Power (dBm)")
    for target in (1, 16, 32):
        sub = df[df["Channel"] == target]
        if not sub.empty:
            ax1.scatter(sub["Channel"], sub["Signal_Power_dBm"], color="#dc2626", s=55, zorder=5)
    ax1.set_ylabel("Optical Power (dBm)")
    ax1.set_title("32-Channel DWDM Spectrum Performance (Measured in OptiSystem WDM Analyzer)")
    ax1.legend(loc="best")

    ax2.plot(ch, df["OSNR_dB"], "-^", color="#047857", linewidth=1.9, markersize=5.0, label="Measured OSNR (dB)")
    mean_osnr = df["OSNR_dB"].mean()
    delta_osnr = df["OSNR_dB"].max() - df["OSNR_dB"].min()
    ax2.axhline(mean_osnr, color="#0f766e", linestyle=":", linewidth=1.3, label=f"Mean OSNR = {mean_osnr:.2f} dB (Δ = {delta_osnr:.2f} dB)")
    for target in (1, 16, 32):
        sub = df[df["Channel"] == target]
        if not sub.empty:
            val = float(sub["OSNR_dB"].iloc[0])
            ax2.scatter(target, val, color="#dc2626", s=60, zorder=5)
            ax2.annotate(f"Ch {target}\n{val:.1f} dB", (target, val), textcoords="offset points", xytext=(0, 8),
                         ha="center", fontsize=8.5, color="#991b1b", fontweight="bold")
    ax2.set_xlabel("DWDM Channel Number (Ch 1 = 193.1 THz ... Ch 32 = 196.2 THz)")
    ax2.set_ylabel("OSNR (dB)")
    ax2.set_xticks(range(1, 33, 2))
    ax2.legend(loc="best")

    fig.tight_layout()
    _save_fig(fig, out_dir, "fig01_wdm_32ch_power_osnr")


def plot_ber_target_channels(csv_path: Path, out_dir: Path) -> None:
    df = pd.read_csv(csv_path).dropna(subset=["Max_Q_Factor", "Min_BER"])
    if df.empty:
        print(f"[SKIP] {csv_path.name} has no measured values yet.")
        return

    labels = [f"Ch {int(r.Channel)}\n({r.Frequency_THz:.1f} THz)" for r in df.itertuples()]
    x = np.arange(len(labels))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4))

    bars = ax1.bar(x, df["Max_Q_Factor"], width=0.52, color=["#2563eb", "#dc2626", "#059669"][: len(x)], edgecolor="#0f172a")
    ax1.axhline(6.0, color="#b45309", linestyle="--", linewidth=1.4, label="Error-Free Threshold (Q = 6)")
    for bar in bars:
        h = bar.get_height()
        ax1.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width() / 2, h), textcoords="offset points",
                     xytext=(0, 5), ha="center", fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Max Q-Factor (linear)")
    ax1.set_title("Max Q-Factor — Target Channels")
    ax1.legend(loc="lower right")

    ber_vals = np.clip(df["Min_BER"].astype(float).values, 1e-40, 1.0)
    ax2.semilogy(x, ber_vals, "o-", color="#7c3aed", linewidth=2.0, markersize=8, label="Measured Min BER")
    ax2.axhline(1e-9, color="#b45309", linestyle="--", linewidth=1.4, label="Standard BER Limit (1e-9)")
    for xi, bv in zip(x, ber_vals):
        ax2.annotate(f"{bv:.2e}", (xi, bv), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("Minimum Bit Error Rate (Min BER)")
    ax2.set_title("Min BER — Target Channels (Log Scale)")
    ax2.legend(loc="best")

    fig.tight_layout()
    _save_fig(fig, out_dir, "fig02_target_channels_q_ber")


def plot_fiber_length_sweep(csv_path: Path, out_dir: Path) -> None:
    df = pd.read_csv(csv_path)
    dist_col = "SMF_Distance_km" if "SMF_Distance_km" in df.columns else "Fiber_Length_km"
    if dist_col not in df.columns:
        print(f"[SKIP] {csv_path.name} missing SMF_Distance_km / Fiber_Length_km column.")
        return
    df = df.dropna(subset=[dist_col, "Q_Ch1", "Q_Ch16", "Q_Ch32"])
    if df.empty:
        print(f"[SKIP] {csv_path.name} has no measured values yet.")
        return

    dist = df[dist_col]
    has_dcf_len = (
        "Total_Physical_Fiber_km" in df.columns
        and df["Total_Physical_Fiber_km"].notna().any()
        and (df["Total_Physical_Fiber_km"] > dist).any()
    )
    x_label = (
        "SMF Transmission Distance (km)  [Total Physical w/ DCF: 60–240 km]"
        if has_dcf_len
        else "SMF Transmission Distance (km)"
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))

    ax1.plot(dist, df["Q_Ch1"], "-o", color="#2563eb", lw=2, label="Ch 1 (193.1 THz)")
    ax1.plot(dist, df["Q_Ch16"], "-s", color="#dc2626", lw=2, label="Ch 16 (194.6 THz, Center Pair)")
    ax1.plot(dist, df["Q_Ch32"], "-^", color="#059669", lw=2, label="Ch 32 (196.2 THz)")
    ax1.axhline(6.0, color="#b45309", linestyle="--", lw=1.3, label="Q = 6 Threshold")
    ax1.set_xlabel(x_label)
    ax1.set_ylabel("Max Q-Factor")
    ax1.set_title("Q-Factor Degradation vs. SMF Distance")
    ax1.legend(loc="best")

    for col, lbl, colr, mrk in [
        ("BER_Ch1", "Ch 1", "#2563eb", "o"),
        ("BER_Ch16", "Ch 16 (Center Pair)", "#dc2626", "s"),
        ("BER_Ch32", "Ch 32", "#059669", "^"),
    ]:
        if col in df.columns and df[col].notna().any():
            ax2.semilogy(dist, np.clip(df[col].astype(float), 1e-40, 1.0), f"-{mrk}", color=colr, lw=2, label=lbl)
    ax2.axhline(1e-9, color="#b45309", linestyle="--", lw=1.3, label="BER = 1e-9")
    ax2.set_xlabel(x_label)
    ax2.set_ylabel("Min BER (Log Scale)")
    ax2.set_title("Min BER vs. SMF Distance")
    ax2.legend(loc="best")

    fig.tight_layout()
    _save_fig(fig, out_dir, "fig03_sweep_fiber_length")


def plot_input_power_sweep(csv_path: Path, out_dir: Path) -> None:
    df = pd.read_csv(csv_path)
    pwr_col = "Tx_Output_Power_dBm" if "Tx_Output_Power_dBm" in df.columns else "Launch_Power_dBm"
    if pwr_col not in df.columns:
        print(f"[SKIP] {csv_path.name} missing Tx_Output_Power_dBm / Launch_Power_dBm column.")
        return
    df = df.dropna(subset=[pwr_col, "Q_Ch1", "Q_Ch16", "Q_Ch32"])
    if df.empty:
        print(f"[SKIP] {csv_path.name} has no measured values yet.")
        return

    pwr = df[pwr_col]
    fig, ax1 = plt.subplots(figsize=(9.5, 5.0))

    ax1.plot(pwr, df["Q_Ch1"], "-o", color="#2563eb", lw=2, label="Q-Factor Ch 1 (193.1 THz)")
    ax1.plot(pwr, df["Q_Ch16"], "-s", color="#dc2626", lw=2.2, label="Q-Factor Ch 16 (Center Pair Ch 16–17)")
    ax1.plot(pwr, df["Q_Ch32"], "-^", color="#059669", lw=2, label="Q-Factor Ch 32 (196.2 THz)")
    ax1.axhline(6.0, color="#b45309", linestyle="--", lw=1.3, label="Q = 6 Threshold")

    idx_opt = df["Q_Ch16"].idxmax()
    p_opt = float(df.loc[idx_opt, pwr_col])
    q_opt = float(df.loc[idx_opt, "Q_Ch16"])
    ax1.axvline(p_opt, color="#7c3aed", linestyle=":", lw=1.4)
    ax1.annotate(f"Optimal Ch 16\n(Tx={p_opt:.1f} dBm, Q={q_opt:.2f})", (p_opt, q_opt),
                 textcoords="offset points", xytext=(10, -24), fontsize=9, fontweight="bold", color="#5b21b6")

    x_label = (
        "Transmitter Output Power per Channel, Tx_Output_Power_dBm (Post-MUX Launch = Tx - 2 dB)"
        if pwr_col == "Tx_Output_Power_dBm"
        else "Launch Power per Channel (dBm)"
    )
    ax1.set_xlabel(x_label)
    ax1.set_ylabel("Max Q-Factor")
    ax1.set_title("Power Sweep Trade-Off: ASE Noise Regime vs. Fiber Nonlinearity Regime")

    if "OSNR_Ch16_dB" in df.columns and df["OSNR_Ch16_dB"].notna().any():
        ax2 = ax1.twinx()
        ax2.plot(pwr, df["OSNR_Ch16_dB"], "--d", color="#0f766e", lw=1.6, label="OSNR Ch 16 (dB)")
        ax2.set_ylabel("OSNR (dB)", color="#0f766e")
        ax2.tick_params(axis="y", labelcolor="#0f766e")
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, loc="best")
    else:
        ax1.legend(loc="best")

    fig.tight_layout()
    _save_fig(fig, out_dir, "fig04_sweep_launch_power")


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot real OptiSystem DWDM simulation exports for EE439")
    parser.add_argument("--data-dir", type=Path, default=Path("results"), help="Directory containing exported CSV files")
    parser.add_argument("--out-dir", type=Path, default=Path("results/figures"), help="Directory to write PNG/PDF figures")
    args = parser.parse_args()

    jobs = [
        ("wdm_analyzer_channels.csv", plot_wdm_channels),
        ("ber_channels_1_16_32.csv", plot_ber_target_channels),
        ("sweep_fiber_length.csv", plot_fiber_length_sweep),
        ("sweep_input_power.csv", plot_input_power_sweep),
    ]

    found_any = False
    for fname, fn in jobs:
        fpath = args.data_dir / fname
        if fpath.exists():
            found_any = True
            fn(fpath, args.out_dir)
        else:
            print(f"[INFO] Optional export not found yet: {fpath}")

    if not found_any:
        print("\nNo measured OptiSystem CSV exports found yet in:", args.data_dir.resolve())
        print("Copy the templates from results/templates/ into results/, fill in your real OptiSystem measurements, and re-run.")


if __name__ == "__main__":
    main()
