"""Independent A0-11 compensation comparison; never edits the design or release checks.

Run with a Python runtime containing numpy. --search repeats the coarse value
search; default compares the baseline with the explicitly listed candidates.
JSON output goes to ignored .tools/v2-reference/comp-review/ by default.
This is an averaged CCM sensitivity model, not a switching/physical validation.
"""
from pathlib import Path
import argparse
import itertools
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FS = 1e10 / 46400
BASE = dict(R27=1500., C27=100e-9, C28=150e-12, C29=2.7e-9, R31=220.)
PROPOSED = {**BASE, 'C27': 1e-6, 'R31': 49.9}


def cases(bank='panasonic', extended=False):
    d = json.loads((ROOT / 'OUTPUT-CAPACITOR-REVISION-A0-11.json').read_text())
    x = d['loop_screen_required_cases']
    ceramic = x['ceramic_scaled_curve_F_engineering_sensitivity_only']
    if bank == 'panasonic':
        poly = [246.4e-6, 352e-6, 440e-6, 528e-6, 686.4e-6]
        esrs = [.009439118622935063, .0135, .027, .2]
    elif bank == 'nichicon':
        poly = [281.6e-6, 352e-6, 440e-6, 528e-6, 633.6e-6]
        # 0 and5mOhm are deliberately low engineering sensitivities; no ESRmin.
        # 26.25mOhm is a conservative combination sensitivity, not a universal
        # manufacturer guarantee. See COMPENSATION-REVIEW-A0-11.md.
        esrs = [0, .005, .0105, .021, .02625]
    else:
        raise ValueError(bank)
    if extended:
        poly = [poly[0], poly[-1]]
    return [dict(L=L, Ccer=cc, Cpoly=cp, ESR=esr, load=load)
            for L, cc, cp, esr, load in itertools.product(
                [1.848e-6, 3.96e-6], ceramic, poly, esrs,
                [0, 1, 5, 15] if extended else [5, 15])]


def model(c, f):
    s = 2j * np.pi * f
    cc = np.array([x['Ccer'] for x in c])[:, None]
    cp = np.array([x['Cpoly'] for x in c])[:, None]
    esr = np.array([x['ESR'] for x in c])[:, None]
    load = np.array([x['load'] for x in c])[:, None]
    inductance = np.array([x['L'] for x in c])[:, None]
    zcer = .002 + 1 / (s * cc)
    zpoly = esr + 1 / (s * cp)
    zload = 1 / (load / 5 + 1 / zcer + 1 / zpoly)
    plant = zload / (s * inductance + .016 + zload)
    return s, plant


def evaluate(values, c, f, s, plant, gbw=None, delay_cycles=.5,
             full=False):
    zin = values.get('R30', 49.9) + 1 / (1 / values.get('R29', 19100) + 1 / (values['R31'] + 1 / (s * values['C29'])))
    zfb = 1 / (s * values['C28'] + 1 / (values['R27'] + 1 / (s * values['C27'])))
    comp = zfb / zin
    if gbw is not None:
        # Single dominant-pole op amp. DC gain and GBW are model parameters,
        # not manufacturer guaranteed corners. Includes bottom-divider R28.
        a0 = 10 ** (94 / 20)
        amp = a0 / (1 + s / (2 * np.pi * gbw / a0))
        noise_gain = 1 + zfb / zin + zfb / 3830
        comp = comp * amp / (amp + noise_gain)
    t = 15 * plant * comp * np.exp(-s * delay_cycles / FS)
    db = 20 * np.log10(np.abs(t))
    phases = np.degrees(np.unwrap(np.angle(t), axis=1))
    down = (db[:, :-1] >= 0) & (db[:, 1:] < 0)
    up = (db[:, :-1] < 0) & (db[:, 1:] >= 0)
    row, col = np.where(down)
    if not len(row):
        return dict(values=values, minimum_PM_deg=-999, valid=False)
    ratio = db[row, col] / (db[row, col] - db[row, col + 1])
    fc = np.exp(np.log(f[col]) + ratio * np.log(f[col + 1] / f[col]))
    pm = 180 + phases[row, col] + ratio * (phases[row, col + 1] - phases[row, col])
    phase_cross = (phases[:, :-1] > -180) & (phases[:, 1:] <= -180)
    gr, gc = np.where(phase_cross)
    gain_margins = []
    if len(gr):
        pr = (-180 - phases[gr, gc]) / (phases[gr, gc + 1] - phases[gr, gc])
        gain_margins = -(db[gr, gc] + pr * (db[gr, gc + 1] - db[gr, gc]))
    worst = int(np.argmin(pm))
    result = dict(values=values, minimum_PM_deg=float(pm[worst]),
                  crossover_Hz=[float(min(fc)), float(max(fc))],
                  max_crossover_fraction_fs=float(max(fc) / FS),
                  missing_downward_crossings=int(np.sum(~down.any(axis=1))),
                  upward_crossing_count=int(up.sum()),
                  multiple_downward_crossing_cases=int(np.sum(down.sum(axis=1) > 1)),
                  worst_case=c[int(row[worst])],
                  worst_crossover_Hz=float(fc[worst]),
                  maximum_gain_at_upper_frequency_dB=float(db[:, -1].max()),
                  minimum_gain_margin_dB_below_Nyquist=(
                      float(min(gain_margins)) if len(gain_margins) else None),
                  gbw_Hz=gbw, delay_cycles=delay_cycles)
    if full:
        result['crossings'] = [dict(case=int(i), fc_Hz=float(x), PM_deg=float(y))
                               for i, x, y in zip(row, fc, pm)]
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--search', action='store_true')
    ap.add_argument('--output', type=Path,
                    default=ROOT.parents[2] / '.tools/v2-reference/comp-review/comparison.json')
    args = ap.parse_args()
    c = cases('nichicon', extended=True)
    f = np.logspace(1, np.log10(FS * .49), 1600)
    s, plant = model(c, f)
    candidates = {'baseline': BASE,
                  'R31_only': {**BASE, 'R31': 49.9},
                  'C27_220n_R31_49R9': {**BASE, 'C27': 220e-9, 'R31': 49.9},
                  'proposed': PROPOSED,
                  'slow_high_margin_example_not_recommended':
                      dict(R27=150., C27=220e-9, C28=1e-9,
                           C29=2.7e-9, R31=220.)}
    if args.search:
        ranked = []
        for r, c27, c29, c28, r31 in itertools.product(
                [47, 100, 150, 220, 330, 470, 680],
                [220e-9, 470e-9, 1e-6, 2.2e-6],
                [4.7e-9, 10e-9, 22e-9, 47e-9],
                [150e-12, 1e-9], [49.9, 100., 220., 470.]):
            v = dict(R27=r, C27=c27, C28=c28, C29=c29, R31=r31)
            x = evaluate(v, c, f, s, plant, gbw=6.5e6)
            if (not x.get('missing_downward_crossings', 1)
                    and not x.get('upward_crossing_count', 1)
                    and x['crossover_Hz'][0] >= 1000
                    and x['crossover_Hz'][1] <= FS / 5):
                score = x['minimum_PM_deg'] + 5 * np.log10(x['crossover_Hz'][0] / 3000)
                ranked.append((score, x))
        ranked.sort(key=lambda x: x[0], reverse=True)
        for i, (_, x) in enumerate(ranked[:12]):
            candidates[f'search_{i + 1}'] = x['values']
        print(json.dumps([x for _, x in ranked[:6]], indent=2))
    results = []
    for bank, extended in [('panasonic', False), ('nichicon', False), ('nichicon', True)]:
        c = cases(bank, extended)
        s, plant = model(c, f)
        for name, v in candidates.items():
            for gbw, delay in [(None, .5), (6.5e6, .5), (3e6, 1.)]:
                x = evaluate(v, c, f, s, plant, gbw, delay, full=True)
                x.update(name=name, bank=bank, extended=extended,
                         case_count=len(c))
                results.append(x)
    c = cases('nichicon', extended=True)
    s, plant = model(c, f)
    tolerance = []
    for a, b, cc, d, e in itertools.product(
            [.99, 1.01], [.7, 1.3], [.95, 1.05], [.95, 1.05], [.99, 1.01]):
        v = dict(R27=1500*a, C27=1e-6*b, C28=150e-12*cc,
                 C29=2.7e-9*d, R31=49.9*e)
        tolerance.append(evaluate(v, c, f, s, plant, 3e6, 1.))
    worst_tolerance = min(tolerance, key=lambda x: x['minimum_PM_deg'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(
        case_count=len(c), fs_Hz=FS, model='averaged CCM sensitivity; no signoff',
        amplitude_reference='5V power-stage load convention matches baseline screen; actual target4.8V',
        finite_amp='single pole,94dB DCgain typical;6.5MHz typicalGBW and3MHz assumedsensitivity',
        cases=c, results=results, proposed_tolerance_cases=tolerance,
        worst_tolerance_case=worst_tolerance), indent=2) + '\n')
    print(args.output)
    for x in results:
        print(x['bank'], x['extended'], x['name'], x['gbw_Hz'], x['delay_cycles'],
              round(x['minimum_PM_deg'], 3), x['crossover_Hz'])
    print('worst tolerance:', json.dumps(worst_tolerance))


if __name__ == '__main__':
    main()
