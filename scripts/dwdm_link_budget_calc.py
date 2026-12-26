#!/usr/bin/env python3
"""
EE439 Optical Communications — 32-Channel DWDM Analytical Link Budget & ITU-T Grid Calculator
=============================================================================================
Zero-dependency Python 3 standard-library tool.

IMPORTANT (ZERO FABRICATION POLICY):
  All outputs of this script are STRICTLY ANALYTICAL / THEORETICAL REFERENCE BOUNDS
  computed from standard optical fiber physics (ITU-T G.694.1, Friis/ASE OSNR,
  chromatic dispersion, DCF matching, and Kerr nonlinearity thresholds).
  They are NOT OptiSystem simulation results and must NEVER replace measured
  OptiSystem BER, Q-Factor, or OSNR outputs in your lab report.

Usage:
  py scripts/dwdm_link_budget_calc.py
  py scripts/dwdm_link_budget_calc.py --bitrate-gbps 10 --fiber-km 50 --spans 1 --p-ch-dbm 0 --nf-db 4.5
  py scripts/dwdm_link_budget_calc.py --bitrate-gbps 40 --fiber-km 50 --spans 1 --use-dcf
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

# Physical Constants
C_LIGHT_M_S = 299_792_458.0  # Speed of light in vacuum [m/s]
H_PLANCK_J_S = 6.62607015e-34  # Planck constant [J*s]
B_REF_HZ = 12.5e9  # Standard 0.1 nm optical noise reference bandwidth at 1550 nm (~12.5 GHz)


def generate_itut_grid(
    n_channels: int = 32,
    start_freq_thz: float = 193.1,
    spacing_ghz: float = 100.0,
    ref_lambda_nm: float = 1550.0,
    d_ref_ps_nm_km: float = 16.75,
    slope_ps_nm2_km: float = 0.075,
    fiber_km: float = 50.0,
) -> list[dict[str, float | int | str]]:
    """Generate the exact ITU-T G.694.1 DWDM channel grid and per-channel dispersion."""
    rows: list[dict[str, float | int | str]] = []
    spacing_thz = spacing_ghz / 1000.0
    for ch in range(1, n_channels + 1):
        freq_thz = round(start_freq_thz + (ch - 1) * spacing_thz, 6)
        wavelength_nm = (C_LIGHT_M_S / (freq_thz * 1e12)) * 1e9
        d_local = d_ref_ps_nm_km + slope_ps_nm2_km * (wavelength_nm - ref_lambda_nm)
        acc_disp_ps_nm = d_local * fiber_km
        role = ""
        if ch == 1:
            role = "Target Ch 1 (Lowest freq / Longest wavelength)"
        elif ch == 16:
            role = "Target Ch 16 (One of the two center channels Ch 16–17 / Peak XPM-FWM neighbors)"
        elif ch == 32:
            role = "Target Ch 32 (Highest freq / Shortest wavelength)"
        rows.append(
            {
                "Channel": ch,
                "Frequency_THz": round(freq_thz, 4),
                "Wavelength_nm": round(wavelength_nm, 4),
                "Local_Dispersion_ps_nm_km": round(d_local, 4),
                "Accumulated_Disp_SingleSpan_ps_nm": round(acc_disp_ps_nm, 2),
                "Note": role,
            }
        )
    return rows


def compute_analytical_budget(
    n_channels: int = 32,
    start_freq_thz: float = 193.1,
    spacing_ghz: float = 100.0,
    bitrate_gbps: float = 10.0,
    p_ch_dbm: float = 0.0,
    fiber_km: float = 50.0,
    spans: int = 1,
    alpha_smf_db_km: float = 0.2,
    d_smf_ps_nm_km: float = 16.75,
    mux_loss_db: float = 2.0,
    demux_loss_db: float = 2.0,
    connector_margin_db: float = 1.0,
    nf_db: float = 4.5,
    use_dcf: bool = False,
    d_dcf_ps_nm_km: float = -83.75,
    alpha_dcf_db_km: float = 0.5,
) -> dict[str, object]:
    """Compute exact analytical DWDM optical link budget, OSNR, and dispersion bounds."""
    center_freq_thz = start_freq_thz + 0.5 * (n_channels - 1) * (spacing_ghz / 1000.0)
    center_freq_hz = center_freq_thz * 1e12
    center_lambda_nm = (C_LIGHT_M_S / center_freq_hz) * 1e9
    total_bw_thz = (n_channels - 1) * (spacing_ghz / 1000.0)

    # Total transmitter output power across all WDM channels
    p_total_tx_dbm = p_ch_dbm + 10.0 * math.log10(n_channels)
    p_total_tx_mw = 10.0 ** (p_total_tx_dbm / 10.0)

    # Effective fiber launch power after WDM MUX insertion loss (pre-loop)
    p_launch_into_fiber_dbm = p_ch_dbm - mux_loss_db
    p_total_launch_dbm = p_launch_into_fiber_dbm + 10.0 * math.log10(n_channels)
    p_total_launch_mw = 10.0 ** (p_total_launch_dbm / 10.0)

    # Span losses inside Loop Control
    smf_span_loss_db = alpha_smf_db_km * fiber_km
    dcf_km_per_span = abs(d_smf_ps_nm_km * fiber_km / d_dcf_ps_nm_km) if use_dcf else 0.0
    dcf_span_loss_db = alpha_dcf_db_km * dcf_km_per_span if use_dcf else 0.0
    span_fiber_loss_db = smf_span_loss_db + dcf_span_loss_db

    # In-loop EDFA gain matches fiber span loss ONLY (10 dB SMF-only / 15 dB SMF+DCF)
    # so loop iterations do not over-amplify by +mux_loss_db per loop.
    edfa_gain_per_span_db = span_fiber_loss_db

    # Post-EDFA output power per channel (restored to post-MUX fiber launch level per loop)
    post_edfa_output_power_per_ch_dbm = p_launch_into_fiber_dbm - span_fiber_loss_db + edfa_gain_per_span_db
    # Post-EDFA receiver passive losses (DEMUX + connector margin) attenuate signal and ASE equally:
    # they reduce received optical power at the PIN photodiode without altering OSNR.
    post_edfa_rx_passive_loss_db = demux_loss_db + connector_margin_db
    received_optical_power_per_ch_dbm = post_edfa_output_power_per_ch_dbm - post_edfa_rx_passive_loss_db

    # Analytical ASE OSNR (0.1 nm reference bandwidth, two polarizations)
    # Since EDFA Noise Figure F_n ~= 2 * n_sp, total dual-polarization ASE is:
    #   P_ASE = 2 * n_sp * (G - 1) * h * nu * B_ref ~= F_n * G * h * nu * B_ref
    # Therefore: OSNR_dB = P_launch_dBm - L_span_dB - NF_dB - 10*log10(N_spans) - 10*log10(h*nu*B_ref / 1e-3)
    # Note: 10*log10(h*nu*B_ref / 1e-3) at 194.65 THz (~1540 nm) is -57.93 dBm (~ -58 dBm textbook constant).
    quantum_noise_floor_dbm = 10.0 * math.log10((H_PLANCK_J_S * center_freq_hz * B_REF_HZ) / 1e-3)
    # OSNR for N identical amplified spans where in-loop EDFA restores span loss:
    osnr_analytical_db = (
        p_launch_into_fiber_dbm
        - span_fiber_loss_db
        - nf_db
        - 10.0 * math.log10(max(spans, 1))
        - quantum_noise_floor_dbm
    )

    # Effective length Leff = (1 - exp(-alpha_lin * L)) / alpha_lin
    alpha_lin_per_km = alpha_smf_db_km / 4.342944819
    l_eff_km = (1.0 - math.exp(-alpha_lin_per_km * fiber_km)) / alpha_lin_per_km

    # Chromatic Dispersion & Distance Accounting
    total_smf_km = fiber_km * spans
    total_dcf_km = dcf_km_per_span * spans
    total_physical_fiber_km = total_smf_km + total_dcf_km
    uncomp_disp_ps_nm = d_smf_ps_nm_km * total_smf_km
    net_disp_ps_nm = 0.0 if use_dcf else uncomp_disp_ps_nm

    # Approximate 1-dB dispersion-limited distance for NRZ (Agrawal): L_max ~= 104,000 / (|D| * B_Gbps^2)
    disp_limit_1db_km = 104_000.0 / (abs(d_smf_ps_nm_km) * (bitrate_gbps ** 2))
    # Dispersion parameter |beta2| [ps^2/km] = |D| * lambda^2 / (2*pi*c)
    beta2_abs_ps2_km = abs(d_smf_ps_nm_km) * (center_lambda_nm ** 2) / (2.0 * math.pi * C_LIGHT_M_S * 1e-3)
    # Characteristic dispersion length L_D = T0^2 / |beta2| (using T0 ~ 1 / (2 * B) for NRZ pulse edge)
    t_bit_ps = 1000.0 / bitrate_gbps
    l_d_characteristic_km = (t_bit_ps ** 2) / beta2_abs_ps2_km

    # Engineering warnings
    warnings: list[str] = []
    if not use_dcf and total_smf_km > disp_limit_1db_km:
        warnings.append(
            f"CRITICAL DISPERSION WARNING: Total uncompensated SMF ({total_smf_km:.1f} km) exceeds the "
            f"1-dB dispersion limit ({disp_limit_1db_km:.1f} km) at {bitrate_gbps:.1f} Gbps! "
            f"Expect severe eye closure unless you add DCF (~{abs(d_smf_ps_nm_km * fiber_km / d_dcf_ps_nm_km):.2f} km "
            f"per {fiber_km:.0f} km span at D={d_dcf_ps_nm_km} ps/nm/km)."
        )
    if bitrate_gbps >= 40.0 and spacing_ghz <= 100.0:
        warnings.append(
            f"SPECTRAL EFFICIENCY WARNING: {bitrate_gbps:.1f} Gbps on a {spacing_ghz:.0f} GHz grid leaves narrow "
            "guard bands (especially for RZ modulation); watch out for adjacent-channel crosstalk in WDM MUX/DEMUX."
        )
    if p_launch_into_fiber_dbm > 3.0:
        warnings.append(
            f"NONLINEARITY WARNING: Post-MUX fiber launch power {p_launch_into_fiber_dbm:.1f} dBm/ch gives "
            f"{p_total_launch_dbm:.2f} dBm ({p_total_launch_mw:.1f} mW) total aggregate power across 32 channels — "
            "SPM, XPM, and FWM degradation will increase sharply."
        )
    if osnr_analytical_db < 18.0:
        warnings.append(
            f"LOW OSNR WARNING: Analytical OSNR ({osnr_analytical_db:.2f} dB) is low for {bitrate_gbps:.1f} Gbps; "
            "consider increasing launch power slightly or lowering EDFA noise figure."
        )

    # Recommended OptiSystem Global Parameters
    rec_seq_len = 128
    rec_samples_per_bit = 64
    sim_bw_ghz = bitrate_gbps * rec_samples_per_bit

    return {
        "disclaimer": "ANALYTICAL / THEORETICAL REFERENCE ONLY — NOT OPTISYSTEM SIMULATION OUTPUT",
        "inputs": {
            "n_channels": n_channels,
            "start_freq_thz": start_freq_thz,
            "spacing_ghz": spacing_ghz,
            "bitrate_gbps": bitrate_gbps,
            "tx_output_power_per_ch_dbm": p_ch_dbm,
            "fiber_km_per_span": fiber_km,
            "spans": spans,
            "smf_transmission_distance_km": total_smf_km,
            "total_physical_fiber_length_km": round(total_physical_fiber_km, 2),
            "alpha_smf_db_km": alpha_smf_db_km,
            "d_smf_ps_nm_km": d_smf_ps_nm_km,
            "mux_loss_db": mux_loss_db,
            "demux_loss_db": demux_loss_db,
            "connector_margin_db": connector_margin_db,
            "edfa_nf_db": nf_db,
            "use_dcf": use_dcf,
            "d_dcf_ps_nm_km": d_dcf_ps_nm_km if use_dcf else None,
            "alpha_dcf_db_km": alpha_dcf_db_km if use_dcf else None,
        },
        "spectral_summary": {
            "band_designation": "Extended C-band (~1528–1552.5 nm)",
            "first_channel_thz": start_freq_thz,
            "last_channel_thz": round(start_freq_thz + total_bw_thz, 4),
            "center_frequency_thz": round(center_freq_thz, 4),
            "center_wavelength_nm": round(center_lambda_nm, 4),
            "center_channel_pair": "Ch 16 (194.6 THz) & Ch 17 (194.7 THz)",
            "total_optical_bandwidth_thz": round(total_bw_thz, 4),
            "aggregate_tx_output_power_dbm": round(p_total_tx_dbm, 2),
            "aggregate_tx_output_power_mw": round(p_total_tx_mw, 2),
            "aggregate_post_mux_launch_power_dbm": round(p_total_launch_dbm, 2),
            "aggregate_post_mux_launch_power_mw": round(p_total_launch_mw, 2),
        },
        "link_budget": {
            "tx_output_power_per_ch_dbm": round(p_ch_dbm, 2),
            "mux_loss_db": round(mux_loss_db, 2),
            "post_mux_fiber_launch_power_per_ch_dbm": round(p_launch_into_fiber_dbm, 2),
            "smf_loss_per_span_db": round(smf_span_loss_db, 2),
            "dcf_length_per_span_km": round(dcf_km_per_span, 2),
            "dcf_loss_per_span_db": round(dcf_span_loss_db, 2),
            "total_fiber_loss_per_span_db": round(span_fiber_loss_db, 2),
            "in_loop_edfa_gain_db": round(edfa_gain_per_span_db, 2),
            "post_edfa_output_power_per_ch_dbm": round(post_edfa_output_power_per_ch_dbm, 2),
            "demux_loss_db": round(demux_loss_db, 2),
            "connector_margin_db": round(connector_margin_db, 2),
            "post_edfa_rx_passive_loss_db": round(post_edfa_rx_passive_loss_db, 2),
            "received_optical_power_per_ch_dbm": round(received_optical_power_per_ch_dbm, 2),
            "post_edfa_loss_osnr_note": (
                "demux_loss_db and connector_margin_db occur after the EDFA; they attenuate "
                "signal and ASE noise equally and therefore do not alter OSNR (only received optical power)."
            ),
            "effective_length_leff_km": round(l_eff_km, 2),
            "quantum_noise_floor_0_1nm_dbm": round(quantum_noise_floor_dbm, 2),
            "analytical_osnr_0_1nm_db": round(osnr_analytical_db, 2),
        },
        "dispersion_analysis": {
            "beta2_abs_ps2_km": round(beta2_abs_ps2_km, 2),
            "uncompensated_dispersion_ps_nm": round(uncomp_disp_ps_nm, 2),
            "net_residual_dispersion_ps_nm": round(net_disp_ps_nm, 2),
            "nrz_1db_dispersion_limit_km": round(disp_limit_1db_km, 2),
            "characteristic_ld_km": round(l_d_characteristic_km, 2),
            "dcf_km_needed_for_full_comp_per_span": round(abs(d_smf_ps_nm_km * fiber_km / d_dcf_ps_nm_km), 2),
        },
        "optisystem_global_recommendations": {
            "bit_rate_bps": int(bitrate_gbps * 1e9),
            "sequence_length_bits": rec_seq_len,
            "samples_per_bit": rec_samples_per_bit,
            "per_channel_sim_bandwidth_ghz": sim_bw_ghz,
            "reference_frequency_thz": round(center_freq_thz, 4),
        },
        "engineering_warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="EE439 32-Channel DWDM Analytical Link Budget & ITU-T Grid Calculator"
    )
    parser.add_argument("--channels", type=int, default=32, help="Number of WDM channels (default: 32)")
    parser.add_argument("--start-thz", type=float, default=193.1, help="Start frequency in THz (default: 193.1)")
    parser.add_argument("--spacing-ghz", type=float, default=100.0, help="Channel spacing in GHz (default: 100)")
    parser.add_argument("--bitrate-gbps", type=float, default=10.0, help="Bit rate per channel in Gbps (default: 10)")
    parser.add_argument("--p-ch-dbm", type=float, default=0.0, help="Transmitter output power per channel in dBm (default: 0)")
    parser.add_argument("--mux-loss-db", type=float, default=2.0, help="WDM MUX insertion loss in dB (default: 2.0)")
    parser.add_argument("--demux-loss-db", type=float, default=2.0, help="WDM DEMUX insertion loss in dB (default: 2.0)")
    parser.add_argument("--connector-margin-db", type=float, default=1.0, help="Post-EDFA connector/splice margin in dB (default: 1.0)")
    parser.add_argument("--fiber-km", type=float, default=50.0, help="SMF length per span in km (default: 50)")
    parser.add_argument("--spans", type=int, default=1, help="Number of loop spans (default: 1)")
    parser.add_argument("--nf-db", type=float, default=4.5, help="EDFA Noise Figure in dB (default: 4.5)")
    parser.add_argument("--use-dcf", action="store_true", help="Include matching DCF per span")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "results" / "analytical",
        help="Output directory for analytical CSV & JSON files",
    )
    args = parser.parse_args()

    grid = generate_itut_grid(
        n_channels=args.channels,
        start_freq_thz=args.start_thz,
        spacing_ghz=args.spacing_ghz,
        fiber_km=args.fiber_km,
    )
    budget = compute_analytical_budget(
        n_channels=args.channels,
        start_freq_thz=args.start_thz,
        spacing_ghz=args.spacing_ghz,
        bitrate_gbps=args.bitrate_gbps,
        p_ch_dbm=args.p_ch_dbm,
        fiber_km=args.fiber_km,
        spans=args.spans,
        mux_loss_db=args.mux_loss_db,
        demux_loss_db=args.demux_loss_db,
        connector_margin_db=args.connector_margin_db,
        nf_db=args.nf_db,
        use_dcf=args.use_dcf,
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    grid_csv = args.out_dir / "itut_g694_1_32ch_grid.csv"
    budget_json = args.out_dir / "analytical_link_budget.json"

    with grid_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(grid[0].keys()))
        writer.writeheader()
        writer.writerows(grid)

    with budget_json.open("w", encoding="utf-8") as f:
        json.dump(budget, f, indent=2)

    # Pretty Console Summary
    print("=" * 82)
    print("EE439 32-CHANNEL DWDM — ANALYTICAL / THEORETICAL REFERENCE (NOT SIMULATED)")
    print("=" * 82)
    spec = budget["spectral_summary"]
    lb = budget["link_budget"]
    disp = budget["dispersion_analysis"]
    inp = budget["inputs"]
    print(f"Channels        : {args.channels} ({spec['first_channel_thz']} -> {spec['last_channel_thz']} THz, "
          f"Extended C-band, spacing {args.spacing_ghz} GHz, BW = {spec['total_optical_bandwidth_thz']} THz)")
    print(f"Band Center     : {spec['center_frequency_thz']} THz ({spec['center_wavelength_nm']} nm | {spec['center_channel_pair']})")
    print(f"Bit Rate        : {args.bitrate_gbps} Gbps/ch  |  Aggregate Capacity = {args.channels * args.bitrate_gbps:.0f} Gbps")
    print(f"Tx Output Power : {lb['tx_output_power_per_ch_dbm']} dBm/ch  |  Aggregate = {spec['aggregate_tx_output_power_dbm']} dBm "
          f"({spec['aggregate_tx_output_power_mw']} mW)")
    print(f"Post-MUX Launch : {lb['post_mux_fiber_launch_power_per_ch_dbm']} dBm/ch (after {lb['mux_loss_db']} dB MUX loss)  |  "
          f"Aggregate = {spec['aggregate_post_mux_launch_power_dbm']} dBm ({spec['aggregate_post_mux_launch_power_mw']} mW)")
    print(f"Fiber Distance  : SMF = {inp['smf_transmission_distance_km']} km | "
          f"Total Physical Fiber (SMF+DCF) = {inp['total_physical_fiber_length_km']} km "
          f"(DCF: {'ON, ' + str(lb['dcf_length_per_span_km']) + ' km/span' if args.use_dcf else 'OFF'})")
    print(f"In-Loop EDFA    : Span Loss = {lb['total_fiber_loss_per_span_db']} dB/span  |  In-Loop EDFA Gain = {lb['in_loop_edfa_gain_db']} dB")
    print(f"Post-EDFA Rx Pwr: {lb['received_optical_power_per_ch_dbm']} dBm/ch at PIN "
          f"(after {lb['demux_loss_db']} dB DEMUX + {lb['connector_margin_db']} dB margin = {lb['post_edfa_rx_passive_loss_db']} dB; does NOT alter OSNR)")
    print(f"Analytical OSNR : {lb['analytical_osnr_0_1nm_db']} dB (in 0.1 nm ref BW, NF = {args.nf_db} dB)")
    print(f"Dispersion      : {disp['uncompensated_dispersion_ps_nm']} ps/nm raw | "
          f"{disp['net_residual_dispersion_ps_nm']} ps/nm net | 1-dB NRZ limit = {disp['nrz_1db_dispersion_limit_km']} km")
    print("-" * 78)
    print("Target Channels (ITU-T G.694.1):")
    for ch_idx in (0, 15, args.channels - 1):
        if ch_idx < len(grid):
            r = grid[ch_idx]
            print(f"  Ch {r['Channel']:2d}: {r['Frequency_THz']:8.4f} THz | {r['Wavelength_nm']:9.4f} nm | "
                  f"D={r['Local_Dispersion_ps_nm_km']:6.3f} ps/(nm*km) | {r['Note']}")
    if budget["engineering_warnings"]:
        print("-" * 78)
        print("ENGINEERING WARNINGS:")
        for w in budget["engineering_warnings"]:
            print(f"  [!] {w}")
    print("-" * 78)
    print(f"Saved ITU-T Grid CSV     : {grid_csv}")
    print(f"Saved Analytical JSON    : {budget_json}")


if __name__ == "__main__":
    main()
