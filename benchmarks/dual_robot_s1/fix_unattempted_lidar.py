#!/usr/bin/env python3
"""Fix only the last unattempted input; no simulator, clock or map replay."""
import json,shutil
import xml.etree.ElementTree as ET
from prepare_s1 import ROOT,LIMITS,DELIVERY,assert_idle,dump,sha,save_xml
assert_idle()
limits=json.loads(LIMITS.read_text())
assert len(limits['attempts'])==3 and all(x['state']=='complete' for x in limits['attempts'])
out=ROOT/'benchmarks/results/dual_stgp_20261029_s1_04'
assert not (out/'events.jsonl').exists()
old=out/'prelaunch_revision_02';old.mkdir(exist_ok=False)
shutil.copy2(out/'manifest.json',old/'manifest.json')
for r in ['robot_1','robot_2']:
    path=out/'frozen'/(r+'.urdf');shutil.copy2(path,old/path.name)
    tree=ET.parse(str(path)).getroot()
    plugin=next(x for x in tree.findall('.//plugin') if 'velodyne' in x.get('filename',''))
    assert plugin.findtext('robotNamespace')=='/'+r+'/velodyne'
    assert plugin.findtext('frameName')==r+'/velodyne/VLP_16'
    plugin.find('frameName').text='VLP_16'
    save_xml(path,tree)
m=json.loads((out/'manifest.json').read_text())
for f in (out/'frozen').rglob('*'):
    if f.is_file():m['frozen_sha256'][str(f.relative_to(out))]=sha(f)
m['prelaunch_revision_02']='Velodyne frame suffix corrected; final single world also checks robot_1 then robot_2 motion and team emergency stop within the same limits'
dump(out/'manifest.json',m)
dump(DELIVERY/'prelaunch_lidar_fix.json',{'no_new_simulations':True,'consumed_attempts_unchanged':3,'updated_case':4,'frame_parameter':'VLP_16','expected_resolved_frame':'<robot>/velodyne/VLP_16'})
print(json.dumps({'fixed_unattempted_case':4,'consumed_attempts':3}))
