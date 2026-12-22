"""Auto-SHHV's workflow (user, 2026-12-19): "first scan 2w at 7000Oe from 0 to -360degree, then calculate the max 2w
corresponding angle. then scan a new angle to set the max at the middle of the scan. the angle range is from -360 to
360degree. scan a 2w field sequence at1.5mA then 1w at 1000Oe/0.5mA. ... only a start button and can show the process
of workflow pls."  The page, worker and stage controller are test_rte_angle_end_to_end's; no window opens."""
import csv
import inspect
import json
import math
import re
from pathlib import Path
import unittest
from unittest.mock import patch

import test_rte_angle_end_to_end as ete
from test_rte_angle_end_to_end import app


class TheMaximum(unittest.TestCase):
    def test_the_fit_finds_the_maximum_of_a_noisy_cosine_with_an_offset_step(self):
        angles = [-5.0 * n for n in range(73)]
        for maximum in (-95.0, -300.0, -10.0, 170.0):
            values = [3e-7 + 2e-6 * math.cos(math.radians(a - maximum)) + 4e-7 * math.cos(math.radians(3 * (a - maximum))) + (1.5e-7 * a / -360.0) for a in angles]
            fit = app.rte_auto_maximum(angles, values)
            self.assertAlmostEqual((fit["angle_deg"] - maximum + 180.0) % 360.0 - 180.0, 0.0, delta=3.0, msg=maximum)
            self.assertAlmostEqual(fit["amplitude_v"], 1.6e-6, delta=1e-7, msg="A: of 2 cos + 0.4 cos 3, B = 0.8 takes 0.4 of the cos")
            self.assertEqual(fit["points"], 73)

    def test_the_maximum_is_the_a_terms_in_the_real_equation(self):
        """User, 2026-12-20: "use the real fit equation", then with the deck's figure (the A term's maximum at 180°, the
        curve's own top near 135°): "like this left-button plot shift method"."""
        angles = [-5.0 * n for n in range(73)]
        for alpha0 in (0.0, -89.3, 45.0, 6.3):
            for a, b, c, d in ((-1.0, 0.3, 0.05, 0.4), (-1.0, -0.4, 0.05, -0.4), (1.0, -0.1, 0.1, 0.3), (-1.0, 0.0, 0.0, 0.0)):
                values = [1e-6 * sum(k * t for k, t in zip((a, b, c, d, 1.5), app.rte_auto_model_row(-stage - alpha0))) for stage in angles]
                fit = app.rte_auto_maximum(angles, values)
                wanted = -alpha0 - (180.0 if a < 0 else 0.0)
                self.assertAlmostEqual((fit["angle_deg"] - wanted + 180.0) % 360.0 - 180.0, 0.0, delta=0.06, msg=(alpha0, a, b, c, d))
                self.assertAlmostEqual(fit["amplitude_v"], 1e-6, delta=1e-9)
                self.assertTrue(-180.0 <= fit["angle_deg"] < 180.0)

    def test_blank_angles_and_readings_are_left_out_and_too_few_or_flat_is_refused(self):
        angles = [-30.0 * n for n in range(13)]
        values = [1e-6 * math.cos(math.radians(a + 60.0)) for a in angles]
        self.assertAlmostEqual(app.rte_auto_maximum(angles + ["", None], values + [1.0, 2.0])["angle_deg"], -60.0, places=6)
        with self.assertRaisesRegex(ValueError, "at least 12 over 300"):
            app.rte_auto_maximum(angles[:8], values[:8])
        with self.assertRaisesRegex(ValueError, "not above"):
            app.rte_auto_maximum(angles, [1e-6 * (-1) ** n for n in range(13)])
        with self.assertRaisesRegex(ValueError, "not above"):
            app.rte_auto_maximum(angles, [2e-6] * 13)

    def test_the_range_puts_the_maximum_in_the_middle_inside_the_stages_limit(self):
        for maximum, step, expected in ((-95.0, 5.0, (-275.0, 85.0, -95.0)), (-93.0, 5.0, (-273.0, 87.0, -93.0)), (-300.0, 5.0, (-120.0, 240.0, 60.0)),
                                        (0.0, 5.0, (-180.0, 180.0, 0.0)), (-180.0, 5.0, (-360.0, 0.0, -180.0)), (179.0, 5.0, (-1.0, 359.0, 179.0)), (179.97, 5.0, (-360.0, 0.0, -180.0)),
                                        (-359.0, 5.0, (-179.0, 181.0, 1.0)), (100.0, 30.0, (-80.0, 280.0, 100.0)), (-93.3721, 5.0, (-273.4, 86.6, -93.4))):      # user, 2026-12-19: "not restrict to multiples of 5-degree"
            found = app.rte_auto_range(maximum, step)
            self.assertEqual(found, expected, maximum)
            self.assertTrue(all(abs(angle) <= app.NEWMARK_CABLE_LIMIT_DEG for angle in found[:2]))
            self.assertEqual(found[1] - found[0], 360.0)

    def test_the_line_says_where_the_workflow_is(self):
        """User, 2026-12-19: "Remember to add a status bar that displays the current step and updates the progress in real time."."""
        # The two pre-scans are one step that says which of them runs (user, 2026-12-19: "why only one pre-scan?", then
        # "merge pre-scan 1 & 2 to one step pls.").
        self.assertEqual(app.rte_auto_progress_text(1, None, 9, 0.5),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G, 2 scans: running 25 %, scan 1 of 2  2) 2ω, 9 field(s): waiting  3) 1ω 1000 G, 0.5 mA: waiting  |  step 1 of 3, whole workflow 4 %")
        self.assertIn("1) 2ω pre-scan 7000 G, 2 scans: running 75 %, scan 2 of 2  2) 2ω", app.rte_auto_progress_text(1, (-275.0, 85.0, -95.0), 9, 0.5, None, 2))
        self.assertEqual(app.rte_auto_progress_text(2, (-275.0, 85.0, -95.0), 9, 1 / 3, "4"),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G, 2 scans: done  2) 2ω, 9 field(s), -275° to 85° (2ω maximum at -95°): running 33 %, field 4 of 9  3) 1ω 1000 G, 0.5 mA: waiting  |  step 2 of 3, whole workflow 42 %")
        self.assertEqual(app.rte_auto_progress_text(3, (-275.0, 85.0, -95.0), 9, 1.0),
                         "Auto-SHHV: 1) 2ω pre-scan 7000 G, 2 scans: done  2) 2ω, 9 field(s), -275° to 85° (2ω maximum at -95°): done  3) 1ω 1000 G, 0.5 mA: running 100 %  |  step 3 of 3, whole workflow 100 %")
        self.assertIn("1) 2ω pre-scan at 7000 G, 0° to -360°", app.RTE_AUTO_IDLE_TEXT)
        self.assertEqual((app.RTE_AUTO_TABS, app.RTE_AUTO_PRE_FIELD_G, app.RTE_AUTO_PRE_RANGE, app.RTE_AUTO_1W_FIELD_G, app.RTE_AUTO_1W_CURRENT_MA),
                         (("Auto-SHHV",), "7000", ("0", "-360"), "1000", "0.5"))


class TheFit(unittest.TestCase):
    """User, 2026-12-19: "when finish scan, direct fit and plot the R2w_FL & R2w_DL, add a input of parameters, default
    using the B26B parameters."; "the parameter boxes should only input R_AHE, u_0Hk. no ξ_DL. the ξ_DL is the output"."""

    def test_the_defaults_are_b23bs(self):
        self.assertEqual((app.RTE_AUTO_RAHE_OHM, app.RTE_AUTO_HK_OE, app.RTE_AUTO_MS_T, app.RTE_AUTO_PY_NM, app.RTE_AUTO_SOURCE_NM, app.RTE_AUTO_ALPHA0_DEG, app.RTE_AUTO_LINE_MIN_FIELD_OE),
                         ("1.105", "7371", "1", "6", 14.1, "0", 990.0), 'user, 2026-12-20: "default parameters use B23B\'s pls."; the decks\' FIT_FLOOR 990 Oe')
        # User, 2026-12-19: "make the magnetisation and thickness of the Py layer also as input pls. also set a default
        # values."  The defaults give the analysis scripts' 0.2406 per Oe at 1.5 mA; ξ ∝ M_s, and ∝ 1 / current.
        self.assertAlmostEqual(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, source_nm=14.1), 0.2406, places=4)
        self.assertAlmostEqual(app.rte_auto_xi_per_oe(0.495, 6.0, 1.5, source_nm=14.1), 0.2406 / 2, places=4)
        self.assertAlmostEqual(app.rte_auto_xi_per_oe(0.99, 6.0, 3.0, source_nm=14.1), 0.2406 / 2, places=4)
        self.assertGreater(app.rte_auto_xi_per_oe(0.99, 12.0, 1.5, source_nm=14.1), 2 * 0.2406, "a thicker Py: more moment, and less of the current in the SRO")
        # User, 2026-12-19: "yes, add those boxes too with default values pls including SRO, Py thickness and its resistivity."
        self.assertAlmostEqual(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, py_rho=70.0, source_nm=14.1, source_rho=250.0, width_um=10.0), 0.2406, places=4)
        self.assertAlmostEqual(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, source_nm=14.1, width_um=20.0), 2 * 0.2406, places=3, msg="twice the width: half the current density")
        self.assertLess(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, source_nm=14.1, source_rho=125.0), 0.2406, "a better conducting SRO carries more of the current")
        self.assertLess(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, source_nm=14.1, py_rho=140.0), 0.2406)
        self.assertIsNone(app.rte_auto_xi_per_oe(0.99, 6.0, 1.5, width_um=None))
        for bad in ((None, 6.0, 1.5), (0.99, 0.0, 1.5), (0.99, 6.0, None), (float("nan"), 6.0, 1.5)):
            self.assertIsNone(app.rte_auto_xi_per_oe(*bad))

    def test_alpha_counts_from_the_2w_maximum_at_180(self):
        self.assertEqual(app.rte_auto_alpha(-95.0, -95.0), 180.0)
        self.assertEqual(app.rte_auto_alpha(-275.0, -95.0), 360.0)
        self.assertEqual(app.rte_auto_alpha(85.0, -95.0), 0.0)

    def test_a_fields_fit_returns_the_four_terms(self):
        alphas = [5.0 * n for n in range(73)]
        truth = dict(A=-5.6e-4, B=1.2e-4, C=3e-5, D=-2e-5, offset=1.1e-3)

        def model(alpha):
            a = math.radians(alpha)
            return truth["A"] * math.cos(a) + truth["B"] * (2 * math.cos(a) ** 3 - math.cos(a)) + truth["C"] * math.cos(2 * a) + truth["D"] * math.sin(2 * a) + truth["offset"]
        fit = app.rte_auto_field_fit(alphas, [model(alpha) for alpha in alphas])
        for name, value in truth.items():
            self.assertAlmostEqual(fit[name], value, delta=1e-9, msg=name)
        self.assertLess(fit["residual"], 1e-10)
        with self.assertRaises(ValueError):
            app.rte_auto_field_fit(alphas[:5], [0.0] * 5)
        self.assertAlmostEqual(app.rte_auto_rphe(alphas, [0.3 + 0.05 * math.sin(2 * math.radians(a)) + 0.01 * math.cos(math.radians(a)) for a in alphas]), 0.05, places=9)
        self.assertAlmostEqual(app.rte_auto_rphe(alphas, [-0.05 * math.sin(2 * math.radians(a)) for a in alphas]), 0.05, places=9, msg="the amplitude, unsigned")

    def test_the_lines_give_h_dl_xi_dl_and_h_fl(self):
        rahe, hk, rphe, h_dl, h_fl, r_ane = 1.6083, 7102.0, 0.05, -4.0, 0.3, 2e-5
        fits = [dict(field_oe=field, A=rahe * (h_dl / 2.0) / (field + hk) + r_ane, B=rphe * h_fl / field) for field in (6998.0, 4900.0, 2600.0, 1500.0, 999.0, 500.0)]
        fits[-1]["A"] += 1e-3                  # below 995 Oe: drawn hollow, not in the lines
        fits[-1]["B"] += 1e-3
        lines = app.rte_auto_lines(fits, rahe, hk, rphe, 1.5, 0.99, 6.0, source_nm=14.1)
        self.assertAlmostEqual(lines["H_DL_oe"], h_dl, places=6)
        self.assertAlmostEqual(lines["xi_DL"], 0.2406 * h_dl, places=3)
        self.assertIsNone(app.rte_auto_lines(fits, rahe, hk, rphe, 1.5)["xi_DL"], "no M_s or thickness: H_DL only")
        self.assertAlmostEqual(lines["dl_line"][1] * rahe, r_ane, places=9)
        self.assertAlmostEqual(lines["H_FL_plus_Oe_oe"], h_fl, places=6)
        self.assertEqual([keep for _x, _y, keep in lines["dl_points"]], [True] * 5 + [False])
        self.assertAlmostEqual(lines["dl_points"][0][0], 1.0 / ((6998.0 + hk) * 1e-4))
        self.assertAlmostEqual(lines["fl_points"][4][0], 1.0 / (999.0 * 1e-4))
        self.assertAlmostEqual(app.rte_auto_lines(fits, rahe, hk, rphe, 3.0, 0.99, 6.0, source_nm=14.1)["xi_DL"], 0.2406 * h_dl / 2.0, places=3, msg="twice the read current: half the efficiency for the same field")
        # Without R_PHE (before the 1ω scan) B is shown as it is, with its line through zero from the first field on (user,
        # 2026-12-19: "also fit for field-like, should cross zero point") but no H_FL + H_Oe yet; a bad box gives no damping-like points.
        early = app.rte_auto_lines(fits[:1], rahe, hk, None, 1.5)
        self.assertEqual((early["dl_line"], early["H_DL_oe"], early["H_FL_plus_Oe_oe"]), (None, None, None))
        self.assertEqual(early["fl_line"][1], 0.0)
        self.assertAlmostEqual(early["fl_line"][0], fits[0]["B"] * fits[0]["field_oe"] * 1e-4)
        both = app.rte_auto_lines(fits, rahe, hk, None, 1.5)
        used = [(x, y) for x, y, keep in both["fl_points"] if keep]
        self.assertAlmostEqual(both["fl_line"][0], sum(x * y for x, y in used) / sum(x * x for x, _y in used))
        self.assertAlmostEqual(app.rte_auto_lines(fits, rahe, hk, rphe, 1.5)["fl_line"][0] * rphe, both["fl_line"][0], msg="the same line, over R_PHE")
        self.assertAlmostEqual(early["fl_points"][0][1], fits[0]["B"])
        self.assertEqual(app.rte_auto_lines(fits, None, hk, rphe, 1.5)["dl_points"], [])

    def test_an_empty_alpha0_box_takes_the_pre_scans(self):
        """User, 2026-12-20, with a fit that missed its points: "fix it".  The box had started on 0 and the cross wanted 135."""
        near = app.rte_auto_nearest_alpha0
        self.assertEqual([near(m) for m in (45.0, 33.0, 134.6, 174.6, -174.0, 2.0, -2.0, 89.3, -315.0)], [135, 135, 45, 0, 0, 180, 180, 90, 135])
        self.assertEqual([near(m, "15") for m in (-165.0, 160.0, 15.0, 105.0, -75.0)], [-15, -15, 165, 75, -105])
        self.assertEqual([near(m, "45") for m in (45.0, 20.0, 70.0)], [135, 135, 135])

        class Box:
            def __init__(self, value=""): self.value = value
            def get(self): return self.value
            def set(self, value): self.value = value
        panel = app.RTEPanel.__new__(app.RTEPanel)
        panel._rte_auto_redraw = lambda: None
        panel.rte_auto_alpha0 = Box("")
        panel.rte_auto_data = {}
        self.assertEqual((panel._rte_auto_alpha0(), panel._rte_auto_alpha0_note()), (0.0, ""), "before the pre-scan")
        panel.rte_auto_data = dict(maximum_deg=40.0)
        self.assertEqual(panel._rte_auto_alpha0(), 135.0)
        self.assertEqual(panel._rte_auto_alpha0_note(), "Fit α0 = 135° (chosen from the pre-scan)")
        panel.rte_auto_alpha0.set("0")      # typed: kept, and warned about
        self.assertEqual(panel._rte_auto_alpha0(), 0.0)
        self.assertIn("probably 135°", panel._rte_auto_alpha0_note())

    def test_the_best_alpha0_of_the_table_is_chosen(self):
        """User, 2026-12-20: "it only has these angles, can you choose the best to fit?" """
        angles = {"0": [0, 180, 90, -90], "15": [-15, 165, 75, -105], "30": [-30, 150, 60, -120], "45": [45, -135, 135, -45]}     # 11->13, 13->11, 12->10, 10->12
        table = {(cross, index): float(want) for cross, row in angles.items() for index, want in enumerate(row)}
        self.assertEqual(len(set(table.values())), 16)
        stages = [-5.0 * n for n in range(73)]
        for (cross, pad), want in table.items():
            for tilt in (-5.5, 0.0, 5.5):
                for sign in (1.0, -1.0):
                    phe = app.rte_auto_phe_direction(stages, [100.0 + sign * 0.3 * math.sin(2 * math.radians(-s - want - tilt)) + 0.02 * math.cos(math.radians(s)) for s in stages])
                    for scatter in (-22.0, 0.0, 22.0):
                        maximum = -want - 180.0 + scatter
                        self.assertEqual(app.rte_auto_best_alpha0(maximum, phe) % 360.0, want % 360.0, (cross, pad, tilt, scatter))
        self.assertIsNone(app.rte_auto_phe_direction(stages, [1.0 + 0.1 * (-1) ** n for n in range(73)]), "no planar Hall signal")
        self.assertEqual(app.rte_auto_best_alpha0(45.0), app.rte_auto_nearest_alpha0(45.0))

        class Box:
            def __init__(self, value=""): self.value = value
            def get(self): return self.value
        for typed, after in (("", -15.0), ("0", 0.0)):       # a cross 15, 11 -> 13, not named in the boxes
            panel, said = app.RTEPanel.__new__(app.RTEPanel), []
            panel.thread_log = said.append
            panel.rte_auto_alpha0 = Box(typed)
            sweep = [(0.0, 1.5e-3 * (-3e-4 * math.cos(math.radians(-s + 15.0)) + 1e-4), 1.5, 7000.0, s) for s in stages]
            panel.rte_auto_data = dict(maximum_deg=-168.0, v2w={1: sweep}, v1w=[(0.0, 1.5e-3 * 0.3 * math.sin(2 * math.radians(-s + 15.0)), 1.5, 1000.0, s) for s in stages])
            panel._rte_auto_fit_fields()
            self.assertEqual(panel._rte_auto_alpha0(), 0.0)
            panel._rte_auto_fit_rphe()
            self.assertEqual(panel._rte_auto_alpha0(), after)
            self.assertEqual(len(said), int(not typed))
            self.assertAlmostEqual(panel.rte_auto_data["fits"][0]["A"], -3e-4 * (1.0 if not typed else math.cos(math.radians(15.0))))
        self.assertEqual(panel._rte_auto_alpha0_source(), "pre-scan and 1w scan")
        # V+ and V- swapped turns every signal: the maximum is 180° away and so is α0, and A and B come out the same.
        found = []
        for sign in (1.0, -1.0):
            signal = lambda s: sign * (-3e-4 * math.cos(math.radians(-s - 45.0)) + 4e-5 * app.rte_auto_model_row(-s - 45.0)[1])
            alpha0 = app.rte_auto_best_alpha0(-225.0 if sign > 0 else -45.0, app.rte_auto_phe_direction(stages, [sign * 0.3 * math.sin(2 * math.radians(-s - 45.0)) for s in stages]))
            fit = app.rte_auto_field_fit([app.rte_auto_fit_alpha(s, alpha0) for s in stages], [signal(s) for s in stages])
            found.append((alpha0, round(fit["A"], 9), round(fit["B"], 9)))
        self.assertEqual(found, [(45.0, -3e-4, 4e-5), (-135.0, -3e-4, 4e-5)])

    def test_a_wrong_alpha0_is_said(self):
        """User, 2026-12-20, by the data session: B23B-45C was fitted with Fit α0 still 0 (right: 45) and nothing showed it."""
        warn = app.rte_auto_alpha0_warning
        self.assertEqual(warn(0.0, 134.6), "CHECK Fit α0 = 0°: the pre-scan gives 45°, so probably 45°")
        self.assertIn("probably 45°", warn(0.0, 141.6))
        for alpha0, maximum in ((45.0, 134.6), (45.0, 141.6), (0.0, 174.6), (0.0, -174.0), (90.0, 89.3), (180.0, 5.1), (-180.0, -5.8), (-90.0, -90.0), (-135.0, -45.0)):
            self.assertEqual(warn(alpha0, maximum), "", (alpha0, maximum))
        self.assertIn("probably 0°", warn(180.0, 174.6), "180° off: the fit is as good, the signs are not")
        self.assertIn("probably 180°", warn(0.0, 2.0))
        self.assertIn("probably 180°", warn(0.0, -2.0))
        self.assertEqual(warn(0.0, None), "", "before the pre-scan")
        alphas = [5.0 * n for n in range(73)]
        sine = lambda off: app.rte_auto_rphe_share(alphas, [1.0 + 0.3 * math.sin(math.radians(2 * (a - off))) for a in alphas])
        self.assertAlmostEqual(sine(0.0), 1.0)
        self.assertAlmostEqual(sine(45.0), 0.0)
        self.assertEqual(warn(45.0, 134.6, sine(12.0)), "")
        self.assertIn("% of the 1ω 2α signal is sin 2α", warn(45.0, 134.6, sine(40.0)))

    def test_the_sample_choice_fills_the_boxes(self):
        """User, 2026-12-20: "add a sample selection here, B23B, B26A, B26B. when I select it using corresponding parameters.
        also can be edited myself." """
        self.assertEqual(list(app.RTE_AUTO_SAMPLES), ["B23B", "B26A", "B26B"])
        self.assertEqual(app.RTE_AUTO_SAMPLE, "B23B")
        start = app.RTE_AUTO_SAMPLES[app.RTE_AUTO_SAMPLE]
        self.assertEqual((start["R_AHE_ohm"], start["mu0Hk_oe"], start["Py_mu0Ms_T"], start["Py_nm"], start["source_nm"]),
                         (app.RTE_AUTO_RAHE_OHM, app.RTE_AUTO_HK_OE, app.RTE_AUTO_MS_T, app.RTE_AUTO_PY_NM, f"{app.RTE_AUTO_SOURCE_NM:g}"), "the boxes start on B23B's")
        self.assertEqual({k: (v["R_AHE_ohm"], v["mu0Hk_oe"]) for k, v in app.RTE_AUTO_SAMPLES.items()}, {"B23B": ("1.105", "7371"), "B26A": ("1.554", "6190"), "B26B": ("1.608", "7102")})

        class Box:
            def __init__(self, value=""): self.value = value
            def get(self): return self.value
            def set(self, value): self.value = value
        panel = app.RTEPanel.__new__(app.RTEPanel)
        panel.rte_auto_rahe, panel.rte_auto_hk, panel.rte_auto_ms, panel.rte_auto_py, panel.rte_auto_alpha0 = Box("9"), Box("9"), Box("9"), Box("9"), Box("-90")
        panel.rte_auto_stack = {key: Box("9") for key in ("py_rho", "source_nm", "source_rho", "width_um")}
        panel._rte_auto_pick_sample("B26A")
        self.assertEqual([b.get() for b in (panel.rte_auto_rahe, panel.rte_auto_hk, panel.rte_auto_ms, panel.rte_auto_py)], ["1.554", "6190", "1", "6"])
        self.assertEqual({k: b.get() for k, b in panel.rte_auto_stack.items()}, dict(py_rho="70", source_nm="14.1", source_rho="250", width_um="10"))
        self.assertEqual(panel.rte_auto_alpha0.get(), "-90", "α0 is the pads', not the sample's")
        panel.rte_auto_rahe.set("1.6")      # typed over: kept until the next choice
        panel._rte_auto_pick_sample("nothing")
        self.assertEqual(panel.rte_auto_rahe.get(), "1.6")

    def test_the_fit_is_the_decks(self):
        """User, 2026-12-20, by the data session: "make the Auto-SHHV fit in Transport_RT use the same fit as the SHHV decks".
        α = -stage - α0 with α0 typed; per-field standard errors; the lines' errors as shhv_cross_slide.py.  The deck's
        numbers for B23B-0C AutoSHHV_20261219_220809 (A 7000 Oe -141.0 µΩ, H_DL -0.03 ± 0.20 Oe, H_FL + H_Oe
        +0.275 ± 0.016 Oe) were matched on the real files before this test was written; here made-up data."""
        self.assertEqual(app.rte_auto_fit_alpha(-90.0, 0.0), 90.0)
        self.assertEqual(app.rte_auto_fit_alpha(-90.0, -90.0), 180.0)
        inverse = app.rte_auto_inverse([[4.0, 7.0], [2.0, 6.0]])
        for got, want in zip(sum(inverse, []), (0.6, -0.7, -0.2, 0.4)):
            self.assertAlmostEqual(got, want)
        alphas = [5.0 * n for n in range(72)]
        noise = [1e-6 * math.sin(7.3 * n) for n in range(72)]
        fit = app.rte_auto_field_fit(alphas, [2e-4 * math.cos(math.radians(a)) + e for a, e in zip(alphas, noise)])
        squares = sum((e - fit["offset"] - fit["A"] * math.cos(math.radians(a)) - fit["B"] * (2 * math.cos(math.radians(a)) ** 3 - math.cos(math.radians(a))) - fit["C"] * math.cos(math.radians(2 * a)) - fit["D"] * math.sin(math.radians(2 * a)) + 2e-4 * math.cos(math.radians(a))) ** 2 for a, e in zip(alphas, noise))
        self.assertGreater(fit["A_se"], 0.0)
        self.assertAlmostEqual(fit["offset_se"], math.sqrt(squares / (72 - 5) / 72), delta=1e-12, msg="even angles: the offset's error is σ/√n")
        rahe, hk = 1.105, 7371.0
        fields = (7000.0, 5000.0, 3000.0, 1000.0)
        fits = [dict(field_oe=h, A=-1.4e-4 + d, A_se=5e-6, B=0.32 * 0.27 / h, B_se=1e-6) for h, d in zip(fields, (1e-6, -1e-6, 1e-6, -1e-6))]
        lines = app.rte_auto_lines(fits, rahe, hk, 0.32, 1.5, 0.99, 6.0, source_nm=14.1)
        xs = [1e4 / (hk + h) for h in fields]
        sxx = sum(x * x for x in xs) - sum(xs) ** 2 / 4
        self.assertAlmostEqual(lines["H_DL_se_oe"], 2e4 * math.sqrt((5e-6 / rahe) ** 2 / sxx), places=9, msg="the points' errors are above their scatter: they decide")
        self.assertAlmostEqual(lines["xi_DL_se"], 0.2406 * lines["H_DL_se_oe"], places=4)
        self.assertAlmostEqual(lines["H_FL_plus_Oe_oe"], 0.27, places=9)
        self.assertAlmostEqual(lines["H_FL_plus_Oe_se_oe"], 1e4 * math.sqrt((1e-6 / 0.32) ** 2 / sum((1e4 / h) ** 2 for h in fields)), places=9)
        self.assertIsNone(app.rte_auto_lines(fits, rahe, hk, None, 1.5)["H_FL_plus_Oe_se_oe"])

    def test_the_third_column_shows_one_fields_fit_and_its_terms(self):
        """User, 2026-12-20: "add one more column to show the 2w single curve fitting results pls. on the right"; "right
        button area show the A,B,C,D definition"."""
        from unittest.mock import Mock
        self.assertEqual([name for name, *_rest in app.RTE_AUTO_TERMS], ["A", "B", "C", "D"])
        truth = dict(A=-1.4e-4, B=3e-5, C=1e-5, D=-2e-5, offset=4e-4)
        stages = [-5.0 * n for n in range(73)]
        volts = lambda stage: 1.5e-3 * sum(truth[k] * t for k, t in zip(("A", "B", "C", "D", "offset"), app.rte_auto_model_row(-stage)))

        def canvas(width=420, height=300):
            made = Mock()
            made.winfo_width.return_value, made.winfo_height.return_value = width, height
            return made
        panel = app.RTEPanel.__new__(app.RTEPanel)
        panel.rte_auto_data = dict(v2w={n: [(0.0, volts(s), 1.5, h, s) for s in stages] for n, h in ((1, 7000.0), (2, 5900.0), (3, 4900.0))}, fits=[])
        panel.rte_auto_alpha0 = Mock(get=lambda: "0")
        panel._rte_auto_redraw, panel.rte_auto_fit_shown = (lambda: None), None
        plot, terms = panel.rte_auto_fit_canvases = [canvas(), canvas()]
        texts = lambda made: [call.kwargs.get("text", "") for call in made.create_text.call_args_list]
        panel._rte_auto_draw_fit({})
        self.assertIn("Waiting for a field's sweep", texts(plot))
        self.assertTrue(any("C = R_PHE H_DLᶻ / H: unconventional torque" in text for text in texts(terms)), 'the definitions are there before a fit; user, 2026-12-20: "C is a unconventional torque part"')
        self.assertIn("D: thermal, constant with H", texts(terms))
        panel._rte_auto_next_fit()      # nothing to step through yet
        panel._rte_auto_fit_fields()
        self.assertEqual(len(panel.rte_auto_data["fits"]), 3)
        seen = []
        for _click in range(5):
            seen.append((panel._rte_auto_shown_fit()["field_index"], panel.rte_auto_fit_shown))
            panel._rte_auto_next_fit()
        self.assertEqual(seen, [(3, None), (1, 1), (2, 2), (3, 3), (3, None)], "the latest, then each field, then the latest again")
        plot, terms = panel.rte_auto_fit_canvases = [canvas(), canvas()]
        panel.rte_auto_fit_shown = None
        panel._rte_auto_draw_fit({4900.0: "#123456"})
        self.assertEqual(plot.create_oval.call_count, 73)
        self.assertEqual({call.kwargs["outline"] for call in plot.create_oval.call_args_list}, {"#123456"})
        self.assertTrue(any(text.startswith("4900 Oe (latest), rms 0 nV") for text in texts(plot)))
        curves = {call.kwargs["fill"]: call.args for call in plot.create_line.call_args_list if len(call.args) > 100}
        self.assertEqual(set(curves), {"#000000", *(term[2] for term in app.RTE_AUTO_TERMS)})
        black = curves["#000000"]       # the fit goes through the points
        for call in plot.create_oval.call_args_list:
            x, y = call.args[0] + 3, call.args[1] + 3
            nearest = min(zip(black[::2], black[1::2]), key=lambda at: abs(at[0] - x))
            self.assertLess(abs(nearest[1] - y), 5.0)
        blue = curves[app.RTE_AUTO_TERMS[0][2]]
        self.assertEqual(min(range(len(blue) // 2), key=lambda n: blue[2 * n + 1]), 60, "A < 0: its maximum at α = 180°, here stage -180°, the middle")
        for label in ("-360", "-180", "0", "Stage angle (°)"):
            self.assertIn(label, texts(plot))
        self.assertTrue(any("A = -140.0 ± 0.0 µΩ" in text for text in texts(terms)))
        self.assertTrue(any("B = +30.0 ± 0.0 µΩ" in text for text in texts(terms)))
        for tiny in (canvas(1, 1), canvas(120, 60)):
            app.rte_auto_draw_fit_plot(tiny, [(0.0, 1e-7)], panel.rte_auto_data["fits"][0], None, False, Mock())
            app.rte_auto_draw_terms(tiny, None)

    def test_the_line_plot_draws_points_line_and_result(self):
        from unittest.mock import Mock
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 500, 300
        app.rte_auto_draw_line_plot(canvas, [(1.0, 2.0, True), (2.0, 4.0, True), (3.0, 9.0, False)], (2.0, 0.0), "x", "y", "H_DL = 1 Oe", Mock())
        ovals = canvas.create_oval.call_args_list
        self.assertEqual([call.kwargs["fill"] for call in ovals], ["#1976a3", "#1976a3", "white"])
        self.assertIn("H_DL = 1 Oe", [call.kwargs.get("text") for call in canvas.create_text.call_args_list])
        self.assertEqual(sum(1 for call in canvas.create_line.call_args_list if call.kwargs.get("fill") == "#d32f2f"), 1)
        app.rte_auto_draw_line_plot(object(), [(1.0, 2.0, True)], None, "x", "y", "", Mock())      # a stand-in without a canvas's calls: nothing


class TheWorkflow(ete.OuterScanTests):
    """The three scans on the harness's magnet (100 G per A, 10 A at most): the pre-scan at 100 G, the list
    "100, 20" G, the 1ω scan at 50 G.  SR830-1's X is a cosine of the stage angle with its maximum at ``maximum``."""

    def make_auto(self, maximum=-95.0, amplitude=1e-6, step="30", model=False):
        h = self.make_field_list("100, 20", meter="sr830", span=("0", "-360", step))
        panel = h.panel
        self.assertEqual(panel.rte_measurement, "Auto-SHHV")
        for name, value in (("RTE_AUTO_PRE_FIELD_G", "100"), ("RTE_AUTO_1W_FIELD_G", "50")):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        panel.ppms_transport_current_var.set("1.5")
        panel.ppms_transport_harmonic_a_var.set("1+2+3")

        h.truth = dict(rahe=1.6083, hk=7102.0, rphe=0.05, h_dl=-4.0, h_fl=0.3)

        def sample(lockins):
            angle = h.stage.last_state["angle_deg"]
            # The 2ω signal is in Y (B23B, 2026-12-18); X has its maximum elsewhere, so a fit of X would centre the scans wrongly.
            values = {"sr830_8_y_v": 2e-7 + amplitude * math.cos(math.radians(angle - maximum)), "sr830_8_x_v": 1e-7 * math.cos(math.radians(angle - 20.0)), "sr830_8_r_v": 1e-6, "sr830_8_theta_deg": 5.0,
                      "sr830_8_reference_valid": True}
            step = (panel.__dict__.get("rte_auto") or {}).get("step")
            if model and step in (2, 3):
                a, current, field, t = math.radians(180.0 - (angle - maximum)), float(panel.ppms_transport_current_var.get()) * 1e-3, abs(h.gauss.field_g()), h.truth
                if step == 2:
                    values["sr830_8_y_v"] = current * (t["rahe"] * (t["h_dl"] / 2.0) / (field + t["hk"]) * math.cos(a) + t["rphe"] * t["h_fl"] / field * (2 * math.cos(a) ** 3 - math.cos(a)) + 3e-4)
                else:
                    values["sr830_8_x_v"] = current * (0.2 + t["rphe"] * math.sin(2 * a))
            return values
        panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (sample(lockins), 2)
        panel._average_ppms_transport_sample = lambda frequency, lockins, duration: sample(lockins)
        h.askstring = app.simpledialog.askstring
        h.askstring.reset_mock()
        h.askyesno.reset_mock()
        app.filedialog.askdirectory.reset_mock()
        h.said, h.lines, h.asked = [], [], []
        real_ask = app.ask_scan_start

        def ask(parent, title, question, expected, warning="", **options):
            h.asked.append((title, question, expected, warning))
            return real_ask(parent, title, question, expected, warning, **options)
        patcher = patch.object(app, "ask_scan_start", ask)
        patcher.start()
        self.addCleanup(patcher.stop)
        real_set = panel.rte_auto_line.set

        def set_line(text):
            h.lines.append(text)
            real_set(text)
        panel.rte_auto_line.set = set_line
        panel._rte_dialog = lambda title, text, show=None: h.said.append((title, text))
        return h

    def press(self, h):
        h.panel._rte_start_pressed()
        self.pump(h, until=lambda: h.panel.__dict__.get("rte_auto") is None and not h.panel.ppms_field_scan_running)

    @staticmethod
    def auto_folder(h):
        """User, 2026-12-19: "make all output of autoSHHV into one AutoSHHV file folder like SHHV pls."  The chosen folder
        holds one AutoSHHV_<date>_<time> folder and nothing else."""
        made = list(Path(h.folder.name).iterdir())
        assert len(made) == 1 and made[0].is_dir() and re.fullmatch(r"AutoSHHV_\d{8}_\d{6}(_\d+)?", made[0].name), made
        return made[0]

    @classmethod
    def runs(cls, h):
        found = []
        for folder in sorted((path for path in cls.auto_folder(h).iterdir() if path.is_dir()), key=lambda path: path.stat().st_mtime_ns):
            with (folder / f"{folder.name}.log").open(encoding="utf-8") as handle:
                events = [json.loads(line) for line in handle]
            with (folder / f"{folder.name}.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            found.append((folder, events, rows))
        return sorted(found, key=lambda run: (run[1][0]["auto_shhv"]["step"], run[1][0]["auto_shhv"].get("pre_scan", 0)))

    def test_start_runs_the_three_scans_centred_on_the_2w_maximum(self):
        h = self.make_auto(maximum=-95.0)
        panel = h.panel
        before = [variable.get() for variable in panel._rte_auto_boxes()]
        self.assertEqual(before, ["0", "-360", "100, 20", "1.5", "1+2+3"])
        self.assertEqual(panel.rte_auto_line.get(), app.RTE_AUTO_IDLE_TEXT)
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual(h.said, [])
        # One question, one folder, no file name.
        self.assertEqual(h.askyesno.call_count, 1)
        question = h.askyesno.call_args.args[1]
        for text in ("1. 2ω pre-scan at 100 G, stage 0° to -360° in 30° steps, 1.5 mA RMS.", "2. 2ω at the fields +100, +20 G, 1.5 mA RMS, over 360° with that maximum in the middle.",
                     "3. 1ω at 50 G, 0.5 mA RMS, over the same stage range.", "SAMPLE HOLDER with its wires attached", "between -360° and +360° of the stage zero", "(SR830-1 Y, fit"):
            self.assertIn(text, question)
        # The window shows only the expected time and the warning: the stage sentence is the warning.
        self.assertEqual(len(h.asked), 1)
        self.assertEqual(h.asked[0][0], "Auto-SHHV")
        self.assertRegex(h.asked[0][2], r"^at least \d")
        warning = h.asked[0][3]
        for text in ("four scans one after another with no further question", "SAMPLE HOLDER with its wires attached", "between -360° and +360° of the stage zero, the positive side included"):
            self.assertIn(text, warning)
        self.assertEqual(app.filedialog.askdirectory.call_count, 1)
        h.askstring.assert_not_called()
        runs = self.runs(h)
        # User, 2026-12-19: "add one more scan in new stage angle in the program to locate it more precisely."; "e.g. for scan
        # from 0 to -360, calculate result to -90 to 270, then scan from -90 to 270 to get a new 2w maximum then start field
        # scan from that new range pls.": the pre-scan twice, the second over the range the first gave.
        self.assertEqual(len(runs), 4)
        self.assertIn("The pre-scan is then run once more over 360° with that maximum in the middle", question)
        for (folder, _events, _rows), name in zip(runs, ("SHHV", "SHHV", "SHHV", "PHE")):       # user, 2026-12-19: "the 1w scan should be named as PHE_..."
            self.assertRegex(folder.name, rf"^{name}_\d{{8}}_\d{{6}}(_\d+)?$")
            self.assertEqual(sorted(path.name for path in folder.iterdir())[:2], [f"{folder.name}.csv", f"{folder.name}.log"])
        prepared = [events[0] for _folder, events, _rows in runs]
        self.assertEqual([p["auto_shhv"]["step"] for p in prepared], [1, 1, 2, 3])
        self.assertEqual([p["auto_shhv"].get("pre_scan") for p in prepared], [1, 2, None, None])
        self.assertEqual([p["auto_shhv"]["name"] for p in prepared], ["2ω pre-scan", "2ω pre-scan", "2ω field sequence", "1ω scan"])
        self.assertNotIn("centre_deg", prepared[0]["auto_shhv"])
        for p in prepared[1:]:
            self.assertEqual(p["auto_shhv"]["centre_deg"], -95.0, "not rounded to the 30° step")
            self.assertAlmostEqual(p["auto_shhv"]["maximum_fit_deg"], -95.0, places=3)
            self.assertEqual(p["auto_shhv"]["pre_scan_folder"], str(runs[0][0]))
        self.assertEqual([p["outer"]["values"] for p in prepared], [[100.0], [100.0], [100.0, 20.0], [50.0]])
        self.assertEqual([p["mode"] for p in prepared], ["Angle+Field"] * 4)
        # The stage: 0 to -360, then twice -275 to 85 (the second field's sweep runs back).
        angles = [[round(float(r["stage_angle_deg"])) for r in rows] for _folder, _events, rows in runs]
        down = [-30 * n for n in range(13)]
        up = [-275 + 30 * n for n in range(13)]
        self.assertEqual(angles, [down, up, up[::-1] + up, up[::-1]], "from the low end; the second field's sweep runs back (the alternating sweeps)")
        self.assertTrue(all(abs(angle) <= 360 for scan in angles for angle in scan))
        # The read current and the harmonic of each scan.
        self.assertEqual([c["current_rms_ma"] for c in h.configured], [1.5, 1.5, 1.5, 0.5])
        self.assertEqual([c["harmonic_a"] for c in h.configured], [2, 2, 2, 1])
        for _folder, events, _rows in runs:
            self.assertEqual(events[-1]["outcome"], "completed")
            self.assertEqual(events[-1]["outputs"], {"6221": "zeroed", "kepco": "zeroed"})
        # The boxes are the user's again; the line says how it ended.
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], before)
        self.assertEqual(panel.rte_auto_line.get(), "Auto-SHHV: 1) 2ω pre-scan 100 G, 2 scans: done  2) 2ω, 2 field(s), -275° to 85° (2ω maximum at -95°): done  3) 1ω 50 G, 0.5 mA: done  |  whole workflow 100 % || completed")
        self.assertIn("3) 1ω 50 G, 0.5 mA: running 100 %  |  step 3 of 3, whole workflow 100 %", h.lines[-2])
        # The line moved with every point: step 2's second field, and the whole workflow's share.
        self.assertTrue(any("2) 2ω, 2 field(s), -275° to 85° (2ω maximum at -95°): running 50 %, field 1 of 2  3) 1ω 50 G, 0.5 mA: waiting  |  step 2 of 3, whole workflow 60 %" in line for line in h.lines), h.lines[14:20])
        self.assertEqual([sum(f"scan {n} of 2  2)" in line and "step 1 of 3" in line for line in h.lines) for n in (1, 2)], [15, 15], "per pre-scan: one for the start, one for each of the 13 points and one with the range found")
        self.assertEqual(h.harmonic["830_a"], 1, "SR830-1 back on what its box shows (1+2+3: the first)")
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(any("2ω maximum at stage -95.00°" in line and "from -275° to 85°, centred on -95°" in line for line in h.logged))
        self.assertEqual({entry[-1] for entry in h.log if entry[0] in ("stage", "kepco")}, {h.worker}, "all on the worker")

    def test_a_bad_point_is_found(self):
        """User, 2026-12-21, with a 7 kOe sweep with a dip to -0.8 µV: "if appears this bad point, it will rescan at the same field"."""
        import random
        noise = random.Random(4)
        stages = [-5.0 * n for n in range(73)]
        clean = [1e-6 + 2e-7 * math.cos(math.radians(s + 90.0)) + 5e-8 * math.cos(math.radians(3 * s)) + noise.gauss(0.0, 2.5e-8) for s in stages]
        self.assertEqual(app.rte_auto_bad_points(stages, clean), [])
        dip = list(clean)
        dip[13] -= 1.7e-6
        dip[14] -= 4e-7
        found = app.rte_auto_bad_points(stages, dip)
        self.assertEqual([stage for stage, _off in found], [-65.0])
        self.assertLess(found[0][1], -1.2e-6)
        tenfold = list(clean)
        tenfold[30] += 2.5e-7      # ten times the noise: as the largest points of the saved sweeps without a bad one
        self.assertEqual(app.rte_auto_bad_points(stages, tenfold), [])
        quiet = [1e-6 * math.cos(math.radians(s)) for s in stages]
        quiet[5] += 1.5e-7         # no noise at all: still 200 nV at least
        self.assertEqual(app.rte_auto_bad_points(stages, quiet), [])
        quiet[5] += 1e-7
        self.assertEqual(len(app.rte_auto_bad_points(stages, quiet)), 1)
        self.assertEqual(app.rte_auto_bad_points(stages[:20], dip[:20]), [], "too short to tell")

    def test_a_field_with_a_bad_point_is_scanned_again(self):
        """User, 2026-12-21: "if appears this bad point, it will rescan at the same field"."""
        for always in (False, True):
            with self.subTest(always=always):
                h = self.make_auto(maximum=-90.0, model=True, step="10")
                panel = h.panel
                panel.rte_auto_alpha0.set("-90")
                real = panel._acquire_ppms_first_point
                spoilt = []

                def acquire(frequency, lockins, duration, real_average=panel._average_ppms_transport_sample):
                    values = real_average(frequency, lockins, duration)
                    auto = panel.__dict__.get("rte_auto") or {}
                    if auto.get("step") == 2 and abs(abs(h.gauss.field_g()) - 100.0) < 5.0 and round(h.stage.last_state["angle_deg"]) == -60 and (always or not auto.get("rescan")):
                        values["sr830_8_y_v"] -= 1.7e-6
                        spoilt.append(bool(auto.get("rescan")))
                    return values
                panel._average_ppms_transport_sample = acquire
                panel._acquire_ppms_first_point = lambda frequency, lockins, duration: (acquire(frequency, lockins, duration), 2)
                with patch.object(app, "RTE_AUTO_LINE_MIN_FIELD_OE", 10.0):
                    self.press(h)
                h.showerror.assert_not_called()
                runs = self.runs(h)
                again = [events[0]["auto_shhv"] for _folder, events, _rows in runs if events[0]["auto_shhv"].get("rescan_of")]
                self.assertEqual(spoilt, [False, True, True] if always else [False])
                self.assertEqual(len(runs), 6 if always else 5, "the pre-scans, the field sequence, the scans again, the 1ω scan")
                self.assertEqual(again, [dict(again[0], rescan_of=[dict(field_index=1, field_g=100.0)])] * (2 if always else 1))
                self.assertEqual({float(row["outer_target_field_g"]) for folder, events, rows in runs if events[0]["auto_shhv"].get("rescan_of") for row in rows}, {100.0})
                self.assertEqual(runs[-1][1][0]["auto_shhv"]["step"], 3, "the 1ω scan last")
                data = panel.rte_auto_data
                self.assertEqual([len(points) for points in data["v2w"].values()], [37, 37], "the sweep scanned again replaced the bad one")
                self.assertEqual(bool(app.rte_auto_bad_points([p[4] for p in data["v2w"][1]], [p[1] for p in data["v2w"][1]])), always)
                self.assertEqual([round(fit["field_oe"]) for fit in data["fits"]], [98, 21])
                self.assertTrue(any("a bad point in the sweep at 100 G (field 1): stage -60°" in line for line in h.logged))
                self.assertEqual(any("still a bad point after 2 scans again" in line for line in h.logged), always)
                self.assertTrue(any("field 1 of 2 again" in line for line in h.lines))
                summary = json.loads(next(path for path in self.auto_folder(h).iterdir() if path.suffix == ".json").read_text(encoding="utf-8"))
                self.assertEqual(summary["rescanned_fields_g"], [100.0, 100.0] if always else [100.0])

    def test_the_currents_of_the_2w_and_1w_scans_are_the_tabs_boxes(self):
        """User, 2026-12-22: "add 6221 current setting for 1w and 2w scan below the stage settings. default is 0.5mA for 1w and 1.5mA for 2w pls." """
        h = self.make_auto(maximum=-95.0)
        panel = h.panel
        before = [variable.get() for variable in panel._rte_auto_boxes()]
        panel.rte_auto_i1w.set("0")
        panel._rte_start_pressed()
        h.showerror.assert_called_once()
        self.assertIn("I_1ω must be a current above 0 mA", h.showerror.call_args[0][1])
        self.assertIsNone(panel.__dict__.get("rte_auto"))
        h.showerror.reset_mock()
        panel.rte_auto_i1w.set("80")
        panel._rte_start_pressed()
        h.showerror.assert_called_once()
        self.assertIn("I_1ω = 80 mA RMS is above the 6221 limit (74.2 mA RMS", h.showerror.call_args[0][1])
        self.assertIsNone(panel.__dict__.get("rte_auto"))
        h.showerror.reset_mock()
        panel.rte_auto_i2w.set("1.2")
        panel.rte_auto_i1w.set("0.3")
        self.press(h)
        h.showerror.assert_not_called()
        self.assertEqual([c["current_rms_ma"] for c in h.configured], [1.2, 1.2, 1.2, 0.3])
        self.assertTrue(any("1ω at 50 G, 0.3 mA RMS" in question for _title, question, _expected, _warning in h.asked))
        self.assertIn("3) 1ω 50 G, 0.3 mA: done", panel.rte_auto_line.get())
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], before, "the tab's own boxes as they were")

    def test_the_fit_follows_the_scans_and_is_saved_at_the_end(self):
        """A point of the two line plots after each field's sweep; R_PHE and the field-like line after the 1ω scan; the
        numbers in the result line and in AutoSHHV_fit_<date>_<time>.json beside the runs."""
        h = self.make_auto(maximum=-90.0, model=True)
        panel = h.panel
        self.assertEqual((panel.rte_auto_rahe.get(), panel.rte_auto_hk.get(), panel.rte_auto_ms.get(), panel.rte_auto_py.get(), panel.rte_auto_alpha0.get()), ("1.105", "7371", "1", "6", ""))
        panel.rte_auto_rahe.set("1.6083")       # the sample of this test
        panel.rte_auto_hk.set("7102")
        panel.rte_auto_alpha0.set("-90")        # the made-up sample's current direction: the fit's α = -stage - α0 is then the α' of its model (2ω maximum at stage -90°)
        seen = []
        real = panel._rte_auto_fit_fields

        def fit_fields(but_last=False):
            real(but_last)
            seen.append((panel.rte_auto["step"], but_last, len(panel.rte_auto_data["fits"])))
        panel._rte_auto_fit_fields = fit_fields
        with patch.object(app, "RTE_AUTO_LINE_MIN_FIELD_OE", 10.0):
            self.press(h)
            h.showerror.assert_not_called()
            self.assertEqual(seen, [(2, True, 1), (2, False, 2)], "the first field's point when the second field starts, both at the scan's end")
            data, t = panel.rte_auto_data, h.truth
            self.assertEqual([len(points) for points in data["v2w"].values()], [13, 13])
            self.assertEqual(len(data["v1w"]), 13)
            self.assertEqual({round(p[0]) for p in data["v1w"]}, {30 * n for n in range(13)}, "α' runs 0 to 360 with the maximum at 180")
            for fit in data["fits"]:
                self.assertAlmostEqual(fit["A"], t["rahe"] * (t["h_dl"] / 2.0) / (fit["field_oe"] + t["hk"]), delta=2e-7)
                self.assertAlmostEqual(fit["B"], t["rphe"] * t["h_fl"] / fit["field_oe"], delta=2e-7)
                self.assertAlmostEqual(fit["current_ma"], 1.5)
            self.assertAlmostEqual(data["rphe_ohm"], t["rphe"], places=7)
            lines = panel._rte_auto_lines()
            self.assertAlmostEqual(lines["H_DL_oe"], t["h_dl"], delta=0.05)
            self.assertAlmostEqual(lines["xi_DL"], app.rte_auto_xi_per_oe(1.0, 6.0, 1.5) * t["h_dl"], delta=0.02)
            self.assertAlmostEqual(app.rte_auto_xi_per_oe(1.0, 6.0, 1.5), 0.2430, places=3)      # μ0M_s 1 T, B23B SRO 14.1 nm
            self.assertAlmostEqual(lines["H_FL_plus_Oe_oe"], t["h_fl"], delta=0.002)
            self.assertRegex(panel.rte_auto_result.get(), r"^H_DL = -4\.0\d ± 0\.\d\d Oe, ξ_DL = -0\.9[67]\d ± 0\.\d{3}; H_FL \+ H_Oe = \+0\.300 ± 0\.\d{3} Oe; R_PHE = 50 mΩ$")
            saved = [path for path in self.auto_folder(h).iterdir() if path.suffix == ".json"]
            self.assertEqual(len([path for path in self.auto_folder(h).iterdir() if path.is_dir()]), 4, "the four runs beside the fit")
            self.assertEqual(len(saved), 1)
            self.assertRegex(saved[0].name, r"^AutoSHHV_fit_\d{8}_\d{6}\.json$")
            summary = json.loads(saved[0].read_text(encoding="utf-8"))
            self.assertAlmostEqual(summary["H_DL_oe"], lines["H_DL_oe"])
            self.assertEqual((summary["R_AHE_ohm"], summary["mu0Hk_oe"], summary["Py_mu0Ms_T"], summary["Py_thickness_nm"], len(summary["fields"])), (1.6083, 7102.0, 1.0, 6.0, 2))
            self.assertEqual(summary["alpha0_deg"], -90.0)
            self.assertEqual((summary["alpha0_warning"], panel.rte_auto_alpha0_said.get()), (None, ""))
            self.assertEqual(summary["alpha0_from"], "box")
            panel._rte_auto_fit_fields = real
            panel.rte_auto_alpha0.set("")       # empty: the pre-scan's
            panel._rte_auto_refit()
            self.assertEqual(panel._rte_auto_alpha0(), -90.0)
            self.assertIn("-90° (chosen from the pre-scan", panel.rte_auto_alpha0_said.get())
            panel.rte_auto_alpha0.set("0")      # another cross's: said in red, and α0 is left as typed
            panel._rte_auto_refit()
            self.assertEqual(panel.rte_auto_alpha0_said.get(), "CHECK Fit α0 = 0°: the pre-scan gives -90°, so probably -90°")
            self.assertEqual(panel.rte_auto_alpha0.get(), "0")
            panel.rte_auto_alpha0.set("-90")
            panel._rte_auto_refit()
            self.assertEqual(panel.rte_auto_alpha0_said.get(), "")
            self.assertIn("a = -(stage angle) - alpha0", summary["model"])
            # Half the magnetisation in its box: half the efficiency, the same H_DL; an unreadable box: H_DL without ξ_DL.
            panel.rte_auto_ms.set("0.5")
            self.assertAlmostEqual(panel._rte_auto_lines()["xi_DL"], lines["xi_DL"] / 2.0, delta=0.001)
            self.assertAlmostEqual(panel._rte_auto_lines()["H_DL_oe"], lines["H_DL_oe"])
            panel.rte_auto_ms.set("")
            panel._rte_auto_redraw()
            self.assertRegex(panel.rte_auto_result.get(), r"^H_DL = -4\.0\d ± 0\.\d\d Oe; H_FL")
            panel.rte_auto_ms.set("1")
            self.assertEqual({name: variable.get() for name, variable in panel.rte_auto_stack.items()}, dict(py_rho="70", source_nm="14.1", source_rho="250", width_um="10"))
            self.assertEqual(summary["Jc_inputs"]["width_um"], 10.0)
            panel.rte_auto_stack["width_um"].set("20")
            self.assertAlmostEqual(panel._rte_auto_lines()["xi_DL"], lines["xi_DL"] * 2.0, delta=0.002)
            panel.rte_auto_stack["width_um"].set("10")
            self.assertAlmostEqual(summary["maximum_stage_deg"], -90.0, places=3)
            # Another R_AHE in the box: the result follows at once (H_DL scales as 1/R_AHE).
            panel.rte_auto_rahe.set("3.2166")
            panel._rte_auto_redraw()
            self.assertAlmostEqual(panel._rte_auto_lines()["H_DL_oe"], lines["H_DL_oe"] / 2.0, delta=0.01)
            panel.rte_auto_rahe.set("abc")
            panel._rte_auto_redraw()
            self.assertNotIn("H_DL", panel.rte_auto_result.get())

    def test_stop_in_the_second_scan_ends_the_workflow(self):
        h = self.make_auto()
        panel = h.panel

        def stop():
            if panel.rte_auto and panel.rte_auto["step"] == 2:
                panel.stop_ppms_field_scan()        # the Stop button, while the worker is in a move
            else:
                h.move_hooks[-245.0] = stop      # the second scan's stops: -275°, -245°, ...
        h.move_hooks[-240.0] = stop
        self.press(h)
        runs = self.runs(h)
        self.assertEqual([events[-1]["outcome"] for _folder, events, _rows in runs], ["completed", "completed", "stopped"])
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(panel.rte_auto_line.get().endswith("|| ended: Stop, an OFF button or Stop stage was pressed in scan 3 of 4"), panel.rte_auto_line.get())
        self.assertEqual([variable.get() for variable in panel._rte_auto_boxes()], ["0", "-360", "100, 20", "1.5", "1+2+3"])
        self.assertFalse(panel.ppms_field_scan_running)

    def test_a_stop_pressed_while_a_scan_ends_is_not_swallowed(self):
        """Review, 2026-12-19: a Stop (or an OFF button, or Stop stage) pressed after the scan's last point, while the
        outputs are zeroed, leaves the scan "completed"; the next scan must not start."""
        for press in ("ppms_field_scan_stop_event", "rte_stage_stop_event"):
            with self.subTest(press=press):
                h = self.make_auto()
                panel, real = h.panel, h.kepco.force_output_off

                def off():
                    getattr(panel, press).set()
                    return real()
                h.kepco.force_output_off = off
                self.press(h)
                runs = self.runs(h)
                self.assertEqual([events[-1]["outcome"] for _folder, events, _rows in runs], ["completed"])
                self.assertIsNone(panel.rte_auto)
                self.assertIn("|| ended: Stop, an OFF button or Stop stage was pressed in scan 1 of 4", panel.rte_auto_line.get())

    def test_an_output_not_confirmed_at_zero_ends_the_workflow(self):
        h = self.make_auto()
        panel = h.panel
        panel._rte_zero_outputs_after_scan = lambda **_: setattr(panel, "rte_scan_outputs", {"6221": "zeroed", "kepco": "zero FAILED: boom"})
        self.press(h)
        self.assertEqual(len(self.runs(h)), 1)
        self.assertIsNone(panel.rte_auto)
        self.assertTrue(panel.rte_auto_line.get().endswith("|| ended: scan 1 of 4 completed, an output was not confirmed at zero"))

    def test_the_page_counts_as_busy_between_the_scans(self):
        h = self.make_auto()
        panel = h.panel
        panel.rte_auto = dict(step=1, saved=["0", "-360", "100, 20", "1.5", "1+2+3"], fields_count=2, launching=False)
        self.assertTrue(panel.rte_measurement_busy())
        self.assertFalse(panel.rte_set_measurement("PHE"), "no tab change between two scans of the workflow")
        panel.rte_auto = None
        self.assertFalse(panel.rte_measurement_busy())

    def test_a_pre_scan_without_a_cosine_ends_the_workflow_and_says_so(self):
        h = self.make_auto(amplitude=0.0)
        self.press(h)
        self.assertEqual(len(self.runs(h)), 1)
        self.assertEqual(len(h.said), 1)
        self.assertEqual(h.said[0][0], "Auto-SHHV")
        self.assertIn("no 2ω maximum from the pre-scan", h.said[0][1])
        self.assertIsNone(h.panel.rte_auto)

    def test_no_at_the_question_or_no_folder_starts_nothing(self):
        h = self.make_auto()
        h.askyesno.return_value = False
        self.press(h)
        self.assertEqual(list(Path(h.folder.name).iterdir()), [])
        self.assertIsNone(h.panel.__dict__.get("rte_auto"))
        h.askyesno.return_value = True
        with patch.object(app.filedialog, "askdirectory", return_value=""):
            self.press(h)
        self.assertEqual(list(Path(h.folder.name).iterdir()), [])
        self.assertEqual([entry for entry in h.log if entry[0] in ("stage", "kepco")], [])

    def test_a_scan_that_cannot_start_ends_the_workflow(self):
        h = self.make_auto()
        h.panel.rte_controllers["gauss"].connected = False
        self.press(h)
        self.assertEqual(h.showerror.call_count, 1)
        self.assertIn("Connect LS475", h.showerror.call_args.args[1])
        self.assertIsNone(h.panel.rte_auto)
        self.assertTrue(h.panel.rte_auto_line.get().endswith("|| ended: scan 1 of 4 was not started"))

    def test_sr830_1_must_be_measured_and_the_step_small_enough(self):
        h = self.make_auto()
        h.panel.ppms_simple_range[2].set("45")
        self.press(h)
        self.assertIn("at most 30°", h.showerror.call_args.args[1])
        h.panel.ppms_simple_range[2].set("30")
        h.panel.ppms_lockin_selection["830_a"].set(False)
        h.panel.ppms_lockin_selection["zurich"].set(True)
        h.panel.zurich_controller.mfli_connected = True
        self.press(h)
        self.assertIn("SR830-1", h.showerror.call_args.args[1])
        h.askyesno.assert_not_called()

    def test_on_another_tab_start_is_the_single_scan(self):
        h = self.make_auto()
        panel = h.panel
        ready = panel._rte_tab_snapshot()
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        panel._rte_tab_restore(ready)
        self.pump(h)                    # the tab's harmonics are applied on the worker
        panel.ppms_simple_range[1].set("-60")
        panel.ppms_transport_harmonic_a_var.set("2")
        panel._rte_start_pressed()
        self.pump(h)
        self.assertEqual(h.showerror.call_args_list, [])
        h.askstring.assert_called_once()
        runs = list(Path(h.folder.name).iterdir())
        self.assertEqual(len(runs), 1)
        with (runs[0] / f"{runs[0].name}.log").open(encoding="utf-8") as handle:
            self.assertNotIn("auto_shhv", json.loads(handle.readline()))

    def test_the_start_button_and_the_line_are_wired(self):
        source = inspect.getsource(app.RTEPanel).replace('"', "'")
        self.assertIn("text='Start scan', command=self._rte_start_pressed", source)
        self.assertIn("self._rte_auto_scan_ended(outcome, results)", source)
        self.assertIn("text='Start scan', width=11, command=self._rte_auto_button_pressed", source)
        self.assertIn("self._rte_auto_buttons(busy)", source)

    # ---- The tab's own control row (user, 2026-12-19: "delete the right settings whole module, only remain the individual stage
    # angle status show and set. put the Auto-SHHV on the right. the Scan module only remain a start scan button. where's the
    # status of workflow show???") ----
    def test_the_tab_shows_its_own_row_and_the_other_tabs_the_scan_and_settings_boxes(self):
        h = self.make_auto()
        panel = h.panel
        self.assertTrue(panel.rte_controls.grid_removed, "Scan and Settings boxes hidden on Auto-SHHV")
        self.assertFalse(panel.rte_auto_panel.grid_removed)
        self.assertEqual(panel.rte_auto_panel.grid_options["row"], 3)
        scan, right = (w for w in ete.Recorder.made if w.parent is panel.rte_auto_panel)
        self.assertEqual((scan.options.get("text"), scan.grid_options["column"], right.grid_options["column"]), ("Scan", 0, 1), "Auto-SHHV's boxes on the right")
        # Right of the Scan box: the Auto-SHHV box, no wider than its own boxes (user, 2026-12-19: "narrow the auto-SHHV"), and the
        # instruments' readings, which take the rest.
        side, readings = (w for w in ete.Recorder.made if w.parent is right)
        self.assertEqual((side.options.get("text"), side.grid_options["column"]), ("Auto-SHHV", 0))
        self.assertEqual((readings.options.get("text"), readings.grid_options["column"]), ("Instrument readings", 1))
        self.assertIs(side, panel.rte_auto_side)
        # The Scan box: the safety tick (Start needs it), one button, the status box.  No scan list, range, field list or Stop button.
        in_scan = [w for w in ete.Recorder.made if w.parent is scan]
        self.assertEqual([w.options.get("text") for w in in_scan], ["Safety confirmed: polarity, cooling, wiring, limits, sample; exclusive rack control", "Start scan", None, None, "Workflow status"],
                         "the tick, the one button, the bar, the line that says what happens now, the status box")
        self.assertIs(in_scan[2], panel.rte_auto_bar)
        self.assertIs(in_scan[3].options["textvariable"], panel.rte_auto_now)
        # The status box as MS-fourState's (user, 2026-12-19: "for the Workflow status, learn from MS-fourstate.py style"):
        # per step a title, a large bold value and a grey line; under them grey titles with their values.
        in_status = [w for w in ete.Recorder.made if w.parent is in_scan[4]]
        self.assertEqual([w.options.get("text") for w in in_status if w.options.get("text")], ["1  2ω pre-scan ×2", "2  2ω field sequence", "3  1ω scan"])
        self.assertEqual([w.options["font"] for w in panel.rte_auto_value_labels], [("TkDefaultFont", 15, "bold")] * 3)
        self.assertEqual([w.options.get("text") for w in ete.Recorder.made if w.parent is in_status[-1] and w.options.get("text")], ["Whole workflow:", "2ω maximum:", "Scan:"])
        self.assertIs(in_scan[0].options["variable"], panel.ppms_control_safety_var)
        self.assertIs(in_scan[1], panel.rte_auto_button)
        # The right box: the stage's angle and its three buttons (its line is in the readings), the eight boxes of the fit, the result.
        stage, boxes, result, warning = (w for w in ete.Recorder.made if w.parent is side)
        self.assertIs(warning.options["textvariable"], panel.rte_auto_alpha0_said)
        in_stage = [w for w in ete.Recorder.made if w.parent is stage]
        self.assertEqual([w.options.get("text") for w in in_stage if w.options.get("text")], ["Stage °", "Move stage", "Stop stage", "Go to 0°"])
        self.assertIs(in_stage[1].options["textvariable"], panel.rte_stage_target)
        self.assertEqual([w.options["command"] for w in in_stage[2:5]], [panel._rte_stage_move, panel._rte_stage_stop, panel._rte_stage_go_to_zero])
        self.assertEqual([w.options.get("text") for w in ete.Recorder.made if w.parent is boxes and w.options.get("text")],
                         ["I_2ω:", "mA", "I_1ω:", "mA", "R_AHE:", "Ω", "μ0H_k:", "Oe", "Py μ0M_s:", "T", "Py t:", "nm", "Py ρ:", "µΩ·cm", "SRO t:", "nm", "SRO ρ:", "µΩ·cm", "Bar width:", "µm", "Fit α0:", "°", "Sample:"],
                         'user, 2026-12-19: "put the unit on the right of input pls."')
        in_boxes = [w for w in ete.Recorder.made if w.parent is boxes]
        self.assertEqual([w.grid_options.get("column") for w in in_boxes[:6]], [0, 1, 2, 3, 4, 5], "name, box, unit")
        first = sorted((w.grid_options["column"], w.options.get("text") or "") for w in in_boxes if w.grid_options.get("row") == 0)
        self.assertEqual(first, [(0, "I_2ω:"), (1, ""), (2, "mA"), (3, "I_1ω:"), (4, ""), (5, "mA")], 'user, 2026-12-22: "add 6221 current setting for 1w and 2w scan below the stage settings"')
        self.assertEqual((panel.rte_auto_i2w.get(), panel.rte_auto_i1w.get()), ("1.5", "0.5"))
        third = sorted((w.grid_options["column"], w.options.get("text") or "") for w in in_boxes if w.grid_options.get("row") == 3)
        self.assertEqual(third, [(0, "Sample:"), (1, ""), (3, "Fit α0:"), (4, ""), (5, "°")], 'user, 2026-12-20: "no need to add the Cross, I+... inputs here"')
        self.assertIs(result.options["textvariable"], panel.rte_auto_result)
        self.assertFalse(any(w.parent is panel.rte_auto_plot_frame and "textvariable" in w.options for w in ete.Recorder.made), "no boxes left above the plots")
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        self.assertFalse(panel.rte_controls.grid_removed)
        self.assertTrue(panel.rte_auto_panel.grid_removed)
        self.pump(h)        # the tab change set SR830-1's harmonic: the page is busy until that is done
        self.assertTrue(panel.rte_set_measurement("Auto-SHHV"))
        self.assertTrue(panel.rte_controls.grid_removed)
        self.assertFalse(panel.rte_auto_panel.grid_removed)

    def test_a_tab_change_changes_the_plots_with_the_same_lock_in_settings_too(self):
        """User, 2026-12-22, with SHHV under Auto-SHHV's plots: "seems to have some UI bug in SHHV, fix it pls." """
        h = self.make_auto()
        panel = h.panel
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        self.pump(h)
        harmonics = [name for name in app.PPMS_SR830_HARMONIC_ATTRS.values()]
        for tab, auto in (("Auto-SHHV", True), ("SHHV", False), ("Auto-SHHV", True), ("SHHV", False)):
            before = [str(getattr(panel, name).get()) for name in harmonics]
            self.assertTrue(panel.rte_set_measurement(tab))
            self.pump(h)
            if tab == "Auto-SHHV":      # as the user's: both tabs with the same harmonics
                for name, value in zip(harmonics, before):
                    getattr(panel, name).set(value)
                panel.rte_auto_plot_frame.grid()
            self.assertEqual(panel.rte_auto_plot_frame.grid_removed, not auto, tab)
            shown = [frame for frame in panel.ppms_harmonic_plot_frames.values() if not frame.grid_removed]
            self.assertEqual(bool(shown), not auto, tab)

    def test_the_status_box_before_during_and_after(self):
        h = self.make_auto(maximum=-95.0)
        panel = h.panel

        def box():
            return dict(now=panel.rte_auto_now.get(), values=[v.get() for v in panel.rte_auto_value_vars], details=[v.get() for v in panel.rte_auto_detail_vars], whole=panel.rte_auto_whole.get(),
                        centre=panel.rte_auto_centre.get(), colours=[label.options.get("foreground") for label in panel.rte_auto_value_labels], bar=panel.rte_auto_bar.options.get("value"), button=panel.rte_auto_button.options["text"])
        colour = app.RTE_AUTO_STATE_COLOURS
        self.assertEqual(box(), dict(now="Connect, tick the safety box, then Start scan", values=["waiting"] * 3,
                                     details=["7000 G, 0° to -360°, then re-centred", "the field list, 360° about the maximum", "1000 G, 0.5 mA, 360° about the maximum"],     # the program's fields: written when the page was built
                                     whole="not started", centre="--", colours=[colour["waiting"]] * 3, bar=0, button="Start scan"))
        seen = []
        real_show = panel._rte_auto_show

        def show(*args, **kwargs):
            real_show(*args, **kwargs)
            seen.append(box())
        panel._rte_auto_show = show
        panel.ppms_control_safety_var.set(True)
        panel._update_ppms_control_ui()
        self.assertEqual((panel.rte_auto_button.options["text"], panel.rte_auto_button.options["state"]), ("Start scan", "normal"))
        panel.rte_auto_button.options["command"]()
        self.pump(h, until=lambda: panel.__dict__.get("rte_auto") is None and not panel.ppms_field_scan_running)
        self.pump(h)        # SR830-1 is put back on its box's harmonic: the page is busy until that is done
        self.assertEqual(len(self.runs(h)), 4)
        self.assertEqual(box(), dict(now="Finished: the four scans and the fit are saved", values=["done"] * 3,
                                     details=["scan 2 of 2: stage -275° to 85°", "2 field(s), stage -275° to 85°", "50 G, 0.5 mA, stage -275° to 85°"],
                                     whole="100 %", centre="stage -95°", colours=[colour["done"]] * 3, bar=100, button="Start scan"))
        self.assertEqual(panel.rte_auto_button.options["state"], "normal", "the one button is Start scan again")
        # While it ran: the one button read Stop, the running step showed its share and the field, the bar moved.
        self.assertTrue(all(entry["button"] == "Stop" for entry in seen[2:-1]), [entry["button"] for entry in seen])
        first = [entry for entry in seen if entry["now"].startswith("Step 1/3, 2ω pre-scan ×2, scan 1 of 2: ")]
        again = [entry for entry in seen if entry["now"].startswith("Step 1/3, 2ω pre-scan ×2, scan 2 of 2: ")]
        self.assertTrue(first and again, [entry["now"] for entry in seen])
        self.assertEqual((first[0]["values"][0], first[-1]["values"][0], again[-1]["values"][0]), ("0 %", "50 %", "100 %"), "the step's share runs over both scans")
        self.assertEqual((first[0]["details"][0], again[-1]["details"][0]), ("scan 1 of 2: 100 G, 0° to -360°", "scan 2 of 2: stage -275° to 85°"))
        self.assertTrue(all(entry["values"][1:] == ["waiting", "waiting"] for entry in first + again))
        half = [entry for entry in seen if entry["now"] == "Step 2/3, 2ω field sequence: 50 %, field 1 of 2"]
        self.assertTrue(half, [entry["now"] for entry in seen])
        self.assertEqual(half[0], dict(now="Step 2/3, 2ω field sequence: 50 %, field 1 of 2", values=["done", "50 %", "waiting"],
                                       details=["scan 2 of 2: stage -275° to 85°", "field 1 of 2, stage -275° to 85°", "50 G, 0.5 mA, stage -275° to 85°"],
                                       whole="60 %", centre="stage -95°", colours=[colour["done"], colour["running"], colour["waiting"]], bar=60, button="Stop"))
        self.assertTrue(all(len(detail) <= app.RTE_AUTO_DETAIL_CHARS for entry in seen for detail in entry["details"]), "the grey lines fit their labels")

    def test_the_one_button_stops_a_running_scan_and_the_workflow(self):
        h = self.make_auto()
        panel = h.panel
        pressed = []

        def stop():
            if panel.rte_auto and panel.rte_auto["step"] == 2:
                pressed.append(panel.rte_auto_button.options["text"])
                panel.rte_auto_button.options["command"]()
                pressed.append(panel.rte_auto_button.options["state"])
            else:
                h.move_hooks[-245.0] = stop      # the second scan's stops: -275°, -245°, ...
        h.move_hooks[-240.0] = stop
        self.press(h)
        self.assertEqual(pressed, ["Stop", "disabled"], "pressed once: it cannot be pressed twice")
        self.assertEqual([events[-1]["outcome"] for _folder, events, _rows in self.runs(h)], ["completed", "completed", "stopped"])
        self.assertIsNone(panel.rte_auto)
        self.assertEqual(panel.rte_auto_now.get(), "Workflow ended: Stop, an OFF button or Stop stage was pressed in scan 3 of 4")
        self.assertTrue(panel.rte_auto_whole.get().endswith(" %, ended"), panel.rte_auto_whole.get())
        self.assertEqual(panel.rte_auto_value_vars[0].get(), "done")
        self.assertEqual(panel.rte_auto_button.options["text"], "Start scan")

    def test_the_one_button_pressed_between_two_scans_ends_the_workflow(self):
        h = self.make_auto()
        panel = h.panel
        real_next, calls = panel._rte_auto_next, []

        def next_scan():
            calls.append(panel.rte_auto["step"])
            if panel.rte_auto["step"] == 1:
                self.assertFalse(panel.ppms_field_scan_running)
                self.assertEqual(panel.rte_auto_button.options["text"], "Stop")
                panel.rte_auto_button.options["command"]()
            real_next()
        panel._rte_auto_next = next_scan
        self.press(h)
        self.assertEqual(calls, [0, 1])
        self.assertEqual(len(self.runs(h)), 1, "the second scan was not started")
        self.assertIn("ended: Stop, an OFF button or Stop stage was pressed after scan 1", panel.rte_auto_now.get())
        self.assertIsNone(panel.rte_auto)
        self.assertEqual(panel.rte_auto_button.options["text"], "Start scan")

    def test_an_error_after_a_scan_ends_the_workflow(self):
        """Review, 2026-12-19: an error in the fit, the plots or the saving after a scan left the workflow set for good
        (tabs locked, the one button a dead Stop)."""
        h = self.make_auto()
        panel = h.panel

        def broken():
            if panel.rte_auto and panel.rte_auto.get("fit"):      # after the pre-scan, not at the start
                raise RuntimeError("no font")
        panel._rte_auto_redraw = broken
        self.press(h)
        self.assertIsNone(panel.rte_auto)
        self.assertEqual(len(self.runs(h)), 1)
        self.assertEqual(panel.rte_auto_now.get(), "Workflow ended: an error after scan 1 of 4 (no font); the scans run so far are saved")
        self.pump(h)
        self.assertEqual(panel.rte_auto_button.options["text"], "Start scan")

    def test_the_pre_scan_is_drawn_until_the_field_sequence_replaces_it(self):
        """User, 2026-12-19: "the 2w pre-scan's data can also be show in V2w vs alpha. when start 2, replace it with the new
        field-scan data."
        """
        h = self.make_auto(maximum=-95.0)
        panel = h.panel
        drawn = []
        shades = []

        def draw(canvas, series, x_label, y_label, *args, **options):
            if canvas in panel.rte_auto_canvases:       # not the page's other plots
                shades.append((panel.rte_auto_canvases.index(canvas), dict(options.get("series_colors") or {})))
                drawn.append((panel.rte_auto_canvases.index(canvas), {name: len(points) for name, points in series.items()}, x_label, options.get("angle_x_range"), {name: list(points) for name, points in series.items()}))
        panel._draw_nonlocal_series = draw
        self.press(h)
        first = [entry for entry in drawn if entry[0] == 0]
        pre = [entry for entry in first if "pre-scan" in entry[1] and entry[2] == "Stage angle (°), pre-scan at 100 G"]
        self.assertEqual([entry[1]["pre-scan"] for entry in pre][:13], list(range(1, 14)), "a point at a time")
        self.assertTrue(all(entry[3] == (-360.0, 0.0) for entry in pre))
        # The second pre-scan, over the range the first gave, takes the first one's place point by point.
        again = [entry for entry in first if "pre-scan" in entry[1] and entry not in pre]
        self.assertEqual([entry[1]["pre-scan"] for entry in again][:13], list(range(1, 14)))
        self.assertTrue(all(entry[2] == "Stage angle (°), second pre-scan at 100 G" for entry in again))
        self.assertEqual(tuple(round(v) for v in again[12][3]), (-275, 85))
        self.assertLess(first.index(pre[-1]), first.index(again[0]))
        self.assertEqual(len(panel.rte_auto_data["pre2"]), 13)
        stages, values = zip(*pre[12][4]["pre-scan"])
        self.assertEqual([round(stage) for stage in stages], [-30 * n for n in range(13)], "against the stage's own angle")
        self.assertAlmostEqual(max(values), 2e-7 + 1e-6 * math.cos(math.radians(-90 + 95)), places=9)       # SR830-1's Y, as the fit uses
        # From the field sequence's first point on: its sweeps, against the stage angle, and no pre-scan.
        after = first[max(index for index, entry in enumerate(first) if "pre-scan" in entry[1]) + 1:]
        self.assertTrue(after and all("pre-scan" not in entry[1] and entry[2] == "Stage angle (°)" and tuple(round(v) for v in entry[3]) == (-275, 85) for entry in after))
        stages = [x for points in after[-1][4].values() for x, _y in points]
        self.assertEqual((round(min(stages)), round(max(stages))), (-275, 85), "the raw angles")
        self.assertEqual(sum(after[0][1].values()), 1)
        self.assertTrue(all(entry[0] != 1 or "pre-scan" not in entry[1] for entry in drawn), "the 1ω plot never shows it")
        self.assertEqual(len(panel.rte_auto_data["pre"]), 13)
        # The decks' field colours (user, 2026-12-19, with the deck's figure: "you can use the colour series like this plot in the
        # program. also add the colourbar."), one per field; the pre-scan and the 1ω scan in SR830-1's colour.
        base = app.PPMS_METER_COLORS["830_a"]
        last = [colours for plot, colours in shades if plot == 0][-1]
        self.assertEqual(sorted(last.values()), sorted(app.rte_auto_field_colors([f for f in {round(sum(p[3] for p in points) / len(points), -2) for points in panel.rte_auto_data["v2w"].values()}]).values()))
        self.assertEqual(len(set(last.values())), 2)
        self.assertEqual([colours for plot, colours in shades if plot == 0 and colours][0], {"pre-scan": base})
        self.assertEqual([colours for plot, colours in shades if plot == 1][-1], {"1ω": base})
        self.assertNotIn("RTE_AUTO_FIELD_COLORS", inspect.getsource(app))

    def test_the_instrument_readings(self):
        """User, 2026-12-19: "change the module of Instrument commands to Instruments readings:  LS643 current & temp, LS475
        field, 6221 output current ,Stage angle, SR830 range & lock status. delete these status in other positions pls. to
        AutoSHHV & all other modules in transport-RT."  One box right of the Auto-SHHV box, and a strip under the tab bar
        on the other tabs, both showing the lines the page already keeps."""
        h = self.make_auto()
        panel = h.panel
        keys = ["magnet", "temperature", "field", "current", "stage", *app.PPMS_SR830_KEYS]
        self.assertEqual([key for key, _variable in panel._rte_readings_variables()], keys)
        lines = dict(panel._rte_readings_variables())
        self.assertIs(lines["magnet"], panel.rte_drive_live)
        self.assertIs(lines["temperature"], panel.rte_magnet_temperature)
        self.assertIs(lines["field"], panel.rte_field_live)
        self.assertIs(lines["current"], panel.ppms_current_live_var)
        self.assertIs(lines["stage"], panel.rte_stage_live.variable)
        (in_tab, in_tab_labels), (strip, strip_labels) = panel.rte_readings_boxes
        self.assertEqual(in_tab.options["text"], "Instrument readings")
        self.assertNotIn("text", strip.options, "the strip: no titled box (its height is the plots'); the title is its first cell")
        self.assertEqual([(w.options["text"], w.grid_options["row"], w.grid_options["column"]) for w in ete.Recorder.made if w.parent is strip and "text" in w.options], [("Instrument readings", 0, 0)])
        self.assertIs(in_tab.parent.parent, panel.rte_auto_panel)
        self.assertIs(strip, panel.rte_readings_strip)
        self.assertEqual((strip.parent, strip.grid_options["row"]), (panel.rte_page_frame, 1), "under the tab bar, above the Scan and Settings boxes")
        # In the tab's box every line has its own row (user, 2026-12-20: "make SR830-1 a single row, SR830-2 also", "make LS475 and
        # stage also individual row pls."), the supply's current and temperature one ("one row pls."); the strip stays two rows of four.
        for labels, wanted in ((in_tab_labels, [(0, 0, 1), (0, 1, 1)] + [(n, 0, 2) for n in range(1, len(keys) - 1)]), (strip_labels, [(*divmod(index, 4), 1) for index in range(1, 1 + len(keys))])):
            self.assertEqual(list(labels), keys)
            self.assertEqual([tuple(labels[key].grid_options[name] for name in ("row", "column", "columnspan")) for key in keys], wanted)
            self.assertEqual([labels[key].options["textvariable"] for key in keys], [lines[key] for key in keys])
        # The strip on the other tabs only; the box in the Auto-SHHV row with it.
        self.assertTrue(strip.grid_removed)
        self.pump(h)
        self.assertTrue(panel.rte_set_measurement("SHHV"))
        self.assertFalse(strip.grid_removed)
        self.pump(h)
        self.assertTrue(panel.rte_set_measurement("Auto-SHHV"))
        self.assertTrue(strip.grid_removed)
        # The lock-in's line: its range and what its reference lamp says.
        self.assertEqual(app.rte_lockin_reading_text("SR830-1", "Autorange ON", None), "SR830-1: Autorange ON, ref --")
        key = app.PPMS_SR830_KEYS[0]
        label = app.PPMS_SR830_LABELS[key]
        for arguments, said in (((True,), "locked"), ((False,), "NOT locked"), ((True, True), "OVERLOAD")):
            panel._set_connection_indicator("ppms_ref_" + key, arguments[0], fault=len(arguments) > 1)
            self.assertEqual(lines[key].get(), f"{label}: {panel.ppms_sr830_range_vars[key].get()}, ref {said}")
        # The serial number while connected (user, 2026-12-20: "can you add the serials number of SR830 in its status?").
        idn = "Stanford_Research_Systems,SR830,s/n41403,ver1.07"
        self.assertEqual(app.rte_lockin_reading_text("SR830-1", "Autorange 2 uV", "locked", idn), "SR830-1: Autorange 2 uV, ref locked, s/n 41403")
        self.assertEqual(app.rte_lockin_reading_text("SR830-1", "Autorange ON", None, "Stanford_Research_Systems,SR830"), "SR830-1: Autorange ON, ref --")
        controller = panel.ppms_instrument_controllers[key]
        with patch.object(controller, "identity", idn, create=True):
            panel._set_connection_indicator("ppms_" + key, True)
            self.assertTrue(lines[key].get().endswith("ref OVERLOAD, s/n 41403"))
        with patch.object(controller, "identity", "", create=True):
            panel._set_connection_indicator("ppms_" + key, False)
            self.assertNotIn("s/n", lines[key].get())
        panel._set_connection_indicator("rte_gauss", True)      # another lamp: no line changes
        self.assertTrue(lines[key].get().endswith("ref OVERLOAD"))
        # No commands console any more, and nothing notes the instruments' commands.
        source = inspect.getsource(app)
        for gone in ("INSTRUMENT_TRACE", "InstrumentTrace", "_rte_auto_console", "Instrument commands"):
            self.assertNotIn(gone, source)
        self.assertIn("self._rte_readings_take_over()", source)
        # The count of connected instruments takes the lamps above the tabs (user: "the light of instruments connected seems not correct").
        pages = inspect.getsource(app.ConnectionOverview.pages)
        self.assertIn('pages.setdefault("Instruments", []).append(', pages)
        self.assertEqual(app.connection_overview_text({"PHE": [], "Instruments": ["on", "off", "off"]})[1], "1 of 3 instruments connected")

    def test_subscripts(self):
        # User, 2026-12-19: "for the GUI show, can you make a real Subscript for V_2w, V_w, etc? for the button two y-axis label,
        # simple use A(10^-3), B(10^-3) pls."
        self.assertEqual(app.rte_subscript_parts("V_2ω (SR830-1 Y) vs α"), [("V", False), ("2ω", True), (" (SR830-1 Y) vs α", False)])
        self.assertEqual(app.rte_subscript_parts("1/(μ0H_k + μ0H) (1/T)"), [("1/(μ", False), ("0", True), ("H", False), ("k", True), (" + μ", False), ("0", True), ("H) (1/T)", False)])
        self.assertEqual(app.rte_subscript_parts("R_2ω(DL+ANE) / R_AHE"), [("R", False), ("2ω", True), ("(DL+ANE) / R", False), ("AHE", True)])
        self.assertEqual(app.rte_subscript_parts("H_FL + H_Oe = 0.300 Oe"), [("H", False), ("FL", True), (" + H", False), ("Oe", True), (" = 0.300 Oe", False)])
        self.assertEqual(app.rte_subscript_parts("Bar width µm:"), [("Bar width µm:", False)])
        for title in app.RTE_AUTO_PLOT_TITLES:
            self.assertTrue(any(lowered for _piece, lowered in app.rte_subscript_parts(title)), title)
        from unittest.mock import Mock
        canvas = Mock()     # a stand-in: one plain text, as written
        app.rte_draw_subscript_text(canvas, 5, 6, "H_DL = 1 Oe", anchor="w", fill="red")
        canvas.create_text.assert_called_once_with(5, 6, text="H_DL = 1 Oe", anchor="w", fill="red")
        source = inspect.getsource(app.RTEPanel).replace('"', "'")
        self.assertIn("'A (10⁻³)'", source)
        self.assertIn("'1/μ0H (1/T)', 'B (10⁻³)',", source)
        self.assertNotIn("B (µΩ)", source, 'user, 2026-12-19, with the label "B (µΩ)": "this also to 10^-3"')
        self.assertIn("labelwidget=rte_subscript_label(box, title, 'TLabelframe.Label', level=True)", source)

    def test_the_damping_like_plot_has_a_fixed_y_range(self):
        """User, 2026-12-19, with the plot spanning 0.006 and its points scattered over all of it: "y-range fix at 0.05 pls
        for damping-like"."""
        self.assertEqual((app.RTE_AUTO_DL_Y_SPAN, app.RTE_AUTO_DL_Y_TICK), (0.05, 0.01))
        low, high, ticks, tick = app.rte_auto_fixed_y(-0.0932, -0.0885, 0.05, 0.01)      # the figure's points
        self.assertEqual((low, high, ticks, tick), (-0.12, -0.07, [-0.12, -0.11, -0.1, -0.09, -0.08, -0.07], 0.01))
        self.assertAlmostEqual(high - low, 0.05)
        for a, b in ((0.0, 0.0), (0.001, 0.049), (-0.05, 0.0), (0.2204, 0.2301), (-3.004, -2.9551), (1e-9, 0.05)):
            low, high, ticks, tick = app.rte_auto_fixed_y(a, b, 0.05, 0.01)
            self.assertAlmostEqual(high - low, 0.05, places=9, msg=(a, b))
            self.assertTrue(low <= a + 1e-12 and b <= high + 1e-12, (a, b, low, high))
            self.assertIn(len(ticks), (5, 6), (a, b))
            self.assertTrue(all(low - 1e-12 <= value <= high + 1e-12 for value in ticks))
        self.assertIsNone(app.rte_auto_fixed_y(0.0, 0.0501, 0.05, 0.01), "wider data: the axis follows them")
        self.assertIsNone(app.rte_auto_fixed_y(float("nan"), 1.0, 0.05, 0.01))
        source = inspect.getsource(app.RTEPanel).replace('"', "'")
        self.assertEqual(source.count("y_span=RTE_AUTO_DL_Y_SPAN, y_tick=RTE_AUTO_DL_Y_TICK"), 1, "the damping-like plot only")
        from unittest.mock import Mock
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 500, 300
        app.rte_auto_draw_line_plot(canvas, [(0.7, -0.0905, True), (0.9, -0.0885, True), (0.83, -0.0932, True)], (0.0015, -0.0924), "x", "y", "", Mock(), y_span=0.05, y_tick=0.01)
        labels = [call.kwargs.get("text") for call in canvas.create_text.call_args_list if call.kwargs.get("anchor") == "e" and call.args[0] < 86]
        self.assertEqual(labels, [app.format_nice_tick(value, 0.01) for value in (-0.12, -0.11, -0.1, -0.09, -0.08, -0.07)])

    def test_the_field_sweeps_give_the_maximum_again(self):
        """User, 2026-12-19, with sweeps whose maximum sat near 200° of α': "seems also has a little shift, you can fit for
        the 2w maximum angle. not restrict to multiples of 5-degree."
        """
        def sweep(shift, field, amplitude=2e-7, a=-1.0, b=0.3, c=0.1, d=0.2):
            points = []
            for alpha in range(0, 361, 5):
                t = math.radians(alpha - shift)
                points.append((float(alpha), 1.5e-6 + amplitude * (a * math.cos(t) + b * (2 * math.cos(t) ** 3 - math.cos(t)) + c * math.cos(2 * t) + d * math.sin(2 * t)), 1.5, field))
            return points
        self.assertEqual(app.rte_auto_shift([]), 0.0)
        # User, 2026-12-19: "make sure 2w maximum is located at 180 degree in the new alpha'": the highest field's sweep
        # decides alone, by its cosine; a sin 2α' part in it does not move the axis (and so A and B stay what they are).
        for made in (0.0, 17.3, -12.0, 30.0):
            for d in (0.0, 0.2, -0.3):
                self.assertAlmostEqual(app.rte_auto_shift([sweep(made, 7000.0, d=d), sweep(made + 9.0, 3000.0, 9e-7)]), made, delta=0.4, msg=(made, d))
        self.assertAlmostEqual(app.rte_auto_shift([sweep(17.3, 7000.0, d=0.0), sweep(5.0, 3000.0, 4e-7, d=0.0)]), 17.3, delta=0.2, msg="the highest field's sweep, not the largest")
        self.assertAlmostEqual(app.rte_auto_shift([sweep(60.0, 500.0, 9e-7, d=0.0), sweep(-12.0, 7000.0, d=0.0)]), -12.0, delta=0.2)
        self.assertEqual(app.rte_auto_shift([sweep(20.0, 500.0, d=0.0)]), 0.0, "sweeps under 995 Oe give none")
        self.assertAlmostEqual(app.rte_auto_shift([sweep(20.0, 7000.0)[:30], sweep(9.0, 5000.0, d=0.0)]), 9.0, delta=0.2, msg="a part of a sweep gives none: the next field down")
        self.assertEqual(app.rte_auto_shift([sweep(60.0, 7000.0, d=0.0)]), 0.0, "more than 45° away: the pre-scan's maximum is kept")
        self.assertEqual(str(app.rte_auto_range(-0.04, 5.0)[2]), "0.0")
        # The fit of a shifted sweep finds the terms it was made with, once the shift is taken out.
        shifted = sweep(17.3, 7000.0, d=0.0)
        found = app.rte_auto_field_fit([p[0] - app.rte_auto_shift([shifted]) for p in shifted], [p[1] / (p[2] * 1e-3) for p in shifted])
        for key, value in (("A", -1.0), ("B", 0.3), ("C", 0.1), ("D", 0.0)):
            self.assertAlmostEqual(found[key], value * 2e-7 / 1.5e-3, delta=3e-7, msg=key)
        source = inspect.getsource(app.RTEPanel).replace('"', "'")
        self.assertIn("rte_auto_field_fit([rte_auto_fit_alpha(p[4], alpha0) for p in points]", source)       # since 2026-12-20 the decks' angle, α = -stage - α0
        self.assertIn("alphas = [rte_auto_fit_alpha(p[4], self._rte_auto_alpha0()) for p in data['v1w']]", source)
        # The plots: the stage's own angle (user, 2026-12-20: "for the x-axis, all use raw stage angle in the program").
        self.assertIn("series[name], colors[name] = [(p[4], p[1]) for p in points]", source)
        self.assertFalse(hasattr(app, "rte_auto_wrapped"))

    def test_the_fields_have_the_decks_colours_and_a_colour_bar(self):
        """User, 2026-12-19, with the deck's figure (1 kOe dark blue ... 7 kOe dark red and its bar): "you can use the colour
        series like this plot in the program. also add the colourbar."  The decks: turbo(0.08 + 0.84 k / (n - 1))."""
        self.assertEqual((app.rte_auto_turbo(0.0), app.rte_auto_turbo(1.0), app.rte_auto_turbo(0.5), app.rte_auto_turbo(-1), app.rte_auto_turbo(2)), ("#30123b", "#7a0403", "#a4fc3c", "#30123b", "#7a0403"))
        self.assertEqual((app.rte_auto_turbo(3 / 32), app.rte_auto_turbo(2.5 / 32)), ("#4456c7", "#424bb4"), "the table's colours, and half-way between two")
        colours = app.rte_auto_field_colors([7000.2, 999.0, 1004.0, 3300.0])
        self.assertEqual(list(colours), [1000.0, 3300.0, 7000.0])
        self.assertEqual((colours[1000.0], colours[7000.0]), (app.rte_auto_turbo(0.08), app.rte_auto_turbo(0.92)))
        self.assertEqual(app.rte_auto_field_colors([5000.0]), {5000.0: app.rte_auto_turbo(0.08)})
        from unittest.mock import Mock
        canvas = Mock()
        canvas.winfo_height.return_value = 300
        app.rte_auto_draw_colorbar(canvas, colours)
        fills = [call.kwargs.get("fill") for call in canvas.create_rectangle.call_args_list if call.kwargs.get("fill")]
        tops = [call.args[1] for call in canvas.create_rectangle.call_args_list if call.kwargs.get("fill")]
        self.assertEqual(fills, list(colours.values()))
        self.assertTrue(tops[0] > tops[1] > tops[2], "the highest field on top")
        self.assertEqual([call.kwargs["text"] for call in canvas.create_text.call_args_list], ["1", "3.3", "7", "H (kOe)"])
        canvas = Mock()
        canvas.winfo_height.return_value = 300
        app.rte_auto_draw_colorbar(canvas, {})
        canvas.create_rectangle.assert_not_called()
        app.rte_auto_draw_colorbar(object(), colours)       # a stand-in: nothing
        canvas = Mock()
        canvas.winfo_width.return_value, canvas.winfo_height.return_value = 500, 300
        app.rte_auto_draw_line_plot(canvas, [(1.0, 2.0, True, "#123456"), (2.0, 4.0, False, "#654321"), (3.0, 5.0, True)], None, "x", "y", "", Mock())
        self.assertEqual([(call.kwargs["fill"], call.kwargs["outline"]) for call in canvas.create_oval.call_args_list], [("#123456", "#123456"), ("white", "#654321"), ("#1976a3", "#1976a3")])

    def test_the_supply_stays_at_the_field_between_the_pre_scan_and_the_field_sequence(self):
        """User, 2026-12-19, with the status box (step 1 done, step 2 at 0 %): "from step 1 to step 2, no need to zero the
        field. because they're all 7000Oe setting."  Only the Lake Shore supply (a scan refuses to start on a KEPCO that
        is on), only after a pre-scan that ran to its end, and every other end of the workflow ramps it to zero."""
        from unittest.mock import Mock
        h = self.make_auto()
        panel = h.panel
        real_supply = panel._rte_supply()

        class Supply:
            lakeshore, connected, controller, label, name = True, True, object(), "LS643", "LS643"
            zero = Mock()
        panel._rte_supply = lambda: Supply
        panel._rte_zero_6221_after_scan = lambda: None
        self.assertEqual(panel._rte_zero_outputs_after_scan(hold_field=True), {"6221": "zeroed", "kepco": app.RTE_AUTO_FIELD_HELD})
        Supply.zero.assert_not_called()
        self.assertEqual(panel._rte_zero_outputs_after_scan(), {"6221": "zeroed", "kepco": "zeroed"})
        Supply.zero.assert_called_once()
        Supply.lakeshore = False                    # a KEPCO is zeroed whatever is asked
        self.assertEqual(panel._rte_zero_outputs_after_scan(hold_field=True)["kepco"], "zeroed")
        self.assertEqual(Supply.zero.call_count, 2)
        Supply.lakeshore, Supply.connected = True, False
        self.assertEqual(panel._rte_zero_outputs_after_scan(hold_field=True)["kepco"], "not connected")
        panel._rte_supply = lambda: real_supply
        self.pump(h)
        # When it is asked for: the pre-scan of a workflow whose field list starts at the pre-scan's field, nothing pressed.
        self.assertFalse(panel._rte_auto_hold_field())
        for auto, pressed, expected in ((dict(step=1, hold_field=True), False, True), (dict(step=1, hold_field=False), False, False), (dict(step=2, hold_field=True), False, False),
                                        (dict(step=3, hold_field=True), False, False), (dict(step=1, hold_field=True), True, False),
                                        # User, 2026-12-19: "from step 2 to 3, the field can maintain at 1000Oe. no need to set it back to zero."
                                        # After the first pre-scan the second is at the same field, whatever the list.
                                        (dict(step=1, hold_field=False, **{"pass": 1}), False, True), (dict(step=1, hold_field=False, **{"pass": 2}), False, False),
                                        (dict(step=1, hold_field=True, **{"pass": 2}), False, True), (dict(step=1, hold_field=False, **{"pass": 1}), True, False),
                                        (dict(step=2, hold_field_1w=True), False, True), (dict(step=2, hold_field_1w=False, hold_field=True), False, False), (dict(step=1, hold_field_1w=True), False, False),
                                        (dict(step=3, hold_field_1w=True, hold_field=True), False, False), (dict(step=2, hold_field_1w=True), True, False)):
            panel.rte_auto = auto
            panel.ppms_field_scan_stop_event.set() if pressed else panel.ppms_field_scan_stop_event.clear()
            self.assertEqual(panel._rte_auto_hold_field(), expected, (auto, pressed))
        panel.ppms_field_scan_stop_event.clear()
        panel.rte_auto = None
        source = inspect.getsource(app.RTEPanel._rte_harmonic_scan_worker)
        self.assertLess(source.index("clean = False"), source.index("try:"))
        self.assertLess(source.index("_rte_harmonic_passes_worker("), source.index("clean = True"))
        self.assertLess(source.index("clean = True"), source.index("finally:"), "a scan that raised or was stopped is zeroed as ever")
        self.assertIn("hold_field=clean and self._rte_auto_hold_field()", source)
        # The start: asked for only where the list's first field is the pre-scan's (here 100 G: "100, 20").
        seen = {}
        real_next = panel._rte_auto_next
        panel._rte_auto_next = lambda: (seen.update(panel.rte_auto), panel._rte_auto_end("ended: test"))
        panel._rte_zero = Mock()
        self.press(h)
        self.assertEqual((seen["hold_field"], seen["field_held"]), (True, False))
        panel.rte_outer_ranges[app.RTE_AUTO_SCAN][0].set("20, 100")
        self.press(h)
        self.assertFalse(seen["hold_field_1w"], "the list ends at 100 G, the 1ω scan is at another field")
        panel.rte_outer_ranges[app.RTE_AUTO_SCAN][0].set(f"20, {app.RTE_AUTO_1W_FIELD_G}")
        self.press(h)
        self.assertEqual((seen["hold_field"], seen["hold_field_1w"]), (False, True), "the list ends at the 1ω scan's field: held from step 2 to 3")
        panel.rte_outer_ranges[app.RTE_AUTO_SCAN][0].set("20, 100")
        self.press(h)
        self.assertFalse(seen["hold_field"])
        panel._rte_zero.assert_not_called()
        panel._rte_auto_next = real_next
        # A held supply and a workflow that ends there (stop pressed, no maximum, a failed 6221): ramped to zero.
        held = {"6221": "zeroed", "kepco": app.RTE_AUTO_FIELD_HELD}
        for results, rows, pressed, said in ((held, [], False, "no 2ω maximum"), (held, [], True, "was pressed"), (dict(held, **{"6221": "zero FAILED: x"}), [], False, "not confirmed at zero")):
            panel._rte_zero.reset_mock()
            panel.rte_auto = dict(step=1, hold_field=True, field_held=False, saved=[variable.get() for variable in panel._rte_auto_boxes()], step_deg=30.0, fields_count=2, folder="")
            panel.ppms_field_scan_rows = rows
            panel.ppms_field_scan_stop_event.set() if pressed else panel.ppms_field_scan_stop_event.clear()
            with patch.object(panel, "_rte_dialog"):
                panel._rte_auto_scan_ended("completed", results)
            self.assertIsNone(panel.rte_auto)
            self.assertIn(said, panel.rte_auto_line.get())
            panel._rte_zero.assert_called_once()
        panel.ppms_field_scan_stop_event.clear()
        # ... and one that was zeroed, or whose next scan has started, is not.
        for auto, results in ((dict(step=1), {"6221": "zeroed", "kepco": "zeroed"}),):
            panel._rte_zero.reset_mock()
            panel.rte_auto = dict(auto, hold_field=True, field_held=False, saved=[variable.get() for variable in panel._rte_auto_boxes()], step_deg=30.0, fields_count=2, folder="")
            panel.ppms_field_scan_rows = []
            with patch.object(panel, "_rte_dialog"):
                panel._rte_auto_scan_ended("completed", results)
            panel._rte_zero.assert_not_called()
        panel.rte_auto = dict(step=2, field_held=True, saved=[variable.get() for variable in panel._rte_auto_boxes()])
        panel.ppms_field_scan_running = True
        panel._rte_auto_watch(2)
        self.assertFalse(panel.rte_auto["field_held"], "the running scan has the supply")
        panel.ppms_field_scan_running = False
        panel._rte_auto_end("ended: test")
        panel._rte_zero.assert_not_called()
        # Review, 2026-12-19: a start that is refused shows a box that waits for OK, and a question about the stage waits for
        # an answer: the held supply is zeroed before either, once.
        source = inspect.getsource(app.RTEPanel.start_ppms_field_scan)
        self.assertIn("self._rte_auto_zero_held()\n            messagebox.showerror(", source)
        panel.rte_auto = dict(step=2, field_held=True, saved=[variable.get() for variable in panel._rte_auto_boxes()])
        panel.rte_stage_prompt_open = True
        with patch.object(panel.root, "after"):
            panel._rte_auto_watch(2)
            panel._rte_auto_watch(2)
        panel._rte_zero.assert_called_once()
        panel.rte_stage_prompt_open = False
        panel.rte_auto = None
        panel._rte_auto_zero_held()
        panel._rte_zero.assert_called_once()
        # ... and the status and the run log do not call the held supply a failed zero.
        self.assertEqual(app.rte_outputs_text({"6221": "zeroed", "kepco": app.RTE_AUTO_FIELD_HELD}, check=False, supply="LS643"), "6221 zeroed; LS643 held at the field for the next scan")
        self.assertIn("6221 zero FAILED", app.rte_outputs_text({"6221": "zero FAILED: x", "kepco": app.RTE_AUTO_FIELD_HELD}, check=False, supply="LS643"))
        self.assertEqual(app.rte_outputs_text({"6221": "zeroed", "kepco": "zeroed"}, check=False, supply="LS643"), "LS643 and 6221 zeroed")

    def test_the_status_values(self):
        said = app.rte_auto_status(2, (-270.0, 90.0, -90.0), 9, 0.25, 3)
        self.assertEqual(said["states"], ("done", "running", "waiting"))
        self.assertEqual(said["values"], ("done", "25 %", "waiting"))
        self.assertEqual(said["details"][:2], ("scan 2 of 2: stage -270° to 90°", "field 3 of 9, stage -270° to 90°"))
        self.assertEqual(said["now"], "Step 2/3, 2ω field sequence: 25 %, field 3 of 9")
        self.assertAlmostEqual(said["whole"], (2 + 9 * 0.25) / 12)
        self.assertEqual((said["whole_text"], said["centre"]), ("35 %", "stage -90°"))
        again = app.rte_auto_status(1, (-270.0, 90.0, -90.0), 9, 0.5, None, 2)
        self.assertEqual((again["now"], again["values"][0], again["details"][0]), ("Step 1/3, 2ω pre-scan ×2, scan 2 of 2: 75 %", "75 %", "scan 2 of 2: stage -270° to 90°"))
        self.assertEqual(app.rte_auto_status(1, None, 9, 0.5)["now"], "Step 1/3, 2ω pre-scan ×2, scan 1 of 2: 25 %")
        before, after = app.rte_auto_status(0, None, 0), app.rte_auto_status(4, (-270.0, 90.0, -90.0), 9)
        self.assertEqual((before["states"], before["whole"], before["whole_text"], before["now"]), (("waiting",) * 3, 0.0, "not started", app.RTE_AUTO_START_TEXT))
        self.assertEqual((after["states"], after["whole"], after["whole_text"]), (("done",) * 3, 1.0, "100 %"))
        for detail in [*app.rte_auto_status(2, (-185.0, 175.0, -5.0), 9, 0.5, 9)["details"], *app.rte_auto_status(1, None, 9)["details"], app.rte_auto_status(1, (-185.0, 175.0, -5.0), 9, 0.5, None, 2)["details"][0]]:
            self.assertLessEqual(len(detail), app.RTE_AUTO_DETAIL_CHARS, detail)


# The harness's own tests are not run a second time from this module.
def load_tests(loader, _tests, _pattern):
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(TheMaximum))
    suite.addTests(loader.loadTestsFromTestCase(TheFit))
    for name in loader.getTestCaseNames(TheWorkflow):
        if name in TheWorkflow.__dict__:
            suite.addTest(TheWorkflow(name))
    return suite


if __name__ == "__main__":
    unittest.main()
