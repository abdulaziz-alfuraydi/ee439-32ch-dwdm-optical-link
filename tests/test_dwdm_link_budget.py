import math
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from dwdm_link_budget_calc import (  # noqa: E402
    C_LIGHT_M_S,
    compute_analytical_budget,
    generate_itut_grid,
)


class TestDWDMLinkBudget(unittest.TestCase):
    def test_itut_g694_1_32ch_grid(self):
        grid = generate_itut_grid()
        self.assertEqual(len(grid), 32)
        self.assertAlmostEqual(grid[0]["Frequency_THz"], 193.1, places=4)
        self.assertAlmostEqual(grid[15]["Frequency_THz"], 194.6, places=4)
        self.assertAlmostEqual(grid[-1]["Frequency_THz"], 196.2, places=4)
        # Uniform 100 GHz (0.1 THz) spacing & c/f wavelength identity
        for i in range(1, len(grid)):
            self.assertAlmostEqual(grid[i]["Frequency_THz"] - grid[i - 1]["Frequency_THz"], 0.1, places=4)
        expected_lam_ch1 = (C_LIGHT_M_S / (193.1 * 1e12)) * 1e9
        self.assertAlmostEqual(grid[0]["Wavelength_nm"], expected_lam_ch1, places=3)

    def test_baseline_50km_cw_and_nrz_effective_osnr(self):
        b_cw = compute_analytical_budget(bitrate_gbps=10.0, p_ch_dbm=0.0, fiber_km=50.0, spans=1, use_dcf=False)
        lb = b_cw["link_budget"]
        self.assertAlmostEqual(lb["post_mux_fiber_launch_power_per_ch_dbm"], -2.0, places=2)
        self.assertAlmostEqual(lb["in_loop_edfa_gain_db"], 10.0, places=2)
        self.assertAlmostEqual(lb["received_optical_power_per_ch_dbm"], -5.0, places=2)
        self.assertAlmostEqual(lb["analytical_osnr_0_1nm_db"], 41.43, places=2)

        # Post-EDFA passive losses attenuate signal and ASE equally -> OSNR must be invariant
        b_extra_demux = compute_analytical_budget(
            bitrate_gbps=10.0, p_ch_dbm=0.0, fiber_km=50.0, spans=1, demux_loss_db=5.0, connector_margin_db=3.0
        )
        self.assertAlmostEqual(
            b_extra_demux["link_budget"]["analytical_osnr_0_1nm_db"],
            lb["analytical_osnr_0_1nm_db"],
            places=6,
        )
        self.assertAlmostEqual(b_extra_demux["link_budget"]["received_optical_power_per_ch_dbm"], -10.0, places=2)

        # Effective NRZ post-MUX average launch power (-5.29 dBm -> p_ch=-3.29 dBm with 2 dB MUX) yields 38.14 dB OSNR
        b_nrz = compute_analytical_budget(bitrate_gbps=10.0, p_ch_dbm=-3.29, fiber_km=50.0, spans=1, use_dcf=False)
        self.assertAlmostEqual(b_nrz["link_budget"]["analytical_osnr_0_1nm_db"], 38.14, places=2)

    def test_4_span_dcf_240km_scaling_and_osnr_drop(self):
        b1 = compute_analytical_budget(bitrate_gbps=10.0, p_ch_dbm=0.0, fiber_km=50.0, spans=1, use_dcf=True)
        b4 = compute_analytical_budget(bitrate_gbps=10.0, p_ch_dbm=0.0, fiber_km=50.0, spans=4, use_dcf=True)
        self.assertAlmostEqual(b4["inputs"]["smf_transmission_distance_km"], 200.0, places=2)
        self.assertAlmostEqual(b4["inputs"]["total_physical_fiber_length_km"], 240.0, places=2)
        self.assertAlmostEqual(b4["link_budget"]["dcf_length_per_span_km"], 10.0, places=2)
        self.assertAlmostEqual(b4["link_budget"]["in_loop_edfa_gain_db"], 15.0, places=2)
        self.assertAlmostEqual(b4["dispersion_analysis"]["net_residual_dispersion_ps_nm"], 0.0, places=4)
        # 4 identical spans incur 10*log10(4) = 6.02 dB OSNR penalty vs 1 span
        osnr_delta = b1["link_budget"]["analytical_osnr_0_1nm_db"] - b4["link_budget"]["analytical_osnr_0_1nm_db"]
        self.assertAlmostEqual(osnr_delta, 10.0 * math.log10(4.0), places=2)

    def test_engineering_warnings_trigger(self):
        b_disp = compute_analytical_budget(bitrate_gbps=10.0, fiber_km=100.0, spans=1, use_dcf=False)
        self.assertTrue(any("CRITICAL DISPERSION WARNING" in w for w in b_disp["engineering_warnings"]))
        b_kerr = compute_analytical_budget(bitrate_gbps=10.0, p_ch_dbm=8.0, mux_loss_db=2.0, fiber_km=50.0, spans=1)
        self.assertTrue(any("NONLINEARITY WARNING" in w for w in b_kerr["engineering_warnings"]))

    def test_interactive_dashboard_offline_purity(self):
        html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"<script[^>]+src=['\"]https?://", html, re.IGNORECASE))
        self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", html, re.IGNORECASE))
        self.assertIn("ANALYTICAL / THEORETICAL REFERENCE ONLY", html)


if __name__ == "__main__":
    unittest.main()
