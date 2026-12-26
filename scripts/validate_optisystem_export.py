#!/usr/bin/env python3
"""
EE439 Optical Communications — OptiSystem Export Validator & Report Table Builder
=================================================================================
Zero-dependency Python 3 standard-library utility.

What it enforces:
  1. Reads exported OptiSystem CSV/TXT files (comma, tab, or semicolon delimited).
  2. Rejects empty/placeholder cells, non-numeric text, NaN, and Inf values.
  3. For `wdm_analyzer_channels.csv`:
       - Exact 32 unique integer channels `1..32` (no duplicates, no missing/extra rows)
       - Strict ITU-T G.694.1 grid check (`193.1–196.2 THz`, `100 GHz` / `0.1 THz` spacing)
       - Energy consistency: `|Signal_Power_dBm - Noise_Power_dBm - OSNR_dB| <= 1.5 dB`
       - Reports cross-channel power & OSNR flatness
  4. For `ber_channels_1_16_32.csv`:
       - Expects exact 3 unique rows (`Ch 1, 16, 32`) on the ITU-T G.694.1 grid
       - Q-Factor vs. Gaussian BER consistency (`BER_theory = 0.5 * erfc(Q / sqrt(2))`)
       - Notes that `Min_BER == 0.0` at high Q reflects numerical/sequence estimation limits
       - Prints clean, copy-paste Markdown tables for the EE439 lab report
  5. Exits with code `1` on ANY validation failure (`0` only when all checks pass).

Usage:
  py scripts/validate_optisystem_export.py --ber results/ber_channels_1_16_32.csv --wdm results/wdm_analyzer_channels.csv
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

ITU_START_THZ = 193.1
ITU_STEP_THZ = 0.1  # 100 GHz spacing
FREQ_TOL_THZ = 1e-3  # 1 GHz tolerance
EXPECTED_BER_CHANNELS = (1, 16, 32)
EXPECTED_WDM_CHANNELS = set(range(1, 33))


def _read_delimited(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    cleaned: list[dict[str, str]] = []
    for row in rows:
        cleaned.append({(k or "").strip(): (v or "").strip() for k, v in row.items()})
    return cleaned


def _parse_finite_float(val: str) -> tuple[float | None, str | None]:
    """Parse a finite float; reject blanks, placeholders, NaN, and Inf."""
    if not val or "INSERT" in val.upper():
        return None, "missing/placeholder"
    try:
        num = float(val)
    except ValueError:
        return None, f"non-numeric '{val}'"
    if not math.isfinite(num):
        return None, f"non-finite '{val}'"
    return num, None


def _parse_channel_int(val: str) -> int | None:
    if not val:
        return None
    try:
        num = float(val)
    except ValueError:
        return None
    if not math.isfinite(num) or not num.is_integer():
        return None
    return int(num)


def _expected_itu_freq(ch: int) -> float:
    return round(ITU_START_THZ + (ch - 1) * ITU_STEP_THZ, 6)


def gaussian_ber_from_q(q: float) -> float:
    """Analytical Gaussian approximation: BER = 0.5 * erfc(Q / sqrt(2))."""
    if q <= 0:
        return 0.5
    return 0.5 * math.erfc(q / math.sqrt(2.0))


def validate_ber_file(path: Path) -> bool:
    print(f"\n=== Validating BER Analyzer Export: {path} ===")
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return False

    rows = _read_delimited(path)
    if not rows:
        print("[ERROR] File has no data rows.")
        return False

    errors: list[str] = []
    seen_channels: list[int] = []
    md_lines = [
        "| Channel | Frequency (THz) | Wavelength (nm) | Max Q-Factor | Min BER | Gaussian BER(Q) | Eye Height | OSNR (dB) | Status |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    if len(rows) != len(EXPECTED_BER_CHANNELS):
        errors.append(
            f"Expected exact {len(EXPECTED_BER_CHANNELS)} rows (Ch 1, 16, 32), found {len(rows)} row(s)."
        )

    for idx, r in enumerate(rows, start=1):
        ch_raw = r.get("Channel", "")
        ch = _parse_channel_int(ch_raw)
        row_notes: list[str] = []

        if ch is None:
            errors.append(f"Row {idx}: invalid Channel value '{ch_raw}'.")
            row_notes.append("INVALID CHANNEL")
        else:
            if ch in seen_channels:
                errors.append(f"Row {idx}: duplicate Channel {ch}.")
                row_notes.append("DUPLICATE CHANNEL")
            seen_channels.append(ch)
            if ch not in EXPECTED_BER_CHANNELS:
                errors.append(f"Row {idx}: unexpected Channel {ch} (expected one of {EXPECTED_BER_CHANNELS}).")
                row_notes.append("UNEXPECTED CHANNEL")

        freq, freq_err = _parse_finite_float(r.get("Frequency_THz", ""))
        lam, lam_err = _parse_finite_float(r.get("Wavelength_nm", ""))
        q, q_err = _parse_finite_float(r.get("Max_Q_Factor", ""))
        ber, ber_err = _parse_finite_float(r.get("Min_BER", ""))

        # Optional columns: blank allowed, but NaN/Inf/garbage rejected
        eye_raw = r.get("Eye_Height", "")
        eye, eye_err = _parse_finite_float(eye_raw) if eye_raw else (None, None)
        osnr_raw = r.get("OSNR_dB", "")
        osnr, osnr_err = _parse_finite_float(osnr_raw) if osnr_raw else (None, None)
        thr_raw = r.get("Threshold", "")
        _, thr_err = _parse_finite_float(thr_raw) if thr_raw else (None, None)

        for col_name, err in (("Eye_Height", eye_err), ("OSNR_dB", osnr_err), ("Threshold", thr_err)):
            if err is not None:
                errors.append(f"Row {idx} (Ch {ch_raw}): invalid {col_name} ({err}).")
                row_notes.append(f"BAD {col_name}")

        if freq_err is not None:
            errors.append(f"Row {idx} (Ch {ch_raw}): invalid Frequency_THz ({freq_err}).")
            row_notes.append("BAD FREQ")
        elif ch is not None and ch in EXPECTED_WDM_CHANNELS:
            exp_f = _expected_itu_freq(ch)
            if abs(freq - exp_f) > FREQ_TOL_THZ:
                errors.append(
                    f"Row {idx} (Ch {ch}): Frequency_THz={freq:.4f} deviates from ITU-T G.694.1 {exp_f:.4f} THz."
                )
                row_notes.append("ITU FREQ MISMATCH")

        if lam_err is not None:
            errors.append(f"Row {idx} (Ch {ch_raw}): invalid Wavelength_nm ({lam_err}).")

        ber_th_str = "—"
        if q_err is not None or ber_err is not None:
            errors.append(
                f"Row {idx} (Ch {ch_raw}): missing/invalid BER metrics (Max_Q_Factor: {q_err or 'ok'}, Min_BER: {ber_err or 'ok'})."
            )
            row_notes.append("MISSING/INVALID DATA")
        else:
            assert q is not None and ber is not None
            if q < 0 or not (0.0 <= ber <= 1.0):
                errors.append(f"Row {idx} (Ch {ch_raw}): out-of-range Q={q} or BER={ber}.")
                row_notes.append("OUT OF RANGE")
            else:
                ber_th = gaussian_ber_from_q(q)
                ber_th_str = f"{ber_th:.2e}"
                if ber == 0.0:
                    if q < 6.0:
                        errors.append(f"Row {idx} (Ch {ch_raw}): Min_BER=0.0 is inconsistent with low Q={q:.3f}.")
                        row_notes.append("Q/BER MISMATCH")
                    else:
                        row_notes.append("OK (Numerical/Sequence Floor)")
                elif ber > 0 and ber_th > 0:
                    log_diff = abs(math.log10(ber) - math.log10(ber_th))
                    if log_diff > 2.5:
                        errors.append(
                            f"Row {idx} (Ch {ch_raw}): Q/BER mismatch ({log_diff:.1f} decades between {ber:.2e} and {ber_th:.2e})."
                        )
                        row_notes.append(f"Q/BER MISMATCH ({log_diff:.1f} dec)")
                    elif q < 6.0:
                        row_notes.append("VALID (Below Q=6 / BER>1e-9)")
                    else:
                        row_notes.append("OK (Error-Free)")
                elif q < 6.0:
                    row_notes.append("VALID (Below Q=6)")
                else:
                    row_notes.append("OK (Error-Free)")

        md_lines.append(
            f"| Ch {ch_raw or '?'} | {f'{freq:.4f}' if freq is not None else '[BAD]'} | "
            f"{f'{lam:.4f}' if lam is not None else '[BAD]'} | "
            f"{f'{q:.3f}' if q is not None else '[BAD]'} | "
            f"{f'{ber:.3e}' if ber is not None else '[BAD]'} | "
            f"{ber_th_str} | "
            f"{f'{eye:.4e}' if eye is not None else '—'} | "
            f"{f'{osnr:.2f}' if osnr is not None else '—'} | "
            f"{'; '.join(row_notes)} |"
        )

    missing_target = sorted(set(EXPECTED_BER_CHANNELS) - set(seen_channels))
    if missing_target:
        errors.append(f"Missing required BER channel(s): {missing_target}.")

    print("\n".join(md_lines))
    if errors:
        print(f"\n[FAIL] BER validation failed with {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return False

    print(f"[PASS] BER validation passed ({len(rows)} target channels verified).")
    return True


def validate_wdm_file(path: Path) -> bool:
    print(f"\n=== Validating WDM Analyzer Export: {path} ===")
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return False

    rows = _read_delimited(path)
    if not rows:
        print("[ERROR] File has no data rows.")
        return False

    errors: list[str] = []
    seen_channels: set[int] = set()
    duplicates: set[int] = set()
    freqs_by_ch: dict[int, float] = {}
    sigs: list[float] = []
    osnrs: list[float] = []
    missing_numeric = 0
    inconsistent_osnr = 0

    if len(rows) != 32:
        errors.append(f"Expected exact 32 rows (Ch 1..32), found {len(rows)} row(s).")

    for idx, r in enumerate(rows, start=1):
        ch_raw = r.get("Channel", "")
        ch = _parse_channel_int(ch_raw)
        if ch is None or ch not in EXPECTED_WDM_CHANNELS:
            errors.append(f"Row {idx}: invalid Channel '{ch_raw}' (must be integer 1..32).")
        else:
            if ch in seen_channels:
                duplicates.add(ch)
                errors.append(f"Row {idx}: duplicate Channel {ch}.")
            seen_channels.add(ch)

        freq, freq_err = _parse_finite_float(r.get("Frequency_THz", ""))
        if freq_err is not None:
            errors.append(f"Row {idx} (Ch {ch_raw}): invalid Frequency_THz ({freq_err}).")
        elif ch is not None and ch in EXPECTED_WDM_CHANNELS:
            exp_f = _expected_itu_freq(ch)
            if abs(freq - exp_f) > FREQ_TOL_THZ:
                errors.append(
                    f"Row {idx} (Ch {ch}): Frequency_THz={freq:.4f} does not match ITU-T G.694.1 {exp_f:.4f} THz (193.1–196.2 THz, 100 GHz)."
                )
            freqs_by_ch[ch] = freq

        sig, sig_err = _parse_finite_float(r.get("Signal_Power_dBm", ""))
        noise, noise_err = _parse_finite_float(r.get("Noise_Power_dBm", ""))
        osnr, osnr_err = _parse_finite_float(r.get("OSNR_dB", ""))
        if sig_err is not None or noise_err is not None or osnr_err is not None:
            missing_numeric += 1
            errors.append(
                f"Row {idx} (Ch {ch_raw}): invalid/missing power or OSNR "
                f"(Signal: {sig_err or 'ok'}, Noise: {noise_err or 'ok'}, OSNR: {osnr_err or 'ok'})."
            )
            continue

        assert sig is not None and noise is not None and osnr is not None
        sigs.append(sig)
        osnrs.append(osnr)
        if abs((sig - noise) - osnr) > 1.5:
            inconsistent_osnr += 1
            errors.append(
                f"Row {idx} (Ch {ch_raw}): |Signal({sig:.2f}) - Noise({noise:.2f}) - OSNR({osnr:.2f})| > 1.5 dB."
            )

    missing_channels = sorted(EXPECTED_WDM_CHANNELS - seen_channels)
    if missing_channels:
        errors.append(f"Missing WDM channel(s) from 1..32: {missing_channels[:10]}{' ...' if len(missing_channels) > 10 else ''} ({len(missing_channels)} missing).")

    # Verify consecutive 100 GHz spacing across sorted present channels
    if len(freqs_by_ch) == 32:
        for ch in range(1, 32):
            spacing = freqs_by_ch[ch + 1] - freqs_by_ch[ch]
            if abs(spacing - ITU_STEP_THZ) > FREQ_TOL_THZ:
                errors.append(f"Channel spacing between Ch {ch} and Ch {ch+1} is {spacing*1000:.2f} GHz (expected 100.00 GHz).")

    print(f"Rows Found         : {len(rows)} (Expected: 32)")
    print(f"Unique Valid Ch    : {len(seen_channels)} / 32 (Duplicates: {len(duplicates)})")
    print(f"Bad/Missing Rows   : {missing_numeric}")
    if sigs and osnrs:
        print(f"Signal Power Range : {min(sigs):.2f} to {max(sigs):.2f} dBm (Flatness ΔP = {max(sigs)-min(sigs):.2f} dB)")
        print(f"OSNR Range         : {min(osnrs):.2f} to {max(osnrs):.2f} dB (Flatness ΔOSNR = {max(osnrs)-min(osnrs):.2f} dB)")
        print(f"Mean OSNR          : {sum(osnrs)/len(osnrs):.2f} dB")

    if errors:
        print(f"\n[FAIL] WDM validation failed with {len(errors)} error(s):")
        for e in errors[:20]:
            print(f"  - {e}")
        if len(errors) > 20:
            print(f"  ... and {len(errors) - 20} more error(s).")
        return False

    print("[PASS] WDM validation passed (exact 32 unique ITU-T G.694.1 channels, finite values, consistent OSNR).")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate OptiSystem CSV/TXT exports for EE439 DWDM project")
    parser.add_argument("--ber", type=Path, help="Path to BER Analyzer CSV (exact 3 rows: Ch 1, 16, 32)")
    parser.add_argument("--wdm", type=Path, help="Path to 32-channel WDM Analyzer CSV (exact 32 rows: Ch 1..32)")
    args = parser.parse_args()

    if not args.ber and not args.wdm:
        parser.print_help()
        sys.exit(1)

    all_ok = True
    if args.ber:
        all_ok = validate_ber_file(args.ber) and all_ok
    if args.wdm:
        all_ok = validate_wdm_file(args.wdm) and all_ok

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
