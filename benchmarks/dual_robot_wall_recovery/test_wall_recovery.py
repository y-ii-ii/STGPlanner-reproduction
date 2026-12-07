import unittest,math,json,gzip,tempfile,ast,threading,time,io,importlib.util
from types import SimpleNamespace
from contacts import ContactMonitor
from event_writer import EventWriter
from pathlib import Path
import numpy as np
from static_guard import StaticObstacleGuard
from recovery import RecoverySupervisor
from kinematics import Kinematics
from safety_recorder import SafetyRecorder
from test_static_guard import grid
class WallRecovery(unittest.TestCase):
 def test_physical_stationarity_enters_recovery_despite_admitted_rotation(self):
  c=RecoverySupervisor()
  for t in range(8):self.assertFalse(c.observe(t,(.01*math.sin(t),0,t*.2),True))
  self.assertTrue(c.observe(8,(0,0,1.6),True));self.assertEqual(c.mode,'BRAKE');self.assertEqual(c.windows,1)
 def test_normal_translation_and_peer_yield_do_not_trigger_physical_recovery(self):
  for peer in [False,True]:
   c=RecoverySupervisor()
   for t in range(20):self.assertFalse(c.observe(t,(t*.5 if not peer else 0,0,0),True,peer))
 def test_inactive_standby_does_not_count_as_execution_stall(self):
  c=RecoverySupervisor();c.observe(0,(0,0,0),True)
  for t in range(1,8):self.assertFalse(c.observe(t,(0,0,0),False))
  self.assertFalse(c.observe(8,(0,0,0),True));self.assertTrue(c.observe(15,(0,0,0),True))
 def test_recovery_is_bounded_without_success(self):
  c=RecoverySupervisor();c.observe(0,(0,0,0),True);c.observe(8,(0,0,0),True);self.assertFalse(c.observe(16,(0,0,0),True));self.assertEqual(c.failures,1)
 def test_wall_escape_uses_previous_executed_direction(self):
  c=RecoverySupervisor();c.observe(0,(1.2,0,math.pi),True);c.observe(1,(.6,0,math.pi),True);c.observe(9,(.6,0,math.pi),True);c.observe(9.7,(.6,0,math.pi),True)
  g=grid([(0,y) for y in np.arange(-1,1,.1)]);a=StaticObstacleGuard();v,w=c.proposal(9.7,0,(.6,0,math.pi),a,g,(0,0));self.assertLess(v,0);self.assertTrue(a.safe(0,(.6,0,math.pi),(v,w),g))
  self.assertFalse(c.observe(11,(1.16,0,math.pi),True));self.assertEqual(c.successes,1)
 def test_no_arbitrary_spin_when_no_clearance_improvement(self):
  c=RecoverySupervisor();c.observe(0,(0,0,0),True);c.observe(8,(0,0,0),True);c.observe(9,(0,0,0),True);self.assertEqual(c.proposal(9,0,(0,0,0),StaticObstacleGuard(),grid()),(0,0))
 def test_repeated_odometry_samples_do_not_instantly_zero_velocity(self):
  k=Kinematics();k.update(0,(0,0,0));k.update(.1,(.2,0,.2));v,w=k.update(.12,(.2,0,.2));self.assertGreater(v,1.5);self.assertGreater(w,1.5)
  for j in range(13,60):v,w=k.update(j*.01,(.2,0,.2))
  self.assertAlmostEqual(v,0);self.assertAlmostEqual(w,0)
 def test_angular_velocity_not_clipped_to_old_1p5_limit(self):
  k=Kinematics();k.update(0,(0,0,0));v,w=k.update(.1,(0,0,.3));self.assertAlmostEqual(w,3.)
 def test_cloud_wall_is_retained_before_terrain_classification(self):
  a=StaticObstacleGuard();g=grid(value=-1);self.assertTrue(a.safe(0,(0,0,0),(2,0),g))
  wall=np.array([[1.6,y,.45] for y in np.arange(-1,1,.075)]);a.observe_cloud(0,wall,1,(0,0,.06,0));self.assertFalse(a.safe(0,(0,0,0),(2,0),g));self.assertTrue(a.safe(1,(0,0,0),(2,0),g))
 def test_floor_self_and_nonfinite_cloud_points_not_wall(self):
  a=StaticObstacleGuard();v=a.observe_cloud(0,np.array([[1,0,.01],[.1,0,.3],[float('nan'),0,.4],[1,0,2]]),1,(0,0,.06,0));self.assertEqual(v['points'],[]);self.assertEqual(a.choose(0,(0,0,0),(2,0),grid()),(2,0))
 def test_retained_raw_cloud_does_not_close_observed_door(self):
  a=StaticObstacleGuard();wall=np.array([[2,y,.45] for y in np.arange(-2,2,.05) if abs(y)>.8]);a.observe_cloud(0,wall,1,(0,0,.06,0));self.assertTrue(a.safe(0,(0,0,0),(.5,0),grid()))
 def test_observation_snapshot_is_fixed_for_one_admission_frame(self):
  a=StaticObstacleGuard();g=grid(value=-1);a.begin_frame();self.assertTrue(a.safe(0,(0,0,0),(2,0),g))
  a.observe_cloud(0,np.array([[1.5,y,.45] for y in np.arange(-1,1,.075)]),1,(0,0,.06,0));self.assertTrue(a.safe(0,(0,0,0),(2,0),g));a.end_frame();a.begin_frame();self.assertFalse(a.safe(0,(0,0,0),(2,0),g));a.end_frame()
 def test_event_disk_latency_does_not_block_event_submission(self):
  gate=threading.Event()
  class Slow:
   def write(self,s):gate.wait(1.)
   def flush(self):pass
  w=EventWriter(Slow());t=time.monotonic();w.put({'kind':'test'});self.assertLess(time.monotonic()-t,.05);gate.set();self.assertTrue(w.flush());self.assertTrue(w.close())
 def test_contact_parser_preserves_all_pairs_and_wall_contacts(self):
  lines=['    position { x: 1.0 }\n']*1000+['collision1: "robot_1::wheel"\n','collision2: "ground_plane::collision"\n','collision1: "robot_2::chassis"\n','collision2: "wall::collision"\n','collision1: "object::one" collision2: "object::two"\n']
  oldpath=Path('/mnt/d/STGPlanner/benchmarks/results/wall_recovery_scene4_20261105_01_dual/implementation/contacts.py');spec=importlib.util.spec_from_file_location('frozen_contact_parser',oldpath);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
  results=[]
  for cls in [old.ContactMonitor,ContactMonitor]:
   o=cls.__new__(cls);o.pairs=0;o.ground=0;o.non_ground=[];o.proc=SimpleNamespace(stdout=lines);o.read();results.append((o.pairs,o.ground,o.non_ground))
  self.assertEqual(results[0],results[1]);self.assertEqual(results[1],(3,1,[['robot_2::chassis','wall::collision']]))
 def test_physical_recovery_keeps_native_planning_alive_without_executing_paths(self):
  s=(Path(__file__).parent/'run.py').read_text();tree=ast.parse(s);driver=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='driver');loop=next(n for n in ast.walk(driver) if isinstance(n,ast.While));entry=next(n for n in loop.body if isinstance(n,ast.If));self.assertFalse(any(isinstance(n,(ast.Continue,ast.Return)) for n in ast.walk(ast.Module(body=entry.body,type_ignores=[]))));self.assertIn("if state[r].get('recovery_active',False):continue",s)
 def test_estimator_work_is_bounded_under_physics_rate_callbacks(self):
  k=Kinematics()
  for j in range(1000):v,w=k.update(j*.001,(j*.002,0,0))
  self.assertLessEqual(len(k.samples),22);self.assertAlmostEqual(v,2.,places=6)
 def test_actual_anymsg_callback_updates_after_legacy_physical_variable_shadow(self):
  from gazebo_msgs.msg import ModelStates
  from geometry_msgs.msg import Pose
  tree=ast.parse((Path(__file__).parent/'run.py').read_text());funcs=[next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name) for name in ['physical_state_callback','physical_wire']]
  clock=[1.];state={r:{} for r in ['robot_1','robot_2']};ns=dict(robots=list(state),state=state,math=math,time=SimpleNamespace(monotonic=lambda:clock[0]),ModelStates=ModelStates,last_physical_decode=[-100.],errors_async=[],physical=['legacy initialization shadow'])
  exec(compile(ast.fix_missing_locations(ast.Module(body=funcs,type_ignores=[])),'actual_callback_fixture','exec'),ns)
  def message(x):
   m=ModelStates();m.name=['robot_1','robot_2'];m.pose=[Pose(),Pose()]
   for j,p in enumerate(m.pose):p.position.x=x+j;p.orientation.w=1.
   b=io.BytesIO();m.serialize(b);return SimpleNamespace(_buff=b.getvalue())
  ns['physical_wire'](message(0));self.assertEqual(state['robot_1']['physical'][0],0)
  clock[0]=1.01;ns['physical_wire'](message(3));self.assertEqual(state['robot_1']['physical'][0],0)
  clock[0]=1.021;ns['physical_wire'](message(3));self.assertEqual(state['robot_1']['physical'][0],3);self.assertEqual(state['robot_2']['physical'][0],4);self.assertEqual(ns['errors_async'],[])
 def test_safety_evidence_roundtrip(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'s.gz';r=SafetyRecorder(p);r.put('grids',robot='robot_1',raw={'data':[-1,0,100]});r.put('admission',admitted=[0,.2]);v=r.close();self.assertTrue(v['finished']);self.assertIsNone(v['error']);rows=[json.loads(s) for s in gzip.open(p,'rt')];self.assertEqual(rows[0]['raw']['data'],[-1,0,100]);self.assertEqual(rows[1]['admitted'],[0,.2])
 def test_actual_gate_uses_raw_static_grid_and_unconditional_physical_monitor(self):
  s=(Path(__file__).parent/'run.py').read_text();ast.parse(s);self.assertIn('candidate[i],static_grids[i],measured[i]',s);self.assertIn('mobility[r].observe(',s);self.assertNotIn('sum(abs(v) for v in static_commands[i])<.1',s);self.assertIn("if state[r].get('recovery_active',False)",s);self.assertIn("recorder.put('admission'",s)
if __name__=='__main__':unittest.main()
