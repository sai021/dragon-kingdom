"""A0-12 45W-input/7A compact-buck screen. No CAD edits or hardware claims.

Run with ordinary Python. --native additionally inspects the generated local
lands with KiCad Python; --require-design fails unless native-design data uses
the proposed controller/pin relationships. Output defaults to ignored .tools.
"""
from pathlib import Path
import argparse
import itertools
import json
import math

P = Path(__file__).resolve().parents[1]
PROPOSAL = P / 'COMPACT-BUCK-A0-12.json'


def screen(native=False):
    proposal = json.loads(PROPOSAL.read_text(encoding='utf-8'))
    assert proposal['inductor']['DCR_max_Ohm25C'] == .00942
    vnom = .6 * (1 + (68100 + 1690) / 10000)
    rows = []
    for vin, volts, ind in itertools.product([13.5, 15, 15.75, 20, 26],
                                            [vnom, 5.0], [3.3e-6, 2.64e-6]):
        ripple = volts * (1 - volts / vin) / (ind * 500e3)
        irms = math.sqrt(7**2 + ripple**2 / 12)
        rows.append(dict(VIN_V=vin, VOUT_V=volts, L_H=ind,
                         ripple_App=ripple, peak_A=7+ripple/2,
                         valley_A=7-ripple/2, inductor_rms_A=irms,
                         inductor_DCRmax_loss_W25C=irms**2*.00942,
                         input_capacitor_ripple_Arms=7*math.sqrt(volts/vin*(1-volts/vin)),
                         output_capacitor_ripple_Arms=ripple/math.sqrt(12)))
    corners = {}
    for label, tol in [('initial_R', .001), ('independent_R_TCR_100C_sensitivity', .0035)]:
        corners[label] = [.591*(1+69790*(1-tol)/(10000*(1+tol))),
                          .609*(1+69790*(1+tol)/(10000*(1-tol)))]
    budgets = []
    for voltage, eta, aux in itertools.product([vnom, corners['independent_R_TCR_100C_sensitivity'][1]],
                                              [.90, .94, .96], [4, 5]):
        pin = voltage*7/eta+aux
        budgets.append(dict(VOUT_V=voltage, buck_efficiency_ASSUMED=eta,
                            auxiliary_input_W_ASSUMED=aux,
                            total_input_W=pin, current_at15V_A=pin/15,
                            current_at14_25V_A=pin/14.25,
                            within45W_nominal=pin<=45,
                            within3A_at14_25V=pin<=42.75))
    matrix = []
    for cap in [100e-6, 220e-6, 470e-6, 1000e-6]:
        matrix.append(dict(matrix_C_F=cap, path_R_Ohm_ASSUMED=.012,
                           RC_zero_Hz=1/(2*math.pi*.012*cap),
                           effective_C_F_3kHz=cap/(1+(2*math.pi*3e3*.012*cap)**2),
                           effective_C_F_30kHz=cap/(1+(2*math.pi*30e3*.012*cap)**2)))
    assembly = {'checked': False, 'passed': False, 'checks': {}}
    data = P/'design-data.json'
    if data.exists():
        parts = {x['ref']: x for x in json.loads(data.read_text(encoding='utf-8'))}
        u = parts.get('U4', {})
        assembly['checked'] = True
        assembly['observed_U4_mpn'] = u.get('mpn')
        n = u.get('nets', {})
        checks = assembly['checks']
        checks['controller_exact'] = u.get('mpn') == 'TPS56838RPAR'
        checks['ten_pin_map'] = all(str(i) in n for i in range(1, 11))
        if checks['controller_exact'] and checks['ten_pin_map']:
            checks['pin6_switch_to_L2'] = n['6'] in parts.get('L2', {}).get('nets', {}).values()
            checks['pin8_input'] = n['8'] == 'VIN_PD'
            checks['pin9_power_ground'] = n['9'] == 'GND'
            checks['pin3_analogue_ground'] = n['3'] in ['AGND', 'GND']
            checks['bootstrap_between7and6'] = any(
                x.get('lib') == 'Device:C'
                and set(x.get('nets', {}).values()) == {n['7'], n['6']}
                for x in parts.values())
            checks['no_external_buck_gate_drive'] = not any(
                net in ['BUCK_HO','BUCK_LO','BUCK_SOURCE_SENSE']
                for x in parts.values() for net in x.get('nets', {}).values())
        assembly['passed'] = all(checks.values())
    native_result = {'performed': False, 'passed': False}
    if native:
        import pcbnew
        lib = P/'source-footprints'
        fp = pcbnew.FootprintLoad(str(lib), 'TI_RPA0010A_TPS5683x')
        assert fp, 'Missing generated RPA footprint'
        pads = {x.GetNumber(): x for x in fp.Pads() if x.GetNumber()}
        assert set(pads) == set(map(str, range(1,11)))
        expected = {'6':(.37,.85,.25,1.7),'7':(.87,1.4,.25,.6),
                    '8':(.95,-.65,.4,.4),'9':(-.21,-.65,.4,2.1)}
        for number, dims in expected.items():
            x = pads[number]
            actual = (pcbnew.ToMM(x.GetPosition().x),pcbnew.ToMM(x.GetPosition().y),
                      pcbnew.ToMM(x.GetSize().x),pcbnew.ToMM(x.GetSize().y))
            assert all(abs(a-b)<1e-6 for a,b in zip(actual,dims)), (number,actual)
        assert pads['8'].GetShape() == pcbnew.PAD_SHAPE_CUSTOM
        native_result = dict(performed=True, passed=True,
                             scope='numbered pads and critical anchor dimensions, not complete board DRC or stencil acceptance')
    return dict(scope='A0-12 analytical and design-data screen; no physical qualification',
                selected_inductor=proposal['inductor'],
                old_75W_15A_screen_superseded=True, nominal_output_V=vnom,
                static_voltage_corners=corners, ripple_cases=rows,
                power_budget_cases=budgets, matrix_capacitor_sensitivity=matrix,
                independent_design_data_checks=assembly, native_footprint_checks=native_result,
                guarantees=dict(temperature=False, loop_stability=False,
                                matrix_voltage_limits=False, fault_peak_below5_5V=False),
                physical_tests_performed=False,
                note='Efficiency/auxiliary/inductance/fault-path inputs include assumptions. Matrix capacitors behind an eFuse remain part of the dynamic load. Input includes auxiliary logic power; 45W is not the LED budget.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--native', action='store_true')
    ap.add_argument('--require-design', action='store_true')
    ap.add_argument('--output', type=Path,
                    default=P.parents[2]/'.tools/v2-reference/compact-buck/compact-buck-screen.json')
    args = ap.parse_args()
    out = screen(args.native)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if k not in
                      ['ripple_cases','power_budget_cases','matrix_capacitor_sensitivity']}, indent=2))
    if args.require_design and not out['independent_design_data_checks']['passed']:
        raise SystemExit('Compact assembled design checks have not passed')
