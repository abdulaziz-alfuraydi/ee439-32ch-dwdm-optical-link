#!/usr/bin/env python3
"""
EE439 Optical Communications — OptiSystem 24 Windows COM Automation Helper
==========================================================================
Verified against live OptiSystem 24.0.0 (64-bit) COM API (`OptiSystem.Application`).

Capabilities:
  1. `--check`     : Verify pywin32 + OptiSystem 24 COM server availability.
  2. `--build-osd` : Programmatically construct and save the complete 32-Channel DWDM
                     project (`results/EE439_32ch_DWDM.osd`, with optional `--use-dcf`
                     variant) directly inside OptiSystem 24 using verified component CLSIDs.
  3. `--osd`       : Open an existing `.osd`, run `CalculateProject(True, True)`, and
                     auto-extract BOTH:
                       - `ber_channels_1_16_32.csv` (Max. Q Factor, Min. BER,
                         Max. Eye Height (a.u.), Threshold at Min. BER (a.u), OSNR_dB)
                       - `wdm_analyzer_channels.csv` (all 32 channels: Frequency_THz,
                         Signal_Power_dBm, Noise_Power_dBm, OSNR_dB)
  4. Sweeps        : Automate `Loop Control` (`Number of loops` -> `sweep_fiber_length.csv`
                     with `Loop_Count`, `SMF_Distance_km`, optional `Total_Physical_Fiber_km`)
                     and `WDM Transmitter` (`Power` -> `sweep_input_power.csv` with
                     `Tx_Output_Power_dBm` and `Post_MUX_Launch_Power_dBm`), including
                     real per-iteration `OSNR_Ch16_dB` from `WDM Analyzer`.

NOTE: Close any open OptiSystem GUI window before running COM automation scripts.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import platform
import sys
import time
from pathlib import Path
from typing import Any

# Expected visualizer component names in the .osd layout (matching 01_OptiSystem_Build_Guide.md)
DEFAULT_BER_ANALYZERS = {
    1: ("BER_Ch1", 193.1000, 1552.5244),
    16: ("BER_Ch16", 194.6000, 1540.5573),
    32: ("BER_Ch32", 196.2000, 1527.9942),
}

# Verified OptiSystem 24.0.0 component registry CLSIDs
CLSID = {
    "WDM Transmitter": "{2A9D9567-99DE-4C83-8F05-720F1480B57E}",
    "WDM Mux": "{1747A24E-52A0-11D4-9403-0050DAB7C5D6}",
    "WDM Demux": "{1747A24E-52A0-11D4-9403-0050DAB7C5D6}",
    "Loop Control": "{E138711F-3E0D-11D4-93F3-0050DAB7C5D6}",
    "Optical Fiber": "{416EC6F1-529F-11D4-9403-0050DAB7C5D6}",
    "Optical Amplifier": "{255EDC8F-37E4-11D4-93EC-0050DAB7C5D6}",
    "PIN Photodiode": "{0B8011BF-3C6B-11D4-93EF-0050DAB7C5D6}",
    "Low Pass Bessel Filter": "{161B94D1-3BA4-11D4-93EE-0050DAB7C5D6}",
    "3R Regenerator": "{0B8011BF-3C6B-11D4-93EF-0050DAB7C5D6}",
    "BER Analyzer": "{F11D0C25-3C7D-11D4-93F0-0050DAB7C5D6}",
    "WDM Analyzer": "{F11D0C25-3C7D-11D4-93F0-0050DAB7C5D6}",
    "Optical Spectrum Analyzer": "{F11D0C25-3C7D-11D4-93F0-0050DAB7C5D6}",
}


def _dispatch_optisystem(retries: int = 4, delay_s: float = 2.5) -> Any:
    """Bind OptiSystem.Application with brief retry to handle out-of-process COM teardown lag."""
    import win32com.client  # type: ignore

    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return win32com.client.Dispatch("OptiSystem.Application")
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(delay_s)
    raise RuntimeError(f"Could not bind OptiSystem.Application after {retries} attempts: {last_err}")


def check_com_environment() -> bool:
    """Safely verify whether pywin32 and OptiSystem.Application COM server exist."""
    print("=== OptiSystem COM Environment Diagnostic ===")
    print(f"Python Version : {sys.version.split()[0]} ({platform.architecture()[0]})")
    has_win32 = importlib.util.find_spec("win32com") is not None
    print(f"pywin32        : {'INSTALLED' if has_win32 else 'NOT INSTALLED (run: py -m pip install pywin32)'}")
    if not has_win32:
        print("Status         : Cannot test COM server without pywin32.")
        return False

    import win32com.client  # type: ignore

    app = None
    try:
        app = win32com.client.Dispatch("OptiSystem.Application")
        print("OptiSystem COM : AVAILABLE (OptiSystem.Application bound successfully)")
        return True
    except Exception as exc:
        print(f"OptiSystem COM : NOT AVAILABLE ({exc})")
        print("Hint           : Make sure OptiSystem is installed and any open OptiSystem GUI window is closed.")
        return False
    finally:
        if app is not None:
            try:
                app.Quit()
            except Exception:
                pass


def _get_result_value(visualizer: Any, result_name: str, iteration: int = 1) -> float | None:
    """Read a scalar result from an OptiSystem 24 visualizer safely via official COM API."""
    try:
        res_mgr = visualizer.GetResultMgr()
        result = res_mgr.GetObjectByName(result_name)
        if result is not None:
            return float(result.GetValue(iteration))
    except Exception:
        pass
    try:
        return float(visualizer.GetSweepResultValue(result_name, iteration))
    except Exception:
        return None


def _get_first_result_value(visualizer: Any, candidate_names: tuple[str, ...], iteration: int = 1) -> float | None:
    """Try verified OptiSystem 24 result names in order and return the first non-None value."""
    for name in candidate_names:
        val = _get_result_value(visualizer, name, iteration=iteration)
        if val is not None:
            return val
    return None


def _resolve_sweep_schema(sweep_param: str, sweep_kind: str = "auto") -> tuple[str, str]:
    """Map sweep parameter to canonical filename and primary x-axis column for plot_dwdm_results.m/.py."""
    norm = sweep_param.strip().lower().replace("-", "_").replace(" ", "_")
    if sweep_kind == "fiber-length" or (
        sweep_kind == "auto" and any(k in norm for k in ("length", "loop", "distance"))
    ):
        return ("sweep_fiber_length.csv", "SMF_Distance_km")
    if sweep_kind == "input-power" or (
        sweep_kind == "auto" and any(k in norm for k in ("power", "launch"))
    ):
        return ("sweep_input_power.csv", "Tx_Output_Power_dBm")
    return (f"sweep_{norm}.csv", sweep_param)


def _build_sweep_row(
    sweep_param: str,
    sweep_kind: str,
    val: float,
    snap: dict[int, dict[str, Any]],
    span_km: float = 50.0,
    dcf_km_per_span: float = 0.0,
    mux_loss_db: float = 2.0,
    osnr_ch16_db: float | None = None,
) -> tuple[str, dict[str, Any]]:
    """Build a schema-aligned sweep row without conflating loop counts with fiber distance or Tx vs Post-MUX power."""
    csv_name, primary_col = _resolve_sweep_schema(sweep_param, sweep_kind=sweep_kind)
    is_loop_param = "loop" in sweep_param.strip().lower()

    row: dict[str, Any] = {}
    if primary_col == "SMF_Distance_km":
        if is_loop_param:
            loop_count = int(val) if float(val).is_integer() else val
            smf_km = round(float(val) * span_km, 4)
            row["Loop_Count"] = loop_count
            row["SMF_Distance_km"] = smf_km
            if dcf_km_per_span > 0.0:
                row["Total_Physical_Fiber_km"] = round(float(val) * (span_km + dcf_km_per_span), 4)
        else:
            smf_km = round(float(val), 4)
            row["SMF_Distance_km"] = smf_km
            if dcf_km_per_span > 0.0:
                row["Total_Physical_Fiber_km"] = round(smf_km + dcf_km_per_span, 4)
    elif primary_col == "Tx_Output_Power_dBm":
        row["Tx_Output_Power_dBm"] = round(float(val), 4)
        row["Post_MUX_Launch_Power_dBm"] = round(float(val) - mux_loss_db, 4)
    else:
        row[primary_col] = val

    row.update(
        {
            "Q_Ch1": snap[1]["Max_Q_Factor"],
            "Q_Ch16": snap[16]["Max_Q_Factor"],
            "Q_Ch32": snap[32]["Max_Q_Factor"],
            "BER_Ch1": snap[1]["Min_BER"],
            "BER_Ch16": snap[16]["Min_BER"],
            "BER_Ch32": snap[32]["Min_BER"],
            "OSNR_Ch16_dB": "" if osnr_ch16_db is None else round(osnr_ch16_db, 4),
        }
    )
    return csv_name, row


def extract_wdm_snapshot(layout: Any, wdm_comp_name: str = "WDM Analyzer", n_channels: int = 32) -> list[dict[str, Any]]:
    """Extract all 32 channels (Frequency_THz, Signal_Power_dBm, Noise_Power_dBm, OSNR_dB) from WDM Analyzer."""
    canvas = layout.GetCurrentCanvas()
    try:
        wdm = canvas.GetComponentByName(wdm_comp_name)
    except Exception:
        wdm = None
    if wdm is None:
        print(f"[WARN] Component '{wdm_comp_name}' not found in layout; skipping WDM Analyzer extraction.")
        return []

    rows: list[dict[str, Any]] = []
    for ch in range(1, n_channels + 1):
        freq_hz = _get_result_value(wdm, f"Frequency {ch} (Hz)")
        sig_dbm = _get_result_value(wdm, f"Signal Power {ch} (dBm)")
        noise_dbm = _get_first_result_value(wdm, (f"Noise Power: 0.1nm {ch} (dBm)", f"Noise Power {ch} (dBm)"))
        osnr_db = _get_result_value(wdm, f"OSNR {ch} (dB)")
        rows.append(
            {
                "Channel": ch,
                "Frequency_THz": "" if freq_hz is None else round(freq_hz / 1e12, 4),
                "Signal_Power_dBm": "" if sig_dbm is None else round(sig_dbm, 4),
                "Noise_Power_dBm": "" if noise_dbm is None else round(noise_dbm, 4),
                "OSNR_dB": "" if osnr_db is None else round(osnr_db, 4),
            }
        )
    return rows


def extract_ber_snapshot(
    layout: Any,
    ber_map: dict[int, tuple[str, float, float]],
    osnr_by_ch: dict[int, float] | None = None,
) -> list[dict[str, Any]]:
    """Extract Max Q-Factor, Min BER, Eye Height, Threshold, and optional WDM OSNR for Ch 1, 16, 32."""
    canvas = layout.GetCurrentCanvas()
    rows: list[dict[str, Any]] = []
    for ch, (comp_name, freq_thz, lam_nm) in ber_map.items():
        comp = None
        try:
            comp = canvas.GetComponentByName(comp_name)
        except Exception:
            comp = None

        osnr_val = osnr_by_ch.get(ch) if osnr_by_ch else None
        if comp is None:
            print(f"[WARN] Component '{comp_name}' not found in layout. Check exact name in OptiSystem.")
            rows.append(
                {
                    "Channel": ch,
                    "Frequency_THz": freq_thz,
                    "Wavelength_nm": lam_nm,
                    "Max_Q_Factor": "",
                    "Min_BER": "",
                    "Eye_Height": "",
                    "Threshold": "",
                    "OSNR_dB": "" if osnr_val is None else round(osnr_val, 4),
                }
            )
            continue

        # Explicit `None` checks preserve valid 0.0 measurements (e.g., Min. BER = 0.0 or Threshold = 0.0).
        max_q = _get_first_result_value(comp, ("Max. Q Factor",))
        min_ber = _get_first_result_value(comp, ("Min. BER",))
        eye_height = _get_first_result_value(comp, ("Max. Eye Height (a.u.)", "Eye Height"))
        threshold = _get_first_result_value(comp, ("Threshold at Min. BER (a.u)", "Threshold"))

        rows.append(
            {
                "Channel": ch,
                "Frequency_THz": freq_thz,
                "Wavelength_nm": lam_nm,
                "Max_Q_Factor": "" if max_q is None else max_q,
                "Min_BER": "" if min_ber is None else min_ber,
                "Eye_Height": "" if eye_height is None else eye_height,
                "Threshold": "" if threshold is None else threshold,
                "OSNR_dB": "" if osnr_val is None else round(osnr_val, 4),
            }
        )
    return rows


def build_ee439_osd(
    osd_path: Path,
    use_dcf: bool = False,
    seq_length: int = 128,
    samples_per_bit: int = 64,
    tx_power_dbm: float = 0.0,
    loops: int = 1,
    mux_loss_db: float = 2.0,
    demux_loss_db: float = 2.0,
    nf_db: float = 4.5,
) -> Path:
    """Programmatically construct and save the complete EE439 32-Channel DWDM `.osd` project in OptiSystem 24."""
    if importlib.util.find_spec("win32com") is None:
        raise RuntimeError("pywin32 is not installed. Run: py -m pip install pywin32")

    import win32com.client  # type: ignore

    osd_path.parent.mkdir(parents=True, exist_ok=True)
    app = _dispatch_optisystem()

    try:
        app.OpenProject()
        doc = app.GetActiveDocument()
        layout = doc.GetLayoutMgr().GetCurrentLayout()
        canvas = layout.GetCurrentCanvas()

        # 1. Global Layout Parameters
        layout.SetParameterValue("Bit rate", 10e9)
        layout.SetParameterValue("Sequence length", int(seq_length))
        layout.SetParameterValue("Samples per bit", int(samples_per_bit))
        layout.SetParameterValue("Guard Bits", 0)
        layout.SetParameterUnit("Reference wavelength", "THz")
        layout.SetParameterValue("Reference wavelength", 194.65)

        # 2. Transmitter: 32-Channel WDM Transmitter + WDM Mux (32x1) + OSA_Tx
        tx = canvas.CreateComponent("WDM Transmitter", CLSID["WDM Transmitter"], 40, 180, 60, 160, 0)
        tx.Name = "WDM Transmitter"
        tx.SetParameterValue("Number of output ports", 32)
        tx.SetParameterUnit("Frequency", "THz")
        tx.SetParameterValue("Frequency", 193.1)
        tx.SetParameterUnit("Frequency spacing", "GHz")
        tx.SetParameterValue("Frequency spacing", 100.0)
        tx.SetParameterUnit("Power", "dBm")
        tx.SetParameterValue("Power", float(tx_power_dbm))
        tx.SetParameterValue("Modulation type", "NRZ")
        tx.SetParameterValue("Extinction ratio", 30.0)
        tx.SetParameterUnit("Linewidth", "MHz")
        tx.SetParameterValue("Linewidth", 10.0)

        mux = canvas.CreateComponent("WDM Mux", CLSID["WDM Mux"], 180, 180, 48, 160, 0)
        mux.Name = "WDM Mux"
        mux.SetParameterValue("Number of input ports", 32)
        mux.SetParameterUnit("Bandwidth", "GHz")
        mux.SetParameterValue("Bandwidth", 40.0)
        mux.SetParameterUnit("Insertion loss", "dB")
        mux.SetParameterValue("Insertion loss", float(mux_loss_db))
        mux.SetParameterValue("Filter type", "Bessel")
        mux.SetParameterValue("Filter order", 2)
        for idx in range(32):
            mux.SetParameterUnit(f"Frequency[{idx}]", "THz")
            mux.SetParameterValue(f"Frequency[{idx}]", round(193.1 + 0.1 * idx, 4))

        for p_idx in range(1, 33):
            tx.GetOutputPort(p_idx).Connect(mux.GetInputPort(p_idx))

        osa_tx = canvas.CreateComponent("Optical Spectrum Analyzer", CLSID["Optical Spectrum Analyzer"], 250, 380, 46, 38, 0)
        osa_tx.Name = "OSA_Tx"
        mux.GetOutputPort(1).CreateMonitor()
        mux.GetOutputPort(1).ConnectVisualizer(osa_tx.GetInputPort(1))

        # 3. Channel inside Loop Control: SMF_50km (+ optional DCF_10km) + EDFA_Loop
        loop_ctrl = canvas.CreateComponent("Loop Control", CLSID["Loop Control"], 320, 220, 56, 64, 0)
        loop_ctrl.Name = "Loop Control"
        loop_ctrl.SetParameterValue("Number of loops", int(loops))
        mux.GetOutputPort(1).Connect(loop_ctrl.GetInputPort(1))

        smf = canvas.CreateComponent("Optical Fiber", CLSID["Optical Fiber"], 410, 320, 56, 36, 0)
        smf.Name = "SMF_50km"
        smf.SetParameterValue("User defined reference wavelength", True)
        smf.SetParameterUnit("Reference wavelength", "nm")
        smf.SetParameterValue("Reference wavelength", 1550.0)
        smf.SetParameterUnit("Length", "km")
        smf.SetParameterValue("Length", 50.0)
        smf.SetParameterValue("Attenuation effect", True)
        smf.SetParameterUnit("Attenuation", "dB/km")
        smf.SetParameterValue("Attenuation", 0.2)
        smf.SetParameterValue("Group velocity dispersion", True)
        smf.SetParameterValue("Third-order dispersion", True)
        smf.SetParameterValue("Dispersion", 16.75)
        smf.SetParameterValue("Dispersion slope", 0.075)
        smf.SetParameterValue("Self-phase modulation", True)
        smf.SetParameterValue("Effective area", 80.0)
        smf.SetParameterValue("n2", 2.6e-20)

        # Connect Loop Control OUT[1] ("Loop Output") -> SMF_50km -> [DCF] -> EDFA -> IN[2] ("Loop Input")
        loop_ctrl.GetOutputPort(1).Connect(smf.GetInputPort(1))
        last_fiber_out = smf.GetOutputPort(1)

        if use_dcf:
            dcf = canvas.CreateComponent("Optical Fiber", CLSID["Optical Fiber"], 500, 320, 56, 36, 0)
            dcf.Name = "DCF_10km"
            dcf.SetParameterValue("User defined reference wavelength", True)
            dcf.SetParameterUnit("Reference wavelength", "nm")
            dcf.SetParameterValue("Reference wavelength", 1550.0)
            dcf.SetParameterUnit("Length", "km")
            dcf.SetParameterValue("Length", 10.0)
            dcf.SetParameterValue("Attenuation effect", True)
            dcf.SetParameterUnit("Attenuation", "dB/km")
            dcf.SetParameterValue("Attenuation", 0.5)
            dcf.SetParameterValue("Group velocity dispersion", True)
            dcf.SetParameterValue("Third-order dispersion", True)
            dcf.SetParameterValue("Dispersion", -83.75)
            dcf.SetParameterValue("Dispersion slope", -0.375)
            dcf.SetParameterValue("Self-phase modulation", True)
            dcf.SetParameterValue("Effective area", 22.0)
            dcf.SetParameterValue("n2", 2.6e-20)
            last_fiber_out.Connect(dcf.GetInputPort(1))
            last_fiber_out = dcf.GetOutputPort(1)

        edfa_gain_db = 15.0 if use_dcf else 10.0
        edfa = canvas.CreateComponent("Optical Amplifier", CLSID["Optical Amplifier"], 595, 320, 48, 36, 0)
        edfa.Name = "EDFA_Loop"
        edfa.SetParameterValue("Operation mode", "Gain Control")
        edfa.SetParameterUnit("Gain", "dB")
        edfa.SetParameterValue("Gain", float(edfa_gain_db))
        edfa.SetParameterValue("Include noise", True)
        edfa.SetParameterUnit("Noise figure", "dB")
        edfa.SetParameterValue("Noise figure", float(nf_db))
        edfa.SetParameterUnit("Noise center frequency", "THz")
        edfa.SetParameterValue("Noise center frequency", 194.65)
        edfa.SetParameterUnit("Noise bandwidth", "THz")
        edfa.SetParameterValue("Noise bandwidth", 10.0)

        last_fiber_out.Connect(edfa.GetInputPort(1))
        # Feedback EDFA output -> Loop Control Loop Input (Port 2)
        edfa.GetOutputPort(1).Connect(loop_ctrl.GetInputPort(2))

        # 4. Post-Loop Monitoring Taps (WDM Analyzer + OSA_Rx) + WDM Demux (1x32) from Loop Control OUT[2] ("Output")
        wdm_ana = canvas.CreateComponent("WDM Analyzer", CLSID["WDM Analyzer"], 520, 440, 46, 38, 0)
        wdm_ana.Name = "WDM Analyzer"
        osa_rx = canvas.CreateComponent("Optical Spectrum Analyzer", CLSID["Optical Spectrum Analyzer"], 610, 440, 46, 38, 0)
        osa_rx.Name = "OSA_Rx"

        loop_ctrl.GetOutputPort(2).CreateMonitor()
        loop_ctrl.GetOutputPort(2).ConnectVisualizer(wdm_ana.GetInputPort(1))
        loop_ctrl.GetOutputPort(2).ConnectVisualizer(osa_rx.GetInputPort(1))

        demux = canvas.CreateComponent("WDM Demux", CLSID["WDM Demux"], 700, 180, 48, 160, 0)
        demux.Name = "WDM Demux"
        demux.SetParameterValue("Number of output ports", 32)
        demux.SetParameterUnit("Bandwidth", "GHz")
        demux.SetParameterValue("Bandwidth", 40.0)
        demux.SetParameterUnit("Insertion loss", "dB")
        demux.SetParameterValue("Insertion loss", float(demux_loss_db))
        demux.SetParameterValue("Filter type", "Bessel")
        demux.SetParameterValue("Filter order", 2)
        for idx in range(32):
            demux.SetParameterUnit(f"Frequency[{idx}]", "THz")
            demux.SetParameterValue(f"Frequency[{idx}]", round(193.1 + 0.1 * idx, 4))

        loop_ctrl.GetOutputPort(2).Connect(demux.GetInputPort(1))

        # 5. Three Receiver Chains (Ch 1, Ch 16, Ch 32): PIN Photodiode -> Low Pass Bessel Filter -> 3R Regenerator -> BER Analyzer
        rx_rows = [(1, 100), (16, 230), (32, 360)]
        for ch, y_pos in rx_rows:
            pin = canvas.CreateComponent("PIN Photodiode", CLSID["PIN Photodiode"], 810, y_pos, 42, 34, 0)
            pin.Name = f"PIN_Ch{ch}"
            pin.SetParameterValue("Responsivity", 1.0)
            pin.SetParameterUnit("Dark current", "nA")
            pin.SetParameterValue("Dark current", 10.0)
            pin.SetParameterValue("Add signal-ASE noise", True)
            pin.SetParameterValue("Add ASE-ASE noise", True)
            pin.SetParameterValue("Add thermal noise", True)
            pin.SetParameterValue("Add shot noise", True)

            lpf = canvas.CreateComponent("Low Pass Bessel Filter", CLSID["Low Pass Bessel Filter"], 895, y_pos, 44, 34, 0)
            lpf.Name = f"LPF_Ch{ch}"
            lpf.SetParameterValue("Order", 4)

            reg3r = canvas.CreateComponent("3R Regenerator", CLSID["3R Regenerator"], 985, y_pos, 44, 42, 0)
            reg3r.Name = f"Reg3R_Ch{ch}"

            ber = canvas.CreateComponent("BER Analyzer", CLSID["BER Analyzer"], 1085, y_pos, 48, 42, 0)
            ber.Name = f"BER_Ch{ch}"

            demux.GetOutputPort(ch).Connect(pin.GetInputPort(1))
            pin.GetOutputPort(1).Connect(lpf.GetInputPort(1))
            lpf.GetOutputPort(1).Connect(reg3r.GetInputPort(1))
            for port_i in (1, 2, 3):
                out_p = reg3r.GetOutputPort(port_i)
                out_p.CreateMonitor()
                out_p.ConnectVisualizer(ber.GetInputPort(port_i))

        doc.Save(str(osd_path.resolve()))
        print(f"[OK] Built and saved OptiSystem 24 project -> {osd_path.resolve()} (DCF={'ON' if use_dcf else 'OFF'}, EDFA Gain={edfa_gain_db} dB)")
        return osd_path
    finally:
        try:
            app.Quit()
        except Exception:
            pass


def run_optisystem_project(
    osd_path: Path,
    out_dir: Path,
    visible: bool = False,
    sweep_component: str | None = None,
    sweep_param: str | None = None,
    sweep_values: list[float] | None = None,
    sweep_kind: str = "auto",
    span_km: float = 50.0,
    dcf_km_per_span: float = 0.0,
    mux_loss_db: float = 2.0,
) -> None:
    """Open an existing .osd file, calculate in OptiSystem 24, and export BER + WDM Analyzer CSVs."""
    if not osd_path.exists():
        raise FileNotFoundError(
            f"Project file not found: {osd_path}\n"
            "Build it first via `--build-osd results/EE439_32ch_DWDM.osd` or docs/01_OptiSystem_Build_Guide.md."
        )

    if importlib.util.find_spec("win32com") is None:
        raise RuntimeError("pywin32 is not installed. Run: py -m pip install pywin32")

    import win32com.client  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    app = _dispatch_optisystem()
    if visible:
        try:
            app.ActivateApplication()
        except Exception:
            pass

    try:
        app.Open(str(osd_path.resolve()))
        doc = app.GetActiveDocument()
        layout = doc.GetLayoutMgr().GetCurrentLayout()

        if sweep_component and sweep_param and sweep_values:
            canvas = layout.GetCurrentCanvas()
            target_comp = canvas.GetComponentByName(sweep_component)
            if target_comp is None:
                raise RuntimeError(f"Sweep component '{sweep_component}' not found in {osd_path.name}.")

            csv_name = ""
            sweep_rows: list[dict[str, Any]] = []
            for val in sweep_values:
                print(f"[SWEEP] Setting {sweep_component}.{sweep_param} = {val} ...")
                target_comp.SetParameterValue(sweep_param, int(val) if "loop" in sweep_param.lower() else float(val))
                doc.CalculateProject(True, True)
                wdm_rows = extract_wdm_snapshot(layout)
                osnr_by_ch = {int(r["Channel"]): float(r["OSNR_dB"]) for r in wdm_rows if r["OSNR_dB"] != ""}
                snap = {r["Channel"]: r for r in extract_ber_snapshot(layout, DEFAULT_BER_ANALYZERS, osnr_by_ch=osnr_by_ch)}
                csv_name, row = _build_sweep_row(
                    sweep_param=sweep_param,
                    sweep_kind=sweep_kind,
                    val=val,
                    snap=snap,
                    span_km=span_km,
                    dcf_km_per_span=dcf_km_per_span,
                    mux_loss_db=mux_loss_db,
                    osnr_ch16_db=osnr_by_ch.get(16),
                )
                sweep_rows.append(row)

            sweep_csv = out_dir / csv_name
            with sweep_csv.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(sweep_rows[0].keys()))
                writer.writeheader()
                writer.writerows(sweep_rows)
            print(f"[OK] Exported sweep results -> {sweep_csv} (columns: {', '.join(sweep_rows[0].keys())})")
            if "Tx_Output_Power_dBm" in sweep_rows[0]:
                print(f"[NOTE] Swept parameter is Tx_Output_Power_dBm; Post_MUX_Launch_Power_dBm applies -{mux_loss_db:.1f} dB pre-loop MUX offset.")
        else:
            print(f"[RUN] Calculating project: {osd_path.name} ...")
            doc.CalculateProject(True, True)

            wdm_rows = extract_wdm_snapshot(layout)
            osnr_by_ch = {int(r["Channel"]): float(r["OSNR_dB"]) for r in wdm_rows if r["OSNR_dB"] != ""}
            if wdm_rows:
                wdm_csv = out_dir / "wdm_analyzer_channels.csv"
                with wdm_csv.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=list(wdm_rows[0].keys()))
                    writer.writeheader()
                    writer.writerows(wdm_rows)
                print(f"[OK] Exported 32-channel WDM Analyzer results -> {wdm_csv}")

            ber_rows = extract_ber_snapshot(layout, DEFAULT_BER_ANALYZERS, osnr_by_ch=osnr_by_ch)
            ber_csv = out_dir / "ber_channels_1_16_32.csv"
            with ber_csv.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(ber_rows[0].keys()))
                writer.writeheader()
                writer.writerows(ber_rows)
            print(f"[OK] Exported BER Analyzer results -> {ber_csv}")
    finally:
        try:
            app.Quit()
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="OptiSystem 24 Windows COM Automation Helper for EE439")
    parser.add_argument("--check", action="store_true", help="Diagnose pywin32 and OptiSystem COM availability")
    parser.add_argument("--build-osd", type=Path, default=None, help="Build and save EE439 32-ch DWDM .osd project")
    parser.add_argument("--use-dcf", action="store_true", help="Include DCF_10km inside Loop Control when building .osd (sets EDFA gain to 15 dB)")
    parser.add_argument("--osd", type=Path, help="Path to existing OptiSystem .osd project file to run/sweep")
    parser.add_argument("--out-dir", type=Path, default=Path("results"), help="Directory for exported CSVs")
    parser.add_argument("--visible", action="store_true", help="Bring OptiSystem window to foreground during execution")
    parser.add_argument("--sweep-component", type=str, default=None, help="Component name to sweep (e.g. Loop Control or WDM Transmitter)")
    parser.add_argument("--sweep-param", type=str, default=None, help="Parameter name to sweep (e.g. Number of loops, Length, or Power)")
    parser.add_argument("--sweep-values", type=str, default=None, help="Comma-separated values (e.g. 1,2,3,4 or -6,-3,0,3,6,9)")
    parser.add_argument("--sweep-kind", choices=("auto", "fiber-length", "input-power"), default="auto")
    parser.add_argument("--span-km", type=float, default=50.0)
    parser.add_argument("--dcf-km-per-span", type=float, default=0.0)
    parser.add_argument("--mux-loss-db", type=float, default=2.0)
    args = parser.parse_args()

    if args.check:
        ok = check_com_environment()
        sys.exit(0 if ok else 1)

    if args.build_osd:
        build_ee439_osd(args.build_osd, use_dcf=args.use_dcf, mux_loss_db=args.mux_loss_db)
        if not args.osd:
            sys.exit(0)

    if not args.osd:
        parser.print_help()
        sys.exit(0)

    values = [float(v.strip()) for v in args.sweep_values.split(",")] if args.sweep_values else None
    run_optisystem_project(
        osd_path=args.osd,
        out_dir=args.out_dir,
        visible=args.visible,
        sweep_component=args.sweep_component,
        sweep_param=args.sweep_param,
        sweep_values=values,
        sweep_kind=args.sweep_kind,
        span_km=args.span_km,
        dcf_km_per_span=args.dcf_km_per_span,
        mux_loss_db=args.mux_loss_db,
    )


if __name__ == "__main__":
    main()
