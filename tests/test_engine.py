import copy
import json
import random
import unittest
from fractions import Fraction as F
from pathlib import Path
from engine import solve

DEFAULT = json.loads((Path(__file__).parents[1] / 'presets.json').read_text())[0]['scenario']


def one(wind=12, demand=0):
    d = copy.deepcopy(DEFAULT)
    d['turbine']['rated_w'] = 1000
    d['battery'].update(capacity_wh=1000, initial_wh=0, charge_efficiency=1, discharge_efficiency=1, charge_limit_w=1000, discharge_limit_w=1000)
    d['periods'] = [{'id':'one','minutes':60,'wind_mps':wind,'demand_w':demand}]
    return d


class WindTests(unittest.TestCase):
    def test_exact_known_charge(self):
        r = solve(one())
        self.assertEqual(r['final_wh'], 1000)
        self.assertEqual(r['totals']['generated_wh'], 1000)
        self.assertEqual(r['totals']['curtailed_wh'], 0)

    def test_efficiency_loss_known(self):
        d = one(); d['battery']['charge_efficiency'] = .8
        r = solve(d)
        self.assertEqual(r['final_wh'], 800)
        self.assertEqual(r['totals']['loss_wh'], 200)

    def test_discharge_output_and_loss_known(self):
        d = one(wind=0, demand=1000); d['battery'].update(initial_wh=1000, discharge_efficiency=.8)
        r = solve(d)
        self.assertEqual(r['totals']['served_wh'], 800)
        self.assertEqual(r['totals']['unserved_wh'], 200)
        self.assertEqual(r['totals']['loss_wh'], 200)
        self.assertEqual(r['final_wh'], 0)

    def test_power_limit_and_curtailment(self):
        d = one(); d['battery']['charge_limit_w'] = 200
        r = solve(d)
        self.assertEqual(r['final_wh'], 200)
        self.assertEqual(r['totals']['curtailed_wh'], 800)

    def test_curve_boundaries_and_ramp(self):
        for speed, target in [(0,0),(3,0),(12,1000),(24,1000),(25,0),(26,0)]:
            self.assertEqual(solve(one(wind=speed))['periods'][0]['target_w'], target)
        d = one(); d['turbine']['ramp_w_per_minute'] = 2
        self.assertEqual(solve(d)['periods'][0]['output_w'], 120)

    def test_cutout_overrides_ramp(self):
        d = one(); d['turbine']['ramp_w_per_minute'] = 2
        d['periods'].append({'id':'storm','minutes':1,'wind_mps':26,'demand_w':0})
        self.assertEqual(solve(d)['periods'][1]['output_w'], 0)

    def test_random_exact_energy_invariants(self):
        rng = random.Random(87)
        for _ in range(25):
            d = copy.deepcopy(DEFAULT)
            d['battery']['charge_efficiency'] = rng.choice([.5,.75,.9,1])
            d['battery']['discharge_efficiency'] = rng.choice([.5,.75,.9,1])
            d['periods'] = [{'id':str(i),'minutes':rng.randint(1,60),'wind_mps':rng.randint(0,30),'demand_w':rng.randint(0,20000)} for i in range(30)]
            r = solve(d)
            for p in r['periods']:
                e = {k:F(v) for k,v in p['exact'].items()}
                self.assertEqual(e['generated_wh']+e['soc_before_wh'],e['served_wh']+e['curtailed_wh']+e['soc_wh']+e['loss_wh'])
                self.assertEqual(e['demand_wh'], e['served_wh']+e['unserved_wh'])
                self.assertTrue(0 <= e['soc_wh'] <= d['battery']['capacity_wh'])
                self.assertFalse(e['charged_input_wh'] and e['discharged_output_wh'])
            e = {k:F(v) for k,v in r['exact_totals'].items()}
            self.assertEqual(e['generated_wh']+e['initial_wh'],e['served_wh']+e['curtailed_wh']+e['loss_wh']+e['final_wh'])

    def test_zero_storage(self):
        d = one(); d['battery'].update(capacity_wh=0, initial_wh=0)
        r = solve(d)
        self.assertEqual(r['totals']['curtailed_wh'], 1000)

    def test_validation(self):
        for mutate in [lambda d: d['turbine'].update(cut_in_mps=13),lambda d: d['battery'].update(charge_efficiency=0),lambda d: d['battery'].update(initial_wh=100000),lambda d: d['periods'][0].update(demand_w=float('nan')),lambda d: d['periods'][0].update(minutes=True)]:
            d = one(); mutate(d)
            with self.assertRaises(ValueError): solve(d)

    def test_repeat_and_input_preservation(self):
        before = copy.deepcopy(DEFAULT)
        self.assertEqual(solve(DEFAULT), solve(DEFAULT))
        self.assertEqual(before, DEFAULT)


if __name__ == '__main__': unittest.main()
