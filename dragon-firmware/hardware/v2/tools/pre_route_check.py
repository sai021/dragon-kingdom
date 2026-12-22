"""Run repeatable native and analytical checks without overwriting CAD sources.

An unrouted board cannot pass the final routing gate. Keep its actual DRC
counts visible; never suppress missing connections to create a false pass.
"""
from pathlib import Path
import json, re, subprocess, sys

p=Path(__file__).resolve().parents[1]
root=p.parents[2]
cli=root/'.tools/KiCad/10.0/bin/kicad-cli.exe'
sch=p/'kicad/Dragon-V2.kicad_sch'
board=p/'kicad/Dragon-V2.kicad_pcb'
checks=p/'checks'

def run(name,cmd):
    done=subprocess.run([str(x) for x in cmd],cwd=root,capture_output=True,text=True)
    return {'name':name,'command':cmd[0].name if isinstance(cmd[0],Path) else str(cmd[0]),
            'exit_code':done.returncode,'output':(done.stdout+'\n'+done.stderr).strip()[:1500]}

results=[]
results.append(run('schematic_erc',[cli,'sch','erc',sch,'-o',checks/'erc.rpt']))
results.append(run('export_netlist',[cli,'sch','export','netlist','--format','kicadxml',sch,'-o',checks/'netlist.xml']))
results.append(run('pin_net_comparison',[Path(sys.executable),p/'tools/verify_compact_design.py']))
results.append(run('board_pad_mapping',[Path(sys.executable),p/'tools/verify_board_mapping.py']))
for name in ['verify_compact_protection','impedance_screen','sourcing_report']:
    results.append(run(name,[Path(sys.executable),p/'tools'/f'{name}.py']))
results.append(run('compact_buck_screen',[Path(sys.executable),p/'tools/compact_buck_screen.py','--native','--require-design','--output',checks/'compact-buck-screen.json']))
results.append(run('pcb_drc',[cli,'pcb','drc',board,'-o',checks/'drc.rpt']))

erc=(checks/'erc.rpt').read_text(errors='replace')
drc=(checks/'drc.rpt').read_text(errors='replace')
erc_count=int(re.search(r'ERC messages:\s*(\d+)',erc).group(1))
drc_count=int(re.search(r'Found (\d+) DRC violations',drc).group(1))
unrouted=int(re.search(r'Found (\d+) unconnected pads',drc).group(1))
types={k:len(re.findall(r'^\['+re.escape(k)+r'\]',drc,re.M)) for k in
       sorted(set(re.findall(r'^\[([a-z_]+)\]',drc,re.M)))}
report={'purpose':'A0-12 compact prototype engineering check, not production qualification',
        'design_revision':'A0-12','board_maximum_mm':[60,50],'input_budget_W':45,'LED_initial_target_A':7,
        'commands':results,'native_erc_violations':erc_count,
        'native_pcb_drc_violations':drc_count,'native_pcb_unconnected':unrouted,
        'drc_types':types,
        'automated_schematic_and_screen_checks_passed':erc_count==0 and all(x['exit_code']==0 for x in results if x['name']!='pcb_drc'),
        'circuit_review_gate_passed':False,
        'sourcing_gate_passed':json.loads((checks/'sourcing-review.json').read_text())['sourcing_gate_passed'],
        'cad_connectivity_gate_passed':erc_count==0 and drc_count==0 and unrouted==0 and all(x['exit_code']==0 for x in results),
        'routing_gate_passed':False,
        'pilot_manufacturing_release_passed':False,
        'production_release_passed':False,
        'physical_tests_performed':False,
        'blocking_evidence':['exact matrix voltage/current and power-feed requirements',
                             'PCBWay acceptance of reviewed USB locator0.60mm NPTH slot process',
                             'input surge coordination,PD downshift and USB5V boot/inrush verification',
                             'complete LCSC BOM, adequate stock and factory assembly availability',
                             'purchased peripheral electrical pinouts and mating connectors',
                             'D-CAP3 stability including actual matrix capacitance;transient OVP nuisance margin',
                             'WCSP75umstencil and factory assembly acceptance',
                             'fault response,max LED voltage,cable energy,7A temperature and input budget pilot measurements',
                             'routed power geometry,USB/RF review and clean final DRC'],
        'deferred_mechanical_work':['enclosure design after receipt of PCBs and parts',
                                    'matrix/module mounting geometry and final harness lengths'],
        'simulation_note':'Compact buck and protection reports are analytical sensitivity screens;no completed switching-level simulation or physical qualification.',
        'historical_reports':'A0-11 power/loop/latch/input reports in checks are superseded and are not run as A0-12 checks.'}
(checks/'pre-route-results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='commands'},indent=2))
sys.exit(0 if report['routing_gate_passed'] else 2)
