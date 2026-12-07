import copy,json,math,os,shutil,subprocess
import xml.etree.ElementTree as E
from common_a import *

def save(p,tree):p.write_text(E.tostring(tree,encoding='unicode'))
def sandbox(folder,ref):
    for name in ['ros_home','diagnostics/exploration_data','diagnostics/vis2']:(folder/name).mkdir(parents=True)
    package=folder/'sandbox/stgp_planner/planner';package.mkdir(parents=True)
    shutil.copy2(ref/'robot_1/sandbox/stgp_planner/planner/package.xml',package/'package.xml')
    (folder/'sandbox/files').symlink_to(folder/'diagnostics',target_is_directory=True)
    return package.parent
def param(node,name,value):
    p=node.find('param[@name="'+name+'"]')
    if p is None:p=E.SubElement(node,'param',name=name)
    p.set('value',str(value))
def prepare(i):
    assert_idle();limits=json.loads(LIMITS.read_text());assert not limits['attempts']
    ref=ROOT/'benchmarks/results'/('dual_stgp_20261029_s3_06' if i==4 else 'dual_stgp_20261029_s3_05')
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s3_acceptance_%02d'%(i+6));out.mkdir(exist_ok=False);frozen=out/'frozen';frozen.mkdir()
    for p in (ref/'frozen').iterdir():
        if p.is_file() and '--' not in p.name:shutil.copy2(p,frozen/p.name)
    scenario=limits['case_order'][i-1];swapped=i in [2,3]
    starts={'robot_1':[1.2 if swapped else -1.2,-6.,math.pi/2],'robot_2':[-1.2 if swapped else 1.2,-6.,math.pi/2]}
    if i==4:starts={'robot_1':[-6.,0.,0.],'robot_2':[6.,0.,math.pi]}
    for name in ['simulation','stack','mapping']:
        p=frozen/(name+'.launch');tree=E.fromstring(p.read_text().replace(str(ref),str(out)))
        if name=='simulation':
            for r,(x,y,yaw) in starts.items():tree.find('group[@ns="'+r+'"]/node[@name="spawn"]').set('args',f'-urdf -model {r} -param robot_description -x {x} -y {y} -z .20 -Y {yaw}')
        elif name=='stack':
            gate=tree.find('node[@name="s3_safety_gate"]');gate.set('pkg','team_s3_acceptance');gate.set('type','safety_gate_a.py')
            for r,(x,y,yaw) in starts.items():
                group=tree.find('group[@ns="'+r+'"]');group.find('node[@name="map_to_world"]').set('args',f'{x} {y} .456 {yaw} 0 0 world {r}/map 10')
                package=sandbox(out/r,ref)
                for node in group.findall('node'):
                    if node.get('pkg')=='path_execution':param(node,'reach_dist_thres','.5')
                    if node.get('name')=='terrainAnalysis':param(node,'decayTime','.75');param(node,'noDecayDis','0')
                    for env in node.findall('env'):
                        if env.get('name')=='ROS_PACKAGE_PATH':env.set('value',str(package)+':'+os.environ['ROS_PACKAGE_PATH'])
        else:
            for group in tree.findall('group'):
                r=group.get('ns');native=group.find('node[@name="s2_native"]');native.set('pkg','team_s3_acceptance');native.set('type','s3a_native_map');param(native,'planning_xy','false')
                fine=copy.deepcopy(native);fine.set('name','s3a_planning');param(fine,'planning_xy','true');param(fine,'UFOMap/resolution','.1');param(fine,'output_directory',out/r/'s3a_planning')
                for remap in list(fine.findall('remap')):
                    if remap.get('from','').startswith('/benchmark/'):fine.remove(remap)
                group.append(fine)
                for node in group.findall('node'):
                    package=sandbox(out/r/node.get('name'),ref);param(node,'boot',out.name)
                    for env in node.findall('env'):
                        if env.get('name')=='ROS_PACKAGE_PATH':env.set('value',str(package)+':'+os.environ['ROS_PACKAGE_PATH'])
                        if env.get('name')=='ROS_HOME':env.set('value',str(out/r/node.get('name')/'ros_home'))
            mapper=tree.find('node[@name="team_s2"]');mapper.set('pkg','team_s3_acceptance');mapper.set('type','mapping_a.py')
            for j,r in enumerate(['robot_1','robot_2'],1):
                for key,value in zip(['x'+str(j),'y'+str(j),'yaw'+str(j)],starts[r]):param(mapper,key,value)
        save(p,tree)
    executables=json.loads((frozen/'executables.json').read_text())
    newpaths={'path_execution/path_execution_node':'/opt/stgplanner/dual_robot_s3_acceptance_ws/devel/lib/path_execution/path_execution_node','path_execution_library':'/opt/stgplanner/dual_robot_s3_acceptance_ws/devel/lib/libpath_execution.so','s3a_native_map':'/opt/stgplanner/dual_robot_s3_acceptance/bin/s3a_native_map'}
    for key,path in newpaths.items():executables[key]=dict(path=str(Path(path).resolve()),sha256=sha(Path(path)))
    dump(frozen/'executables.json',executables)
    for name in ['simulation','stack','mapping']:
        for flag in ['--nodes','--dump-params']:
            proc=subprocess.run(['roslaunch',flag,str(frozen/(name+'.launch'))],capture_output=True,text=True,timeout=30)
            (frozen/(name+flag+'.txt')).write_text(proc.stdout+'\n'+proc.stderr);assert proc.returncode==0,proc.stderr
    oldmanifest=json.loads((ref/'manifest.json').read_text())
    assert sha(frozen/'two_branch.world')==sha(ref/'frozen/two_branch.world')
    dump(out/'manifest.json',dict(index=i,global_S3_index=i+6,stage='S3_supplemental',case=scenario,scenario=scenario,mode='static' if i<=2 else 'p0' if i==3 else 'directed',starts=starts,robot_count=2,bounds=[-19,19,-11,4] if i<4 else [-13,13,-4,4],world_clock_origin_s=0,max_sim_seconds=600,max_wall_seconds=600,reference=str(ref),world_evaluation_only=oldmanifest['world_evaluation_only'],planning_resolution_m=.1,score_resolution_m=.4,safety_inflation_radius_m=.65,state_method='actual_leaf_iterator',case_functional_target='both robots execute observed frontier gateways covering opposing branches; active stopped-owner handoff in case 3; serialized physical crossing in case 4',frozen_sha256={str(p.relative_to(out)):sha(p) for p in frozen.iterdir() if p.is_file()}))
    print('prepared '+str(out),flush=True)
if __name__=='__main__':
    for i in range(1,5):prepare(i)
