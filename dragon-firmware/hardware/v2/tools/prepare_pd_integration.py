"""Remove only newly added conflicting PD RESET/VDD repairs for replay.

INPUT PD_PROVENANCE OUTPUT. Save without refill: bulk deletion invalidates
some KiCad Python cached connectivity; the replay process loads a fresh board.
Existing source routing and all other independent repairs remain untouched.
"""
from pathlib import Path
import argparse,json,shutil
import pcbnew as p
ap=argparse.ArgumentParser()
for name in ['input','provenance','output']:ap.add_argument(name,type=Path)
a=ap.parse_args();b=p.LoadBoard(str(a.input));ids=set(json.loads(a.provenance.read_text())['added_item_uuids'])
removed=[]
for t in list(b.GetTracks()):
    if t.m_Uuid.AsString() not in ids or t.GetNetname() not in ['PD_RESET','PD_VDD']:continue
    assert not t.IsLocked(),'Existing locked route must not be removed'
    removed.append(t.m_Uuid.AsString());b.Remove(t)
p.SaveBoard(str(a.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=a.input.with_suffix(suffix)
    if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
a.output.with_suffix('.removed-pd.json').write_text(json.dumps({'input':str(a.input),'removed_only_new_PD_reset_vdd_UUIDs':removed},indent=2))
print('Removed new conflicting PD items:',len(removed),flush=True)
