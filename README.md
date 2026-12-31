# 32-Channel Extended C-Band DWDM Optical Fiber Link (`EE 439`)

[![EE 439 DWDM CI](https://github.com/abdulaziz-alfuraydi/ee439-32ch-dwdm-optical-link/actions/workflows/ci.yml/badge.svg)](https://github.com/abdulaziz-alfuraydi/ee439-32ch-dwdm-optical-link/actions/workflows/ci.yml)

**Author:** Abdulaziz Mohammed Alfuraydi — B.Sc. Electrical Engineering (Communications & Electronics), Majmaah University (Expected Jan 2027)  
**Interactive Tool:** [Launch Live DWDM Link-Budget Calculator](https://abdulaziz-alfuraydi.github.io/ee439-32ch-dwdm-optical-link/)  
**Standards & Stack:** `ITU-T G.694.1` · `OptiSystem 24` · `Python (NumPy, SciPy, Matplotlib)` · `MATLAB`

![32-Channel Extended C-Band DWDM System Architecture](docs/dwdm_32ch_architecture.svg)

---

## 1. System Overview & ITU-T G.694.1 Grid

- **Optical Grid:** `32` channels across the Extended C-band (`193.1 THz` / `1552.52 nm` to `196.2 THz` / `1527.99 nm`) at `100 GHz` uniform spacing (`3.1 THz` total bandwidth).
- **Aggregate Capacity:** **`320 Gbps`** (`32 × 10 Gbps` NRZ baseline) and **`1.28 Tbps`** (`32 × 40 Gbps` NRZ scaling).
- **Dispersion-Managed Span:** `50 km` Standard Single-Mode Fiber (`D = 16.75 ps/(nm·km)`, `S = 0.075 ps/(nm²·km)`) paired with `10 km` slope-matched Dispersion Compensating Fiber (`D = -83.75 ps/(nm·km)`, `S = -0.375 ps/(nm²·km)`) and an in-loop gain-controlled EDFA (`NF = 4.5 dB`, `10 dB` SMF-only / `15 dB` with DCF) across `1–4` spans (`60–240 km` total fiber).

![ITU-T G.694.1 32-Channel Grid](docs/figures/itut_32ch_grid.svg)

---

## 2. Analytical Link Budget vs. OptiSystem 24 Simulation Results

| Evaluation Case | Configuration | Analytical / Simulated Key Metrics |
| :--- | :--- | :--- |
| **Analytical Link Budget (`Python`)** | `32` ch, `0 dBm/ch` TX (`-2.0 dBm/ch` post-MUX CW; `~ -5.29 dBm/ch` NRZ effective), `NF = 4.5 dB` | 1-span OSNR: **`41.43 dB` (CW)** / **`~38.14 dB` (NRZ effective estimate)**; 4-span OSNR: `~35.41 dB` (CW) |
| **50 km Baseline (`OptiSystem 24`)** | `10 Gbps` NRZ, uncompensated `50 km` SMF | `Q_Ch1 = 14.64`, **`Q_Ch16 = 14.75`**, `Q_Ch32 = 14.29`; avg **`OSNR = 38.25 dB`** (`ΔOSNR = 0.18 dB` flatness; cross-checked within `~0.11 dB` of NRZ analytical estimate) |
| **Dispersion Reach (`100–240 km`)** | Uncompensated `100 km` vs. `4 × (50 km SMF + 10 km slope-matched DCF + 15 dB EDFA)` | Uncompensated `100 km` fails (`Q_Ch16 = 3.25`, `BER = 5.11e-4`); 2 spans (`120 km` total) restore **`Q_Ch16 = 34.88`** and 4 spans (`200 km SMF + 40 km DCF = 240 km` total) sustain **`Q_Ch16 = 29.47`** |
| **ASE vs. Kerr Nonlinearity (`120 km`)** | Launch power sweep `-9` to `+6 dBm/ch` | `Q_Ch16` climbs `11.98` (`-9 dBm`) → `34.88` (`0 dBm`) → peaks **`44.56`** at **`+3 dBm/ch`**, then rolls back to `32.90` at `+6 dBm/ch` due to SPM/XPM/FWM |
| **`1.28 Tbps` (`40 Gbps` NRZ) Scaling** | `150 km SMF + 30 km DCF = 180 km` total fiber | Verified across edge and center channels: `Q = 15.09 / 11.53 / 17.08` (`OSNR = 27.01 dB`) |

---

## 3. Key Photonic Simulation Plots

### Dispersion Compensation Reach (`SMF Only` vs. `Slope-Matched DCF`)
![DCF vs Uncompensated Fiber Reach](docs/figures/fig03b_dcf_vs_uncomp_distance.png)

### ASE Noise vs. Kerr Nonlinearity Launch-Power Trade-Off
![Launch Power Sweep ASE vs Kerr](docs/figures/fig04_sweep_launch_power.png)

### Receiver Eye Diagrams (`Ch 1`, `Ch 16`, `Ch 32`) & Optical Spectrum
![Eye Diagrams Ch 1, 16, 32](docs/figures/fig06_eye_diagrams_ch1_16_32.png)

![OSA Transmit vs Receive Spectrum](docs/figures/fig05_osa_tx_vs_rx_spectrum.png)

---

## 4. Quick Start & Repository Layout

```bash
pip install -r requirements.txt
python scripts/dwdm_link_budget_calc.py
python -m unittest discover -s tests -v
```

- `index.html` — Standalone interactive browser-based DWDM link-budget calculator.
- `scripts/dwdm_link_budget_calc.py` — Independent Python ITU-T G.694.1 grid & analytical OSNR calculator.
- `scripts/plot_dwdm_results.py` & `scripts/plot_dwdm_results.m` — Python & MATLAB post-processing and plotting scripts.
- `scripts/validate_optisystem_export.py` & `scripts/optisystem_com_helper.py` — Export validation and COM automation utilities.
- `models/EE439_32ch_DWDM.osd` & `models/EE439_32ch_DWDM_DCF.osd` — OptiSystem 24 schematic layouts.
- `docs/figures/` — Complete figure set (`fig01`–`fig06`, architecture SVG, and ITU-T channel grid).
