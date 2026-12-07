#!/usr/bin/env python3
"""Finalize static evidence only, before the first simulator attempt."""
import json, shutil
from pathlib import Path
from prepare_s1 import ROOT, CODE, DELIVERY, LIMITS, dump, sha, assert_idle, verify_baseline

assert_idle()
limits=json.loads(LIMITS.read_text())
assert not limits['attempts']
reference=ROOT/'benchmarks/results/dual_stgp_20261029_s1_02/frozen/executables.json'
records=[]
for i in range(1,5):
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_%02d'%i)
    manifest=json.loads((out/'manifest.json').read_text())
    if i==1:shutil.copy2(reference,out/'frozen/executables.json')
    for path in (out/'frozen').rglob('*'):
        if path.is_file():manifest['frozen_sha256'][str(path.relative_to(out))]=sha(path)
    dump(out/'manifest.json',manifest)
    records.append({'index':i,'case':manifest['case'],'frozen_file_count':len(manifest['frozen_sha256'])})
preserved=verify_baseline()
assert preserved['all_preserved'],preserved
dump(DELIVERY/'static_preflight.json',{'all_checks_passed':True,'simulations_started':0,'cases':records,'baseline':preserved})
print(json.dumps({'static_preflight':True,'cases':len(records),'baseline_preserved':preserved['all_preserved']}))
