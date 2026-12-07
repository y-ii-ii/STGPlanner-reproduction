#!/usr/bin/env python3
"""Correct unattempted S1-03/04 inputs; preserve both earlier failed trials."""
import json, shutil, subprocess
import xml.etree.ElementTree as ET
from prepare_s1 import ROOT,LIMITS,DELIVERY,assert_idle,dump,sha,remaps,save_xml
assert_idle()
limits=json.loads(LIMITS.read_text())
assert len(limits['attempts'])==2 and all(x['state']=='complete' for x in limits['attempts'])
records=[]
for i in (3,4):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_%02d'%i)
    assert not (out/'events.jsonl').exists()
    old=out/'prelaunch_revision_01';old.mkdir(exist_ok=False)
    path=out/'frozen/simulation.launch'
    shutil.copy2(path,old/'simulation.launch')
    shutil.copy2(out/'manifest.json',old/'manifest.json')
    tree=ET.parse(str(path)).getroot()
    for group in tree.findall('group'):
        ns=group.get('ns')
        mux=group.find('node[@name="twist_mux"]')
        remaps(mux,{'/diagnostics':'/'+ns+'/diagnostics'})
    save_xml(path,tree)
    check=subprocess.run(['roslaunch','--dump-params',str(path)],capture_output=True,text=True,timeout=30)
    (out/'frozen/simulation--dump-params.txt').write_text(check.stdout+'\n'+check.stderr)
    assert check.returncode==0,check.stderr
    m=json.loads((out/'manifest.json').read_text())
    for f in (out/'frozen').rglob('*'):
        if f.is_file():m['frozen_sha256'][str(f.relative_to(out))]=sha(f)
    m['prelaunch_revision']='twist_mux diagnostic topic isolated; prior prepared inputs preserved'
    dump(out/'manifest.json',m)
    records.append({'index':i,'simulation_launch_sha256':sha(path)})
dump(DELIVERY/'prelaunch_diagnostics_fix.json',{'no_new_simulations':True,'consumed_attempts_unchanged':2,'updated_unattempted_cases':records})
print(json.dumps({'fixed_unattempted_cases':[3,4],'consumed_attempts':2}))
