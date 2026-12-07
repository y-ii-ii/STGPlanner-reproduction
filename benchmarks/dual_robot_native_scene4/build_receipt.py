import json,time
from pathlib import Path
from common_native import *
ws=Path('/opt/stgplanner/dual_robot_native_scene4_ws');src=CODE/'overlay_src/planner'
assert all(sha(p)==sha(ws/'src/planner'/p.relative_to(src)) for p in src.rglob('*') if p.is_file())
dump(DELIVERY/'native_build_receipt.json',dict(unix=time.time(),source_sha256={str(p.relative_to(src)):sha(p) for p in src.rglob('*') if p.is_file()},binary_sha256={str(p):sha(p) for p in [ws/'devel/lib/libtopo_planner.so',ws/'devel/lib/planner/topo_planner_node']},all_source_matches=True))
print('Native build source/binary receipt saved')
