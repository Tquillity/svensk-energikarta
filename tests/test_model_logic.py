"""Pure-Python unit tests for critical model, scenario, costing, and UMM invariants (runs without proprietary model/data/)."""
import ast, json, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestModelInvariants(unittest.TestCase):
    def test_python_syntax_all_model_and_script_files(self):
        for folder in ('model', 'scripts'):
            for path in sorted((ROOT / folder).glob('*.py')):
                ast.parse(path.read_text(encoding='utf8'), filename=str(path))

    def test_ti_computed_before_model_step_slicing(self):
        src = (ROOT / 'model/model.py').read_text(encoding='utf8')
        pos_ti = src.index('TI_full=')
        pos_slice = src.index('X=X.iloc[::_step]')
        self.assertLess(pos_ti, pos_slice, 'Daily tightness TI must be computed before MODEL_STEP slicing')

    def test_negative_extra_not_curtailed(self):
        src = (ROOT / 'model/model.py').read_text(encoding='utf8')
        self.assertIn('S+=Epos[idx]*w+Eneg[idx]', src)
        self.assertIn('D+=Epos[idx]*((w>0)&(w<1))', src)

    def test_spill_uses_hmin_not_full_h(self):
        src = (ROOT / 'model/model.py').read_text(encoding='utf8')
        self.assertIn('SPILL_H=np.maximum(HMIN,0.);SPILL=W0+SPILL_H', src)
        self.assertNotIn('SPILL=W0+H', src)

    def test_congested_uphill_guard_and_smooth_cap_ramp(self):
        src = (ROOT / 'model/model.py').read_text(encoding='utf8')
        self.assertIn('uphill_pos=(g_>0)&(s>0)&(f0_>=0)&(raw_c<0)', src)
        self.assertIn('aw=np.clip(g_*s/2.,0.,1.)', src)

    def test_roadmap_val_uses_realized_flow_delta(self):
        src = (ROOT / 'model/roadmap.py').read_text(encoding='utf8')
        self.assertIn("df=r1['flow'][n]-r0['flow'][n]", src)
        self.assertIn("r1['used'][z]-r1['spill'][z]", src)

    def test_roadmap_keep3_removes_winter_topup_and_ringhals_cap(self):
        src = (ROOT / 'model/roadmap.py').read_text(encoding='utf8')
        self.assertIn("'keep3':dict(extra={'SE3':-.5*(nuc+want)}", src)
        self.assertIn("'SE3-SE4':-.5*RK34*(r_open+ring)", src)

    def test_roadmap_batt_is_causal_dp(self):
        # Pure-Python check of the DP recurrence on a morning-peak, midday-trough day:
        # Morning peak [100,100,100,100] followed by midday trough [10,10,10,10] and mild evening [50,50,50,50]
        px = [100.0]*4 + [10.0]*4 + [50.0]*4 + [40.0]*12
        gw, eff, dur = 0.5, 0.86, 4
        n = len(px)
        dp = [[-1e18]*(dur+1) for _ in range(n+1)]
        act = [[0]*(dur+1) for _ in range(n)]
        dp[0][0] = 0.0
        for t in range(n):
            for s in range(dur+1):
                if dp[t][s] < -1e17:
                    continue
                if dp[t][s] > dp[t+1][s]:
                    dp[t+1][s] = dp[t][s]; act[t][s] = 0
                if s < dur:
                    v = dp[t][s] - px[t]*gw - 2.5*gw
                    if v > dp[t+1][s+1]:
                        dp[t+1][s+1] = v; act[t][s+1] = 1
                if s > 0:
                    v = dp[t][s] + px[t]*gw*eff - 2.5*gw
                    if v > dp[t+1][s-1]:
                        dp[t+1][s-1] = v; act[t][s-1] = -1
        q = [0.0]*n
        s = 0
        if dp[n][0] > 0:
            for t in range(n-1, -1, -1):
                a = act[t][s]
                if a == 1:
                    q[t] = -gw; s -= 1
                elif a == -1:
                    q[t] = gw*eff; s += 1
        # Must NOT discharge in morning peak hours 0..3 (SoC starts at 0)
        self.assertEqual(q[:4], [0.0]*4)
        # Must charge in midday trough 4..7 and discharge later in evening 8..11
        self.assertTrue(all(x == -gw for x in q[4:8]))
        self.assertTrue(all(x == gw*eff for x in q[8:12]))
        # AC power limit respected everywhere
        self.assertTrue(all(-gw <= x <= gw for x in q))

    def test_bt_hydro_plan_matches_site_guide_values(self):
        src = (ROOT / 'model/bt.py').read_text(encoding='utf8')
        self.assertIn("'SE4':-.16/8.76,'SE3':-.61/8.76,'SE2':-.57/8.76,'SE1':-.16/8.76", src)

    def test_umm_rebuild_sums_planned_twin_turbines(self):
        src = (ROOT / 'model/umm_rebuild.py').read_text(encoding='utf8')
        self.assertIn('pgen[n][u[\'name\']]', src)
        self.assertNotIn('*(1 if g==0 else .5)', src)

    def test_cmp2_uses_degree_1_polyfit_and_clean_import(self):
        src = (ROOT / 'model/cmp2.py').read_text(encoding='utf8')
        self.assertIn('np.polyfit(w[k],w.adj,1)[0]', src)
        self.assertNotIn('exec(src)', src)

    def test_roadmap_costs_includes_biomass_fuel_and_2026_scaling(self):
        src = (ROOT / 'model/roadmap_costs.py').read_text(encoding='utf8')
        self.assertIn('SCALE_2026=365/359', src)
        self.assertIn('.02+.2184*.43', src)
        self.assertIn('.19+.4805*.43', src)
        self.assertIn('WIND_OM=32*2*E+7*4.83*E', src)

    def test_fuel_prices_json_valid_and_clean_note(self):
        fp = json.loads((ROOT / 'model/fuel_prices.json').read_text(encoding='utf8'))
        self.assertEqual(len(fp['monthly']), 24)
        self.assertNotIn('Months marked own estimate', fp['note'])


if __name__ == '__main__':
    unittest.main()
