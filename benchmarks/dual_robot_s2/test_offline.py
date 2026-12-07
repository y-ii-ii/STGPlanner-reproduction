#!/usr/bin/env python3
import copy,json,math,unittest
from pathlib import Path
import numpy as np
from map_core import Fusion,transform,grid,peer_keep
def msg(source,cells,seq=1):return dict(schema=1,source=source,boot='offline',seq=seq,frame='world',origin=[0,0,0],resolution=.4,pose_epoch=1,cells=cells)
class Checks(unittest.TestCase):
    def test_partial_union(self):
        f=Fusion();f.ingest(msg('robot_1',[[i,0,0,1] for i in range(100)]));f.ingest(msg('robot_2',[[i,0,0,1] for i in range(60,160)]))
        m=f.metrics();self.assertEqual(m['union_cells'],160);self.assertEqual(m['overlap_cells'],40);self.assertAlmostEqual(m['union_area_m2'],25.6);self.assertEqual(m['naive_sum_area_m2'],32)
    def test_duplicate_and_stale(self):
        f=Fusion();m=msg('robot_1',[[0,0,0,1]],2);f.ingest(m);before=f.fused();self.assertEqual(f.ingest(m),'duplicate');old=copy.deepcopy(m);old['seq']=1;old['cells']=[];self.assertEqual(f.ingest(old),'stale');self.assertEqual(f.fused(),before)
    def test_same_version_corruption(self):
        f=Fusion();m=msg('robot_1',[[0,0,0,1]]);f.ingest(m);m['cells'][0][-1]=2;self.assertEqual(f.ingest(m),'rejected');self.assertEqual(f.fused()[(0,0,0)][0],1)
    def test_replace_source_not_accumulate(self):
        f=Fusion();f.ingest(msg('robot_1',[[0,0,0,2]]));f.ingest(msg('robot_1',[[1,0,0,1]],2));self.assertNotIn((0,0,0),f.fused());self.assertEqual(f.metrics()['union_cells'],1)
    def test_unknown_and_conflict(self):
        f=Fusion();f.ingest(msg('robot_1',[[0,0,0,1],[1,0,0,1]]));f.ingest(msg('robot_2',[[0,0,0,0],[1,0,0,2]]));self.assertEqual(f.fused()[(0,0,0)],(1,0));self.assertEqual(f.fused()[(1,0,0)],(2,1))
    def test_identity_rejections(self):
        for key,value in [('frame','other'),('origin',[1,0,0]),('resolution',.2),('pose_epoch',2),('source','robot_3')]:
            f=Fusion();m=msg('robot_1',[]);m[key]=value;self.assertEqual(f.ingest(m),'rejected')
        f=Fusion();m=msg('robot_1',[]);f.ingest(m);m['boot']='other';m['seq']=2;self.assertEqual(f.ingest(m),'rejected')
    def test_negative_and_plane(self):
        np.testing.assert_array_equal(grid([[-.001,-.4,.2],[-.401,.399,.4]]),[[-1,-1,0],[-2,0,1]])
        f=Fusion();f.ingest(msg('robot_1',[[-1,-1,0,1],[-1,-1,-1,2],[-2,0,1,2]]));self.assertEqual(f.metrics()['union_cells'],1)
    def test_se3(self):
        for yaw in [math.pi/2,.37,-1.2]:
            q=[0,0,math.sin(yaw/2),math.cos(yaw/2)];p=np.array([[1.,0,0],[-1.,2,3]]);t=[2,-3,.456];w=transform(p,t,q);back=transform(w-t,[0,0,0],[0,0,-q[2],q[3]]);np.testing.assert_allclose(back,p,atol=1e-12)
        np.testing.assert_allclose(transform([[1,0,0]],[0,3,.456],[0,0,2**-.5,2**-.5]),[[0,4,.456]],atol=1e-12)
    def test_peer_mask_no_synthetic_points(self):
        peer=dict(stamp=10,position=[0,3,0],yaw=math.pi/2);p=np.array([[0,3,.4],[0,4,.4],[.6,3,.4],[0,3,1.]])
        keep,fresh=peer_keep(p,peer,10.1);self.assertTrue(fresh);np.testing.assert_array_equal(keep,[False,True,True,True]);self.assertEqual(len(p[keep]),3)
        keep,fresh=peer_keep(p,peer,11);self.assertFalse(fresh);self.assertTrue(keep.all())
    def test_malformed_and_bad_quaternion(self):
        f=Fusion();self.assertEqual(f.ingest(msg('robot_1',[[0,0,0,3]])),'rejected');self.assertEqual(f.ingest(msg('robot_1',[[0,0,0,1],[0,0,0,2]])),'rejected')
        with self.assertRaises(ValueError):transform([[0,0,0]],[0,0,0],[0,0,0,0])
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Checks);r=unittest.TextTestRunner(verbosity=2).run(suite)
    path=Path('/mnt/d/STGPlanner/codex/outputs/dual_robot_s2_20261029/offline_checks.json');path.write_text(json.dumps(dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),passed=r.wasSuccessful(),native_replay=False,new_simulations_started=0),indent=2))
    raise SystemExit(0 if r.wasSuccessful() else 1)
