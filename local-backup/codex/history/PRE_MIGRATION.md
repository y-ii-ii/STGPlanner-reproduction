# 历史归档，非当前指令

其中活动进程、权限和待办均可能过期。当前事实只看../STATUS.md。

# Active repair task (2026-10-27, after 12:43 CST)

User requests FAEL late-stall repair + GBP2 repeated exploration/41% repair,
new long real tests, report and private GitHub update. Do not stop after WIP.
No subagents allowed. D/WSL calls use require_escalated. Live D reads must also
be escalated (sandbox mirror reads can be stale). Commentary roughly every minute.

## Active run

- **GBP2 final candidate `repair_formal_gbp2_03` is RUNNING**, Windows wsl PID
  **129296**, started about **12:40:56 CST**; native exploration clock starts
  ~45 sec later. Limit 2400 simulated sec or common95%. Do NOT terminate WSL.
- Logs/results: `D:/STGPlanner/benchmarks/results/repair_formal_gbp2_03` and
  root logs/repair_formal_gbp2_03.log/.err. Read metrics.jsonl tail.
- This run has ALL fixes below, no further native builds/probes should run
  during it unless a new actual issue requires investigation.
- WSL distro STGPlanner-Ubuntu20 root, Noetic, software Gazebo GUI=false.

## Completed real data

- `repair_formal_fael_01`: **1017.008 sim s**, 1022.100535842 wall s,
  **7426.72m2 / 7790 = 95.3365854%**, **1351.931156m**, 6784 nonempty/11empty,
  errors=[], all sensor/stop/park checks passed. First final run for FAEL.
- `repair_formal_gbp2_01`: cache-only intermediate failed to progress beyond
  **41.7561%**, intentionally stopped at1121.225s /1470.782m, reason
  process_exit:native_planner. interruption.json + native_source_manifest.json
  prove deliberate diagnostic stop and exact old binary/source versions.
- `repair_formal_gbp2_02`: cache+sensing-height intermediate also plateaued,
  **41.21181%**,1234.225s /1571.129677m. Intentionally stopped native launch;
  harness health check observed that before process exit so finish_reason is
  **native_node_unresponsive**. interruption.json UTC04:36:17 proves deliberate
  stop; stop/zero-command/drift all passed. Do not misrepresent as spontaneous hang.
- `repair_pilot_gbp2_01`: cache-only600s38.37% nonformal; retain separately.
- Original formal_fael_01 1600.039s41.2775%571.339m, stationary1184.878s;
  formal_gbp2_01 1600.044s41.1789%1945.54m, moving loops. Old evidence immutable.

## Native source repairs already compiled & running in _03

`work/apply_progress_repairs.py` -> D root copy, writes actual /opt workspaces:
- FAEL4files: remove irreversible history frontier blacklist and premature
  near-viewpoint frontier deletion; recheck XY neighbours; don't assign frontier
  to <=1m viewpoints later excluded by tour selector; refresh road graph before
  selection; use correct graph arg; exclude unreachable TSP points and reject
  disconnected segments; diagnostic FAEL_PROGRESS.
- GBP2 3files:
  1 planner_common/src/voxblox/voxblox_alt_impl.cpp: caches width,height (was
    height,width) and all x+1 column guards. **Actual scan73x6=438 endpoints**,
    synthetic72x6 earlier had330 aliases; FINAL actual73x6 regression335 aliases
    old /0 fixed. Don't claim actual72x6.
  2 gbplanner/src/rrg.cpp: ground gain state .7 projection -> .456 physical
    reference, correct yaw-rotated sensor origin and endpoints (two gain funcs).
    **Critical projectSample fallback bug**: side rays start .5m higher but old
    returned full distance without subtracting delta.z; projects valid floor
    target to z.20 instead of.70. Fixed both discrete/interpolated returns.
    Also time_to_target + auto_homing_enable ? time_to_home : 0 precedence
    corrected in TWO global-time expressions.
  3 planner_common/src/params.cpp: TWO Lidar endpoint generators use cos(dv)
    for x/y; original ray length12.3954 despite configured max12; corrected12.
    Camera code untouched. No thresholds/weights/controller/metric changed.
- Full build42.6s all18 packages succeeded, no warnings. Logs
  progress_build_gbp2_core_stdout.log; previous frame and cache stdout preserved.
- 7 source before/after/patch and compiled-lib SHA256 in
  D:/STGPlanner/benchmarks/progress_repairs/manifest.json, freshly captured before_03.
- FAEL binary unchanged from successful run. Helpers source + compile hashes final.

## Tests passed

- ray_cache_regression.json5checks actual73x6.
- fael_frontier_regression.json2checks invokes real FAEL class. Fixture must
  populate full sibling groups because existing UFOMap leaf query returns parent
  aggregate; shared UFOMap/metric intentionally unchanged.
- gain_frame_regression.json3checks extracted actual helpers + both callsites.
- gbp_core_regression.json10checks actual extracted native projectSample and
  expressions, controlled map queries: old discrete.20/interp.18 -> fixed.70;
  central.70 preserved; unknown remains unknown; outbound120/home80 old80/80
  -> fixed200/120; raynorm12.3954 ->12; both Lidar generators wired.
- New standalone regression wrapper refuses while FAEL lib active to avoid
  constructor truncating upstream auxiliary txt. Uses separate11312/wall clock,
  skips compilation if binary fresh; rerun after FAEL stopped also passed.
- rollback_progress_repairs.py dry run passed, default only checks, --apply
  refuses active native libs and unrecorded edits, restores source then rebuild.

## Diagnostic native-map replay evidence

- root gbp_gain_snapshot.vxblx =32,386,211 bytes, real native TSDF snapshot from
  cache-only attempt around~900s. gbp_gain_positions.txt31 actual visited XY.
- **gbp_gain_probe.json is FROZEN LEGACY FRUSTUM evidence**: actual438 rays,
  configured12/maxgenerated12.3954. At31visited XY unknown average136.7097
  atz.456 vs251.3871 atz.7; both heights classify0frontiers! Thus evidence of
  inflated gain, not sole proof of whole loop cause. Range-clipped averages
 112.0323 vs218.4839. Preserve this file.
- **gbp_gain_probe_calibrated.json** freshly run before_03 using rebuilt native
  library on same saved map: maxray12, same73x6. Need include in final validation.
- run_gbp_gain_probe.sh now defaults output CALIBRATED filename, own11312 master,
  loads current unchanged gbp2+voxblox config, uses public sensor API. Avoid
  overwriting frozen old evidence. It never plans/drives robot.

## Git checkpoint ALREADY PUSHED

Repo D:/STGPlanner/catkin_ws/src/STGPlanner, private
https://github.com/y-ii-ii/STGPlanner-reproduction
Branch **fix/fael-gbp2-progress**, checkpoint **11afc7d** (get full hash if needed),
55files36207insertions, commit message 'fix: preserve verified native exploration
repairs before final long run'. Pushed successfully via GitGCM with stale proxy
unset: git -c http.proxy= -c https.proxy= ...push.
Contains native before/after/patches,17scripts, regressions and completed/interrupted
result JSON. **No final report/long result tag yet.** Native archive README says
pending final run, must update on release. Source credential scan55files passed,
git diff --cached --check passed after cleaning Python triple-literal trailing
space WITHOUT changing native output (offline transform SHA confirmed).

Protected refs MUST stay unchanged:
main + repro-baseline-2026-10-26 = dfc712982891f29c266083d7efad72ad48e730a2
benchmark/scene4-baselines + scene4-baselines-2026-10-27 =9dec3c45184259a0d68e3dfe066040966d807aed
Final new tag planned scene4-progress-fix-2026-10-27; not created yet.
.gitattributes new evidence and native archive -text/whitespace exceptions,
/.gitattributes text eol=lf added; old files unchanged.

## Remaining work

1 Observe_03 past41% and complete bounded long test. If still actually plateaued,
   investigate supported code/geometry causes, do not manufacture improvement by
   changing metric/gain thresholds or substitute an unlabelled new algorithm.
2 **Update draft scripts from final GBP2_02 to _03 before using**:
   work/analyze_progress.py currently final path_02, includes only first
   intermediate, must add second intentional-stop metadata (reason may
   native_node_unresponsive) and gbp_core_regression + calibrated probe checks.
   plot_progress.py currently after_02, third curve cache-only_01; add height-only_02
   diagnostic and final_03. stage_progress.py/package_progress.py add_03 + core
   regression/calibrated replay/source stop script and newer build logs.
   make_progress_report.py draft describes height-only_02 as final; update to_03,
   add projection, spherical rays and time-budget fixes + actual final results.
3 Run analyzer once real result exists; protocol manifest37ish files unchanged
   in repo AND actualDroot checked; native7sources/3libs vs pre_03manifest. Keep
   I/O validation separate from exploration95% goal. If GBP2censored, say so.
4 Generate actual charts using Linuxmatplotlib (full hex colours; round grid
   indices np.rint). Report Markdown Windows make_progress_report.py --output
   outputs; inspect actual PNG via view_image. Pandoc installed Windows path
   <Windows-user-profile>/AppData/Local/Pandoc/pandoc.exe standalone/embedresources
   with work/report-style.css and resource-path outputs. Update existing two
   report entrypoints +README using work/update_progress_docs.py. Source archive
   README currently pending; update final status.
5 stage_progress.py collects deterministic gzip native logs/CSV, maps +metrics,
   native snapshotgzip and manifest; preserve old evidence/scene4-baselines.
6 Commit completed reports/evidence, push same repair branch, annotate final new
   tag, push. verify_progress_remote.py uses credentials in memory, checks private,
   account, all protectedrefs, newtag. Fresh clone into work and verify every new
   evidence/source manifest SHA. Need implement/execute fresh-clone verification.
7 New bundle outputs/STGPlanner-scene4-progress-fix.bundle; new ZIP
   Scene4探索修复材料.zip via work/package_progress.py, embeds raw before+after,
   docs/code/evidence/bundle/remote receipts. No old archive overwritten. Create
   delivery hashes, Gitbundle verify, ZIPtest. Final outputs links ABSOLUTE only.
8 Final Chinese concise actual before/after, which bugs fixed, long time/limits,
   report link/private branch link, no strict paper5-run reproduction claim.

All user-facing outputs remain OLD baseline as of checkpoint; new report drafts
only in work. Final must finish actual tests/reports/upload, not stop at source backup.

## NEWER STATE at13:26:32 CST (overrides active-run section above)

**_03 FINISHED at2400.032s**, wall2413.909985s, area3252.96m2,
**41.7581515%**,2840.573479m, planner states0:333 /3:84, all sensor/stop/park
checks true, no coverage completion. native_source_manifest.json copied into
results/repair_formal_gbp2_03 BEFORE any future source change. WSL terminated.
Do NOT call this a successful GBP2 repair: we explicitly told user it still failed.

**Active NOW: offline native RRG controlled probe**, Windows wsl PID242352,
`logs/offline_rrg_probe.log/.err`, script run_offline_rrg_probe.sh creates only
its own11312master and REAL gbplanner_node processes (no Gazebo/robot). Uses
frozen `gbp_ground_snapshot.vxblx` and pose(18.4979,55.4525,.456), fresh native
process per query, 3queries each500 vs2000 vertices; scales edges/loops4x for2000.
Returns actual native service paths/status/wall time and corridor_advance bool.
Output root offline_rrg_probe.json. Need inspect outcomes; may expose sampling
restriction or native readiness issues. Sources already in work andDroot.

New diagnostics (NO algorithm source changes made for them):
- `prepare_ground_map_probe.py`, run_ground_map_probe.sh: saved current_03 native
  map at~13:02 and generated extracted actual projectSample replay C++ in/opt.
  Snapshot `gbp_ground_snapshot.vxblx`, contextJSON,198grid positionsX17.5..20,
  Y52..68, output `gbp_ground_probe.json`. Native bbox[1,.8,.6]. **All198 ground
  queries hit ground**,125airfree/boxfree,38airoccupied/boxoccupied,
 28airfree/boxoccupied,6airunknown/boxoccupied,1airfree/boxunknown. Continuous
  FREE corridor X17.5..19 Y52..66. **Ground-unknown hypothesis disproved.**
- `adaptive_bound_probe.cpp` /run_adaptive_bound_probe.sh REAL AdaptiveObb on
  same saved map, output `gbp_adaptive_bound_before.json`. All six poses have
  root_inside_xy=true; actual door(18.4979,55.4525,.7) AND corridor pose18.5,60
  both include target18.5,64,.7. **OBB excluding root/door hypothesis disproved.**
  Do not blindly change OBB/assume-flat-floor based on earlier speculation.
  NativeAdaptiveObb destructor declared but undefined: probe uses new pointer,
  matching upstream Rrg, avoids nonexistent stack destructor; no native edit.
- Work/progress_diagnostic.png inspected: recorded FAEL95% map +oldGBP track +
  current_03 track. GBP stays left wing, FAEL goes through narrow connector
  around X18.5,Y55→66 then east into right wing. Actual connector free in map.

**New confirmed API/end condition issue**:
_03 native log after~900–1100s repeatedly says Currently have0frontiers and
'--> Calling HOMING instead'. But Gbplanner::plannerServiceCallback always
sets response.status=kRepositioning(3) after runGlobalPlanner, even when that
function latched homing_engaged_=true and returned HOMING path! Driver keeps
requesting plans after home, generating repeat exploration/homing loops.
rrg.h private homing_engaged_, NO current public accessor. Existing driver GBP
branch does NOT handle status2 at all: executes path, waits up to90wall, loops.
Need fix native status propagation and native-homing handling in adapter to stop
at legitimate native end (record BELOW95 as incomplete, never success). This
may require driver protocol4 and explicit before/after/hash allowlist; old common
physics/coverage/stop implementation must remain unchanged. No such edits yet.
Current callback is gbplanner/src/gbplanner.cpp aroundevaluateGraph NOT_OK,
runGlobalPlanner branch blindlyres.status3; add accessor inrrg.h +sticky homing
service branch orproperres.status2. Consider source contract tests thenlongrun.

Other source observations, not yet acted upon:
- GraphManager::updateVertexTypeInRange indiscriminately marks nearby<=3m
  kVisited (calledRrgsetState aftereach1m). addFrontiers also rejects newvalid
  frontier within3m of robot_state_hist. Occlusion could suppress doorway
  viewpoint before actually reaching it. Need measured support if changing.
- Original upstream SMB default ALSO500nodes, uniformXYZ andfrontier threshold
  .05. Native frontiers percent .05 can miss narrow-opening gains; do not change
  thresholds arbitrarily. Frozen-map controlled services should test density first.
- Do not add unlabelled new planner / known-floor priors merely to force95%.

Draft scripts HAVE since been updated (older remaining-work warning stale):
- work/progress_trials.json explicit selects fael_01,gbp2_03, intermediate01/02.
  CopiedDroot. analyze_progress.py reads selection, includes all20unitchecks,
  calibrated native probe geometry, intermediate manual-stop metadata allowing
  process_exit ORnative_node_unresponsive whenexplicitinterruption exists.
- plot_progress.py reads selection, includes both intermediate curves; finalmaps
  selected_03. stage_progress.py/package_progress.py now selection-driven and
  include_03/core/calibrated data/new logs. Need add new ground/bounds/offline
  probes to final evidence package, plus any subsequent actual fix version.
- make_progress_report.py updated narrative tocore3fixes +_03final selection,
  but currently doesn't yet mention_03FAILED orconfirmedAPIhoming. Mustrewrite
  once final work done. update_progress_docs.py updates pending native README.
- Source checkpoint Git11afc7d remains ONLY pushed newcommit; later workscript
  refinements still outsideRepo until finalstage; no finaltag ornewoutputs yet.
