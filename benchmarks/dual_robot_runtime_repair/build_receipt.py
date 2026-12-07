import json,time
from pathlib import Path
from runtime_common import *
ws=Path('/opt/stgplanner/dual_robot_runtime_repair_ws');src=CODE/'overlay_src/planner'
assert all(sha(p)==sha(ws/'src/planner'/p.relative_to(src)) for p in src.rglob('*') if p.is_file())
headers=json.loads((DELIVERY/'native_header_snapshot.json').read_text());assert all(sha(p)==v['sha256'] and sha(v['source'])==v['sha256'] for p,v in headers['files'].items())
dump(DELIVERY/'native_build_receipt.json',dict(header_snapshot_sha256=sha(DELIVERY/'native_header_snapshot.json'),compiler='Release O3 with g1 and frame pointers; installed header order; identical source header copies',unix=time.time(),source_sha256={str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()},binary_sha256={str(p):sha(p) for p in [ws/'devel/lib/libtopo_planner.so',ws/'devel/lib/planner/topo_planner_node']},all_source_matches=True))
print('Native build source/binary receipt saved')
