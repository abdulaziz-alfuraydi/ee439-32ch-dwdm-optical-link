#!/usr/bin/env python3
"""
EE439 Optical Communications — Publication-Grade Vector SVG Generator
=====================================================================
Generates two clean, high-resolution vector SVG figures using Python's
standard library only (zero external packages required):
  1. results/figures/dwdm_32ch_architecture.svg  — Complete 32-Ch DWDM System Block Diagram
  2. results/figures/itut_32ch_grid.svg          — ITU-T G.694.1 32-Channel Extended C-band Spectral Map
"""

from __future__ import annotations

from pathlib import Path

C_LIGHT = 299_792_458.0


def build_architecture_svg() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 560" width="1280" height="560" font-family="Segoe UI, Arial, sans-serif">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e293b"/>
    </marker>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0369a1"/>
    </marker>
    <marker id="arrowDash" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#7c3aed"/>
    </marker>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f8fafc"/>
      <stop offset="100%" stop-color="#f1f5f9"/>
    </linearGradient>
    <filter id="shadow" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.10"/>
    </filter>
  </defs>

  <rect width="1280" height="560" fill="url(#bgGrad)" rx="12"/>

  <!-- Header -->
  <text x="640" y="38" text-anchor="middle" font-size="21" font-weight="700" fill="#0f172a">
    EE439: 32-Channel DWDM Optical Fiber Communication System (OptiSystem Reference Architecture)
  </text>
  <text x="640" y="60" text-anchor="middle" font-size="13" fill="#475569">
    ITU-T G.694.1 Extended C-band Grid: 193.1 – 196.2 THz (~1528–1552.5 nm, 100 GHz) | 10 Gbps NRZ/ch (320 Gbps) | 50 km SMF + In-Loop EDFA
  </text>

  <!-- Stage Banners -->
  <rect x="28" y="82" width="286" height="330" rx="10" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.5"/>
  <text x="171" y="104" text-anchor="middle" font-size="13" font-weight="700" fill="#1d4ed8">1. TRANSMITTER SECTION</text>

  <rect x="332" y="82" width="440" height="330" rx="10" fill="#ecfdf5" stroke="#6ee7b7" stroke-width="1.5"/>
  <text x="552" y="104" text-anchor="middle" font-size="13" font-weight="700" fill="#047857">2. OPTICAL FIBER LINK &amp; AMPLIFICATION</text>

  <rect x="790" y="82" width="462" height="330" rx="10" fill="#fff7ed" stroke="#fdba74" stroke-width="1.5"/>
  <text x="1021" y="104" text-anchor="middle" font-size="13" font-weight="700" fill="#c2410c">3. RECEIVER &amp; BER ANALYSIS (Ch 1, 16, 32)</text>

  <!-- Transmitter Block -->
  <g filter="url(#shadow)">
    <rect x="46" y="165" width="142" height="120" rx="8" fill="#ffffff" stroke="#2563eb" stroke-width="2"/>
    <text x="117" y="192" text-anchor="middle" font-size="13" font-weight="700" fill="#1e3a8a">WDM Transmitter</text>
    <text x="117" y="212" text-anchor="middle" font-size="11" fill="#334155">32 Channels</text>
    <text x="117" y="229" text-anchor="middle" font-size="11" fill="#334155">193.1 THz + 100 GHz</text>
    <text x="117" y="246" text-anchor="middle" font-size="11" fill="#334155">NRZ | 10 Gbps/ch</text>
    <text x="117" y="263" text-anchor="middle" font-size="11" fill="#0369a1" font-weight="600">Power: 0 dBm/ch</text>
  </g>

  <!-- MUX Block -->
  <g filter="url(#shadow)">
    <polygon points="224,155 298,185 298,265 224,295" fill="#ffffff" stroke="#2563eb" stroke-width="2"/>
    <text x="260" y="218" text-anchor="middle" font-size="12" font-weight="700" fill="#1e3a8a">WDM</text>
    <text x="260" y="235" text-anchor="middle" font-size="12" font-weight="700" fill="#1e3a8a">MUX</text>
    <text x="260" y="252" text-anchor="middle" font-size="10.5" fill="#475569">32 x 1</text>
  </g>

  <!-- 32 lines Tx -> MUX -->
  <line x1="188" y1="190" x2="222" y2="190" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arrow)"/>
  <line x1="188" y1="225" x2="222" y2="225" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arrow)"/>
  <line x1="188" y1="260" x2="222" y2="260" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arrow)"/>
  <text x="205" y="213" text-anchor="middle" font-size="10" fill="#475569">32 ch</text>

  <!-- Loop Control dashed container -->
  <rect x="348" y="132" width="408" height="190" rx="10" fill="#ffffff" fill-opacity="0.65" stroke="#059669" stroke-width="1.8" stroke-dasharray="7 5"/>
  <text x="552" y="152" text-anchor="middle" font-size="11.5" font-weight="700" fill="#047857">
    Loop Control (N = 1 for 50 km baseline; N = 2..4 for distance sweep)
  </text>

  <!-- SMF Fiber -->
  <g filter="url(#shadow)">
    <rect x="366" y="180" width="128" height="90" rx="8" fill="#ffffff" stroke="#059669" stroke-width="2"/>
    <text x="430" y="204" text-anchor="middle" font-size="12.5" font-weight="700" fill="#065f46">Optical Fiber (SMF)</text>
    <text x="430" y="223" text-anchor="middle" font-size="11" fill="#334155">L = 50 km</text>
    <text x="430" y="240" text-anchor="middle" font-size="11" fill="#334155">&#945; = 0.2 dB/km</text>
    <text x="430" y="257" text-anchor="middle" font-size="11" fill="#334155">D = 16.75 ps/nm&#183;km</text>
  </g>

  <!-- Optional DCF -->
  <g filter="url(#shadow)">
    <rect x="518" y="180" width="106" height="90" rx="8" fill="#f0fdf4" stroke="#10b981" stroke-width="1.8" stroke-dasharray="4 3"/>
    <text x="571" y="203" text-anchor="middle" font-size="11.5" font-weight="700" fill="#065f46">DCF (Optional)</text>
    <text x="571" y="220" text-anchor="middle" font-size="10.5" fill="#334155">For &gt;50 km / 40G</text>
    <text x="571" y="237" text-anchor="middle" font-size="10.5" fill="#334155">L = 10 km</text>
    <text x="571" y="254" text-anchor="middle" font-size="10.5" fill="#334155">D = -83.75</text>
  </g>

  <!-- EDFA -->
  <g filter="url(#shadow)">
    <polygon points="650,182 736,225 650,268" fill="#ffffff" stroke="#059669" stroke-width="2"/>
    <text x="680" y="222" text-anchor="middle" font-size="12.5" font-weight="700" fill="#065f46">EDFA</text>
    <text x="680" y="239" text-anchor="middle" font-size="10" fill="#334155">G=10/15 dB</text>
    <text x="692" y="286" text-anchor="middle" font-size="10.5" fill="#065f46" font-weight="600">NF = 4.5 dB</text>
  </g>

  <!-- Link arrows -->
  <line x1="298" y1="225" x2="364" y2="225" stroke="#0369a1" stroke-width="2.4" marker-end="url(#arrowBlue)"/>
  <line x1="494" y1="225" x2="516" y2="225" stroke="#0369a1" stroke-width="2.4" marker-end="url(#arrowBlue)"/>
  <line x1="624" y1="225" x2="648" y2="225" stroke="#0369a1" stroke-width="2.4" marker-end="url(#arrowBlue)"/>

  <!-- Loopback arrow -->
  <path d="M 738 225 L 748 225 L 748 302 L 356 302 L 356 225" fill="none" stroke="#059669" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrow)"/>

  <!-- DEMUX -->
  <g filter="url(#shadow)">
    <polygon points="808,185 882,155 882,295 808,265" fill="#ffffff" stroke="#ea580c" stroke-width="2"/>
    <text x="846" y="218" text-anchor="middle" font-size="12" font-weight="700" fill="#9a3412">WDM</text>
    <text x="846" y="235" text-anchor="middle" font-size="12" font-weight="700" fill="#9a3412">DEMUX</text>
    <text x="846" y="252" text-anchor="middle" font-size="10.5" fill="#475569">1 x 32</text>
  </g>

  <line x1="736" y1="225" x2="806" y2="225" stroke="#0369a1" stroke-width="2.4" marker-end="url(#arrowBlue)"/>

  <!-- 3 Receiver Chains (Ch 1, Ch 16, Ch 32) -->
  <!-- Ch 1 -->
  <g filter="url(#shadow)">
    <rect x="920" y="132" width="150" height="62" rx="7" fill="#ffffff" stroke="#ea580c" stroke-width="1.8"/>
    <text x="995" y="153" text-anchor="middle" font-size="11.5" font-weight="700" fill="#9a3412">Ch 1 Receiver (193.1 THz)</text>
    <text x="995" y="170" text-anchor="middle" font-size="10" fill="#475569">PIN + LPF Bessel + 3R</text>
    <text x="995" y="185" text-anchor="middle" font-size="9.5" fill="#64748b">(or Optical Receiver + 3R)</text>
  </g>
  <g filter="url(#shadow)">
    <rect x="1102" y="136" width="132" height="54" rx="7" fill="#fef3c7" stroke="#d97706" stroke-width="1.8"/>
    <text x="1168" y="159" text-anchor="middle" font-size="11.5" font-weight="700" fill="#92400e">BER Analyzer 1</text>
    <text x="1168" y="177" text-anchor="middle" font-size="10" fill="#78350f">Q, Min BER, Eye</text>
  </g>

  <!-- Ch 16 -->
  <g filter="url(#shadow)">
    <rect x="920" y="212" width="150" height="62" rx="7" fill="#ffffff" stroke="#ea580c" stroke-width="1.8"/>
    <text x="995" y="233" text-anchor="middle" font-size="11.5" font-weight="700" fill="#9a3412">Ch 16 Receiver (194.6 THz)</text>
    <text x="995" y="250" text-anchor="middle" font-size="10" fill="#475569">PIN + LPF Bessel + 3R</text>
    <text x="995" y="265" text-anchor="middle" font-size="9.5" fill="#64748b">Center Pair (Ch 16–17)</text>
  </g>
  <g filter="url(#shadow)">
    <rect x="1102" y="216" width="132" height="54" rx="7" fill="#fef3c7" stroke="#d97706" stroke-width="1.8"/>
    <text x="1168" y="239" text-anchor="middle" font-size="11.5" font-weight="700" fill="#92400e">BER Analyzer 16</text>
    <text x="1168" y="257" text-anchor="middle" font-size="10" fill="#78350f">Q, Min BER, Eye</text>
  </g>

  <!-- Ch 32 -->
  <g filter="url(#shadow)">
    <rect x="920" y="292" width="150" height="62" rx="7" fill="#ffffff" stroke="#ea580c" stroke-width="1.8"/>
    <text x="995" y="313" text-anchor="middle" font-size="11.5" font-weight="700" fill="#9a3412">Ch 32 Receiver (196.2 THz)</text>
    <text x="995" y="330" text-anchor="middle" font-size="10" fill="#475569">PIN + LPF Bessel + 3R</text>
    <text x="995" y="345" text-anchor="middle" font-size="9.5" fill="#64748b">Edge Band (1527.99 nm)</text>
  </g>
  <g filter="url(#shadow)">
    <rect x="1102" y="296" width="132" height="54" rx="7" fill="#fef3c7" stroke="#d97706" stroke-width="1.8"/>
    <text x="1168" y="319" text-anchor="middle" font-size="11.5" font-weight="700" fill="#92400e">BER Analyzer 32</text>
    <text x="1168" y="337" text-anchor="middle" font-size="10" fill="#78350f">Q, Min BER, Eye</text>
  </g>

  <!-- DEMUX -> Rx -> BER arrows -->
  <path d="M 882 175 L 902 175 L 902 163 L 918 163" fill="none" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="882" y1="243" x2="918" y2="243" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>
  <path d="M 882 280 L 902 280 L 902 323 L 918 323" fill="none" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>

  <line x1="1070" y1="163" x2="1100" y2="163" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="1070" y1="243" x2="1100" y2="243" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>
  <line x1="1070" y1="323" x2="1100" y2="323" stroke="#1e293b" stroke-width="1.6" marker-end="url(#arrow)"/>

  <text x="1085" y="154" text-anchor="middle" font-size="9" fill="#64748b">3 ports</text>
  <text x="1085" y="234" text-anchor="middle" font-size="9" fill="#64748b">3 ports</text>
  <text x="1085" y="314" text-anchor="middle" font-size="9" fill="#64748b">3 ports</text>

  <!-- Optical Monitors Row (OSA & WDM Analyzer) -->
  <rect x="28" y="432" width="1224" height="106" rx="10" fill="#f5f3ff" stroke="#c4b5fd" stroke-width="1.5"/>
  <text x="640" y="454" text-anchor="middle" font-size="13" font-weight="700" fill="#6d28d9">
    4. OPTICAL MONITORING &amp; SPECTRUM / OSNR DIAGNOSTIC TAPS
  </text>

  <g filter="url(#shadow)">
    <rect x="210" y="468" width="215" height="54" rx="7" fill="#ffffff" stroke="#7c3aed" stroke-width="1.8"/>
    <text x="317" y="490" text-anchor="middle" font-size="12" font-weight="700" fill="#5b21b6">OSA 1 (Tx Output)</text>
    <text x="317" y="508" text-anchor="middle" font-size="10.5" fill="#475569">Verify 32-ch 100 GHz Comb</text>
  </g>

  <g filter="url(#shadow)">
    <rect x="530" y="468" width="235" height="54" rx="7" fill="#ffffff" stroke="#7c3aed" stroke-width="1.8"/>
    <text x="647" y="490" text-anchor="middle" font-size="12" font-weight="700" fill="#5b21b6">WDM Analyzer (Post-EDFA)</text>
    <text x="647" y="508" text-anchor="middle" font-size="10.5" fill="#475569">Signal Power, Noise Power, OSNR</text>
  </g>

  <g filter="url(#shadow)">
    <rect x="860" y="468" width="215" height="54" rx="7" fill="#ffffff" stroke="#7c3aed" stroke-width="1.8"/>
    <text x="967" y="490" text-anchor="middle" font-size="12" font-weight="700" fill="#5b21b6">OSA 2 (Post-EDFA)</text>
    <text x="967" y="508" text-anchor="middle" font-size="10.5" fill="#475569">ASE Noise Floor &amp; Tilt Check</text>
  </g>

  <!-- Tap lines from optical bus to monitors -->
  <circle cx="317" cy="225" r="4" fill="#7c3aed"/>
  <path d="M 317 229 L 317 466" fill="none" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrowDash)"/>

  <circle cx="775" cy="225" r="4" fill="#7c3aed"/>
  <path d="M 775 229 L 775 400 L 647 400 L 647 466" fill="none" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrowDash)"/>
  <path d="M 775 400 L 967 400 L 967 466" fill="none" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#arrowDash)"/>
</svg>
"""


def build_itut_grid_svg() -> str:
    channels = []
    for ch in range(1, 33):
        f_thz = 193.1 + 0.1 * (ch - 1)
        lam_nm = (C_LIGHT / (f_thz * 1e12)) * 1e9
        channels.append((ch, f_thz, lam_nm))

    x_left, x_right = 80, 1180
    y_base, y_top = 310, 120
    lines = []
    labels = []

    for i, (ch, f_thz, lam_nm) in enumerate(channels):
        x = x_left + i * ((x_right - x_left) / 31.0)
        is_target = ch in (1, 16, 32)
        color = "#dc2626" if is_target else "#2563eb"
        width = 3.2 if is_target else 1.8
        peak_y = y_top if is_target else y_top + 16
        lines.append(
            f'  <line x1="{x:.1f}" y1="{y_base}" x2="{x:.1f}" y2="{peak_y}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
        )
        lines.append(f'  <circle cx="{x:.1f}" cy="{peak_y}" r="{4.2 if is_target else 2.5}" fill="{color}"/>')

        if is_target:
            tag = f"Ch {ch}"
            labels.append(
                f'  <rect x="{x - 42:.1f}" y="{peak_y - 44}" width="84" height="34" rx="5" '
                f'fill="#fef2f2" stroke="#dc2626" stroke-width="1.2"/>'
            )
            labels.append(
                f'  <text x="{x:.1f}" y="{peak_y - 29}" text-anchor="middle" font-size="11" '
                f'font-weight="700" fill="#991b1b">{tag}: {f_thz:.1f} THz</text>'
            )
            labels.append(
                f'  <text x="{x:.1f}" y="{peak_y - 16}" text-anchor="middle" font-size="9.5" '
                f'fill="#7f1d1d">{lam_nm:.2f} nm</text>'
            )
        if ch in (1, 4, 8, 12, 16, 20, 24, 28, 32):
            labels.append(
                f'  <text x="{x:.1f}" y="{y_base + 20}" text-anchor="middle" font-size="10.5" '
                f'font-weight="{"700" if is_target else "400"}" fill="{"#991b1b" if is_target else "#334155"}">'
                f'{f_thz:.1f}</text>'
            )
            labels.append(
                f'  <text x="{x:.1f}" y="{y_base + 36}" text-anchor="middle" font-size="9.5" fill="#64748b">'
                f'{lam_nm:.1f} nm</text>'
            )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1260 400" width="1260" height="400" font-family="Segoe UI, Arial, sans-serif">
  <rect width="1260" height="400" fill="#f8fafc" rx="12"/>
  <text x="630" y="34" text-anchor="middle" font-size="19" font-weight="700" fill="#0f172a">
    ITU-T G.694.1 Extended C-band 32-Channel DWDM Grid (100 GHz Spacing | Analytical Reference)
  </text>
  <text x="630" y="55" text-anchor="middle" font-size="12.5" fill="#475569">
    Total Bandwidth = 3.1 THz (193.1 THz / 1552.52 nm to 196.2 THz / 1527.99 nm) — Highlighted: Ch 1, Ch 16 (Center Pair Ch 16–17), and Ch 32
  </text>

  <!-- Plot Area -->
  <rect x="65" y="72" width="1135" height="240" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2" rx="6"/>
  <line x1="65" y1="{y_base}" x2="1200" y2="{y_base}" stroke="#1e293b" stroke-width="1.8"/>

  <!-- Horizontal reference grid lines -->
  <line x1="65" y1="120" x2="1200" y2="120" stroke="#e2e8f0" stroke-dasharray="4 4"/>
  <line x1="65" y1="185" x2="1200" y2="185" stroke="#e2e8f0" stroke-dasharray="4 4"/>
  <line x1="65" y1="250" x2="1200" y2="250" stroke="#e2e8f0" stroke-dasharray="4 4"/>

  <text x="56" y="124" text-anchor="end" font-size="10.5" fill="#475569">0 dBm</text>
  <text x="56" y="189" text-anchor="end" font-size="10.5" fill="#475569">-20 dBm</text>
  <text x="56" y="254" text-anchor="end" font-size="10.5" fill="#475569">-40 dBm</text>
  <text x="56" y="313" text-anchor="end" font-size="10.5" fill="#475569">Floor</text>

  <!-- 32 Channels -->
{chr(10).join(lines)}
{chr(10).join(labels)}

  <text x="630" y="372" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b">
    Optical Carrier Frequency [THz]  (top row)  /  Corresponding Vacuum Wavelength [nm]  (bottom row)
  </text>
</svg>
"""


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results" / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    arch_path = out_dir / "dwdm_32ch_architecture.svg"
    grid_path = out_dir / "itut_32ch_grid.svg"

    arch_path.write_text(build_architecture_svg(), encoding="utf-8")
    grid_path.write_text(build_itut_grid_svg(), encoding="utf-8")

    print(f"Generated Architecture SVG : {arch_path}")
    print(f"Generated ITU-T Grid SVG   : {grid_path}")


if __name__ == "__main__":
    main()
