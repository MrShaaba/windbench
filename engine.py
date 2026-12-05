"""Synthetic wind and storage dispatch with exact rational energy bookkeeping."""
from fractions import Fraction as F


def number(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name} must be a finite number in [{low}, {high}]')
    try:
        v = F(str(value))
    except (ValueError, OverflowError):
        raise ValueError(f'{name} must be finite') from None
    if not low <= v <= high:
        raise ValueError(f'{name} must be in [{low}, {high}]')
    return v


def solve(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a scenario object')
    turbine, battery, periods = data.get('turbine'), data.get('battery'), data.get('periods')
    if not isinstance(turbine, dict) or not isinstance(battery, dict) or not isinstance(periods, list) or not 1 <= len(periods) <= 500:
        raise ValueError('turbine, battery and 1..500 periods are required')
    rated = number(turbine.get('rated_w'), 'rated_w', 1, 1000000)
    cut_in = number(turbine.get('cut_in_mps'), 'cut_in_mps', 0, 100)
    rated_speed = number(turbine.get('rated_mps'), 'rated_mps', 0, 100)
    cut_out = number(turbine.get('cut_out_mps'), 'cut_out_mps', 0, 100)
    if not cut_in < rated_speed < cut_out:
        raise ValueError('Require cut_in_mps < rated_mps < cut_out_mps')
    ramp = number(turbine.get('ramp_w_per_minute'), 'ramp_w_per_minute', 1, 1000000)
    capacity = number(battery.get('capacity_wh'), 'capacity_wh', 0, 10000000)
    soc = number(battery.get('initial_wh'), 'initial_wh', 0, capacity)
    charge_w = number(battery.get('charge_limit_w'), 'charge_limit_w', 0, 1000000)
    discharge_w = number(battery.get('discharge_limit_w'), 'discharge_limit_w', 0, 1000000)
    charge_eta = number(battery.get('charge_efficiency'), 'charge_efficiency', F(1, 100), 1)
    discharge_eta = number(battery.get('discharge_efficiency'), 'discharge_efficiency', F(1, 100), 1)
    seen, validated = set(), []
    for p in periods:
        if not isinstance(p, dict) or not isinstance(p.get('id'), str) or not p['id'] or len(p['id']) > 64 or p['id'] in seen:
            raise ValueError('Period ids must be unique nonempty strings')
        seen.add(p['id'])
        validated.append((p['id'], number(p.get('minutes'), 'minutes', 1, 60), number(p.get('wind_mps'), 'wind_mps', 0, 100), number(p.get('demand_w'), 'demand_w', 0, 1000000)))
    previous, minute, rows = F(0), F(0), []
    totals = {k: F(0) for k in ('generated_wh', 'demand_wh', 'served_wh', 'unserved_wh', 'curtailed_wh', 'loss_wh', 'charged_input_wh', 'discharged_output_wh')}
    initial = soc
    for pid, minutes, speed, demand_w in validated:
        shutdown = speed >= cut_out
        if speed < cut_in or shutdown:
            target = F(0)
        elif speed >= rated_speed:
            target = rated
        else:
            target = rated * ((speed - cut_in) / (rated_speed - cut_in)) ** 3
        # Explicit discrete interval model: output is held constant for each interval.
        output = F(0) if shutdown else min(previous + ramp * minutes, max(previous - ramp * minutes, target))
        previous = output
        hours = minutes / 60
        generated, demand, before = output * hours, demand_w * hours, soc
        charge = discharge = loss = curtailed = unserved = F(0)
        if generated >= demand:
            charge = min(generated - demand, charge_w * hours, (capacity - soc) / charge_eta)
            soc += charge * charge_eta
            loss = charge * (1 - charge_eta)
            curtailed = generated - demand - charge
        else:
            discharge = min(demand - generated, discharge_w * hours, soc * discharge_eta)
            soc -= discharge / discharge_eta
            loss = discharge / discharge_eta - discharge
            unserved = demand - generated - discharge
        values = {'generated_wh': generated, 'demand_wh': demand, 'served_wh': demand - unserved, 'unserved_wh': unserved, 'curtailed_wh': curtailed, 'loss_wh': loss, 'charged_input_wh': charge, 'discharged_output_wh': discharge}
        assert generated + before == values['served_wh'] + curtailed + soc + loss
        for k, v in values.items():
            totals[k] += v
        exact = {k: str(v) for k, v in {**values, 'soc_before_wh': before, 'soc_wh': soc}.items()}
        rows.append({'id': pid, 'start_minute': float(minute), 'minutes': float(minutes), 'wind_mps': float(speed), 'target_w': float(target), 'output_w': float(output), 'demand_w': float(demand_w), 'soc_before_wh': float(before), 'soc_wh': float(soc), 'shutdown': shutdown, **{k: float(v) for k, v in values.items()}, 'exact': exact})
        minute += minutes
    return {'status': 'simulated', 'minutes': float(minute), 'initial_wh': float(initial), 'final_wh': float(soc), 'capacity_wh': float(capacity), 'totals': {k: float(v) for k, v in totals.items()}, 'exact_totals': {**{k: str(v) for k, v in totals.items()}, 'initial_wh': str(initial), 'final_wh': str(soc)}, 'periods': rows, 'explanation': 'Synthetic islanded dispatch: use generation first, charge surplus, discharge for deficits, then curtail or leave demand unserved. Rational energy balances are exact; displayed decimals are approximations. Discrete ramping holds output constant within each interval; cut-out forces zero immediately.'}
