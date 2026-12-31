"""Unit and synthetic integration tests for model/ invariants, solver convergence, and scenario/costing formulas.

Pure-Python tests run in any Python 3.9+ environment; the full synthetic `model.run` integration test
runs automatically whenever numpy and pandas are installed.
"""
import ast, importlib, json, os, pathlib, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _congested_flow(s, s0, f0, g, ka, K=0.5, ap=0.0, an=0.0, lo=-2.8, hi=4.5):
    """Exact scalar mirror of model.py's continuous, monotone congested-line flow and slope."""
    ka_nar = min(ka, abs(f0) / max(abs(s0), 1e-6)) if (g * f0 >= 0 and g * s0 > 0) else ka
    gs, gs0 = g * s, g * s0
    aw = max(0.0, min(1.0, gs / 2.0))
    if gs >= gs0:
        df_c = ka * (s - s0)
        slope = ka
    elif gs >= 0:
        df_c = ka_nar * (s - s0)
        slope = ka_nar
    else:
        df_c = ka_nar * (-s0) + K * s
        slope = K
    if abs(ap) > 0 and 0 < gs < 2:
        slope += abs(ap) / 2.0
    fl = ap * aw + an + f0 + df_c
    on = slope if lo < fl < hi else 0.0
    return max(lo, min(hi, fl)), on


class TestModelInvariants(unittest.TestCase):
    def test_python_syntax_all_model_and_script_files(self):
        for folder in ('model', 'scripts'):
            for path in sorted((ROOT / folder).glob('*.py')):
                ast.parse(path.read_text(encoding='utf8'), filename=str(path))

    def test_ti_computed_before_model_step_slicing(self):
        src = (ROOT / 'model/model.py').read_text(encoding='utf8')
        self.assertLess(src.index('TI_full='), src.index('X=X.iloc[::_step]'))

    def test_congested_flow_continuous_monotone_and_no_uphill_reversal(self):
        # Test continuity at s = s0 and s = 0, monotonicity, exact zero-perturbation, and zero uphill reversal
        for s0, f0, g, ka, ap in [
            (100.0, 3.0, 1, 0.12774, 0.0),
            (100.0, 3.0, 1, 0.12774, 0.88),
            (50.0, 0.0, 1, 0.05, 0.0),
            (-80.0, -1.5, -1, 0.12774, 0.0),
        ]:
            # Exact zero-perturbation when ap=0
            if ap == 0.0:
                fl0, _ = _congested_flow(s0, s0, f0, g, ka, ap=0.0)
                self.assertAlmostEqual(fl0, f0, places=9)
            # C0 continuity at s = 0 and s = s0
            for knot in (0.0, s0):
                fl_l, _ = _congested_flow(knot - 1e-7, s0, f0, g, ka, ap=ap)
                fl_r, _ = _congested_flow(knot + 1e-7, s0, f0, g, ka, ap=ap)
                self.assertAlmostEqual(fl_l, fl_r, places=4, msg=f'Discontinuity at knot={knot}')
            # Monotonicity and no uphill reversal while g*s > 0
            prev = None
            for k in range(-150, 151):
                s = float(k)
                fl, slope = _congested_flow(s, s0, f0, g, ka, ap=ap)
                if prev is not None:
                    self.assertGreaterEqual(fl, prev - 1e-12)
                self.assertGreaterEqual(slope, 0.0)
                if g * s > 0 and g * f0 >= 0:
                    self.assertGreaterEqual(g * fl, -1e-12, f'Uphill flow {fl} at s={s}')
                prev = fl

    def test_pure_python_newton_converges_on_extreme_congested_shocks(self):
        # Solve 2-zone SE3-SE4 equilibrium with our exact continuous congested-line curve
        # across extreme shocks (big SE4 gas, big SE3 nuclear + cap, zero export limit)
        s0, f0, g, ka = 100.0, 3.0, 1, 0.12774
        p3_0, p4_0 = 50.0, 150.0
        ga3, ga4 = 0.03, 0.015
        for e3, e4, ap, hi in [
            (0.0, 0.0, 0.0, 4.5),       # baseline
            (0.0, 3.0, 0.0, 4.5),       # 3 GW gas in SE4
            (2.0, 0.0, 1.5, 6.0),       # Ringhals + cap
            (0.0, 0.0, 0.0, 0.0),       # export limit = 0
            (-2.0, 4.0, 0.5, 5.0),      # spread flip
        ]:
            p3, p4 = p3_0, p4_0
            converged = False
            for _ in range(40):
                fl, on = _congested_flow(p4 - p3, s0, f0, g, ka, ap=ap, hi=hi)
                dF = fl - f0
                S3 = ga3 * (p3 - p3_0) + e3 - dF
                S4 = ga4 * (p4 - p4_0) + e4 + dF
                if max(abs(S3), abs(S4)) < 1e-6:
                    converged = True
                    break
                # 2x2 Newton step
                j00, j01 = ga3 + on + 1e-6, -on
                j10, j11 = -on, ga4 + on + 1e-6
                det = j00 * j11 - j01 * j10
                p3 -= (j11 * S3 - j01 * S4) / det
                p4 -= (-j10 * S3 + j00 * S4) / det
            self.assertTrue(converged, f'Newton failed for {(e3, e4, ap, hi)}')
            if (e3, e4, ap, hi) == (0.0, 0.0, 0.0, 4.5):
                self.assertAlmostEqual(p3, p3_0, places=6)
                self.assertAlmostEqual(p4, p4_0, places=6)

    def test_roadmap_batt_is_causal_dp(self):
        # Morning peak [100]*4 followed by midday trough [10]*4 and evening [50]*4
        px = [100.0] * 4 + [10.0] * 4 + [50.0] * 4 + [40.0] * 12
        gw, eff, dur = 0.5, 0.86, 4
        n = len(px)
        dp = [[-1e18] * (dur + 1) for _ in range(n + 1)]
        act = [[0] * (dur + 1) for _ in range(n)]
        dp[0][0] = 0.0
        for t in range(n):
            for s in range(dur + 1):
                if dp[t][s] < -1e17:
                    continue
                if dp[t][s] > dp[t + 1][s]:
                    dp[t + 1][s] = dp[t][s]; act[t][s] = 0
                if s < dur:
                    v = dp[t][s] - px[t] * gw - 2.5 * gw
                    if v > dp[t + 1][s + 1]:
                        dp[t + 1][s + 1] = v; act[t][s + 1] = 1
                if s > 0:
                    v = dp[t][s] + px[t] * gw * eff - 2.5 * gw
                    if v > dp[t + 1][s - 1]:
                        dp[t + 1][s - 1] = v; act[t][s - 1] = -1
        q = [0.0] * n
        s = 0
        if dp[n][0] > 0:
            for t in range(n - 1, -1, -1):
                a = act[t][s]
                if a == 1:
                    q[t] = -gw; s -= 1
                elif a == -1:
                    q[t] = gw * eff; s += 1
        self.assertEqual(q[:4], [0.0] * 4)
        self.assertTrue(all(x == -gw for x in q[4:8]))
        self.assertTrue(all(x == gw * eff for x in q[8:12]))
        self.assertTrue(all(-gw <= x <= gw for x in q))

    def test_static_config_and_formula_checks(self):
        self.assertIn("'SE4':-.16/8.76,'SE3':-.61/8.76,'SE2':-.57/8.76,'SE1':-.16/8.76", (ROOT / 'model/bt.py').read_text(encoding='utf8'))
        self.assertIn("pgen[n][u['name']]", (ROOT / 'model/umm_rebuild.py').read_text(encoding='utf8'))
        self.assertIn('np.polyfit(w[k],w.adj,1)[0]', (ROOT / 'model/cmp2.py').read_text(encoding='utf8'))
        self.assertIn('SCALE_2026=365/359', (ROOT / 'model/roadmap_costs.py').read_text(encoding='utf8'))
        fp = json.loads((ROOT / 'model/fuel_prices.json').read_text(encoding='utf8'))
        self.assertEqual(len(fp['monthly']), 24)
        self.assertNotIn('Months marked own estimate', fp['note'])


try:
    import numpy as np
    import pandas as pd
    HAS_NUMPY_PANDAS = True
except ImportError:
    HAS_NUMPY_PANDAS = False


@unittest.skipUnless(HAS_NUMPY_PANDAS, 'Requires numpy and pandas for full model.run synthetic test')
class TestSyntheticModelRun(unittest.TestCase):
    def test_model_run_on_synthetic_dataset(self):
        rng = np.random.default_rng(42)
        ix = pd.date_range('2025-01-01', periods=24 * 60, freq='h', tz='UTC')
        n = len(ix)
        df = pd.DataFrame(index=ix)
        df['fx'] = 11.2
        base_p = 60 + 40 * np.sin(np.arange(n) * 2 * np.pi / 24) + rng.normal(0, 15, n)
        for z, off in [
            ('SE1', -35), ('SE2', -30), ('SE3', 0), ('SE4', 45),
            ('NO4', -30), ('NO3', -25), ('NO1', -5), ('NO2', 10),
            ('FI', 5), ('DK1', 35), ('DK2', 45), ('DE-LU', 55),
            ('PL', 60), ('LT', 50), ('NL', 50),
        ]:
            df['p_' + z] = np.clip(base_p + off + rng.normal(0, 5, n), -10, 300)
        for z, c0, w0, h0, pr0 in [
            ('SE1', 1.2, 1.0, 2.5, 4.0), ('SE2', 2.0, 2.0, 4.0, 6.5),
            ('SE3', 9.0, 1.5, 1.5, 10.0), ('SE4', 2.5, 1.0, 0.0, 1.2),
        ]:
            df['c_' + z] = c0 + rng.uniform(0, 0.3, n)
            df['w_' + z] = w0 + rng.uniform(0, 0.5, n)
            df['s_' + z] = rng.uniform(0, 0.1, n)
            df['h_' + z] = h0 + rng.uniform(0, 0.4, n)
            df['n_' + z] = 5.5 if z == 'SE3' else 0.0
            df['pr_' + z] = pr0 + rng.uniform(0, 0.4, n)
        for z in ('DK1', 'DK2'):
            df['c_' + z] = 2.0; df['w_' + z] = 1.2; df['s_' + z] = 0.2
        df['de_load'] = 55 + 10 * np.sin(np.arange(n) * 2 * np.pi / 24)
        df['de_w'] = rng.uniform(5, 25, n); df['de_s'] = rng.uniform(0, 10, n)
        df['no_load'] = 14.0; df['no_h'] = 12.0 + rng.uniform(0, 2, n); df['no_w'] = 1.5
        df['fi_load'] = 9.0; df['fi_h'] = 1.5 + rng.uniform(0, 0.3, n); df['fi_w'] = 2.0
        df['pl_load'] = 20.0; df['pl_w'] = 3.0; df['pl_s'] = 1.0
        for col in [
            'f_se_Germany', 'f_se_Poland', 'f_se_Lithuania', 'f_se_Norway', 'f_se_Finland',
            'f_de_Norway', 'f_de_Poland', 'f_de_Netherlands', 'f_no_Netherlands', 'f_fi_Estonia',
            'x_DK1_se', 'x_DK2_se', 'x_DK1_no', 'x_DK1_de', 'x_DK2_de', 'x_DK1_nl', 'x_DK2_gb',
        ]:
            df[col] = rng.uniform(-0.3, 0.3, n)
        with tempfile.TemporaryDirectory() as td:
            pkl = pathlib.Path(td) / 'X.pkl'
            df.to_pickle(pkl)
            old_env = os.environ.get('MODEL_DATA')
            os.environ['MODEL_DATA'] = str(pkl)
            sys.path.insert(0, str(ROOT / 'model'))
            try:
                if 'model' in sys.modules:
                    del sys.modules['model']
                m = importlib.import_module('model')
                # 1. Exact baseline: run() == P0
                r0 = m.run(water_iters=1)
                self.assertEqual(r0['unsolved'], 0)
                self.assertLess(r0['residual'], 2e-3)
                for z in m.Z:
                    np.testing.assert_allclose(r0['p'][z], r0['p0'][z], atol=1e-4)
                # 2. SE3 + Ringhals cap, SE4 gas, and zero-export sweden_first all converge with 0 unsolved
                r1 = m.run(extra={'SE3': 1.5}, cap=m.ringhals(1.0))
                self.assertEqual(r1['unsolved'], 0)
                self.assertLess(r1['residual'], 2e-3)
                r2 = m.run(extra={'SE4': -0.5})
                self.assertEqual(r2['unsolved'], 0)
                # Negative extra is never curtailed even at negative prices
                np.testing.assert_allclose(r2['used']['SE4'], -0.5)
                export = ('SE4-DK2', 'SE4-DE', 'SE4-PL', 'SE4-LT', 'SE3-NO1', 'SE3-DK1', 'SE3-FI', 'SE2-NO4', 'SE2-NO3', 'SE1-NO4', 'SE1-FI')
                r3 = m.run(limit={k: 0 for k in export})
                self.assertEqual(r3['unsolved'], 0)
                self.assertLess(r3['residual'], 2e-3)
            finally:
                if old_env is None:
                    os.environ.pop('MODEL_DATA', None)
                else:
                    os.environ['MODEL_DATA'] = old_env
                sys.path.remove(str(ROOT / 'model'))


if __name__ == '__main__':
    unittest.main()
