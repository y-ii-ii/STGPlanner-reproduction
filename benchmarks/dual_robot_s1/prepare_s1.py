#!/usr/bin/env python3
"""Prepare and statically audit S1. Does not start a ROS master or simulator."""
import argparse, copy, hashlib, json, os, re, shutil, socket, subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path('/mnt/d/STGPlanner')
BASE=ROOT/'catkin_ws/src/STGPlanner'
CODE=Path(__file__).resolve().parent
WORK=ROOT/'codex/work/dual_robot_s1_20261029'
DELIVERY=ROOT/'codex/outputs/dual_robot_s1_20261029'
OWNER='01a18661-03d1-7722-b65f-e6257e8ab382'
OVERLAY=Path('/opt/stgplanner/dual_robot_s1_ws')
LIMITS=ROOT/'codex/DUAL_ROBOT_S1_LIMITS.json'
LOCK=ROOT/'codex/SIMULATION_LOCK.json'
NAMES={'roscore','rosmaster','roslaunch','gzserver','gzclient','localPlanner','pathFollower','path_execution_node','topo_planner_node','gbplanner_node'}
def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def primary_git(*args):
    # Use the repository's Windows Git filters; Linux global autocrlf differs.
    return subprocess.check_output(['/mnt/c/Program Files/Git/cmd/git.exe','-C','D:/STGPlanner/catkin_ws/src/STGPlanner',*args],text=True).strip()
def runtime():
    found=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            args=[a.decode(errors='replace') for a in (p/'cmdline').read_bytes().split(b'\0') if a]
            if {Path(a).name for a in args}&NAMES:found.append({'pid':int(p.name),'args':args})
        except OSError:pass
    ports={}
    for n in (11311,11312,11345):
        with socket.socket() as s:ports[str(n)]=s.connect_ex(('127.0.0.1',n))==0
    return {'processes':found,'ports_in_use':ports}
def assert_idle():
    r=runtime()
    assert not r['processes'] and not any(r['ports_in_use'].values()),r
    l=json.loads(LOCK.read_text())
    assert not l.get('runtime_active'),l
    assert l.get('state') in ('idle','preparing','s1_ready','s1_between_trials','s1_complete','s1_stopped'),l
    if l.get('state') not in ('idle',):assert l['owner_thread']==OWNER,l
    return r
def baseline_files():
    paths=[ROOT/'codex/GBP2_EXPERIMENT_LIMITS.json']
    paths+=list((ROOT/'benchmarks/config').rglob('*'))
    paths+=list((BASE/'files/exploration_data').rglob('*'))
    paths+=list((ROOT/'benchmarks/results').glob('*/result.json'))
    paths += [BASE/'stgp_planner/exploration_manager/worlds/Scene4.world']
    paths += list((Path('/opt/stgplanner/catkin_ws/devel/lib')).glob('*/*'))
    return sorted({p for p in paths if p.is_file()})
def bootstrap():
    assert_idle()
    assert not LIMITS.exists(),'Existing S1 authority must never be reset'
    before={'files':{str(p):sha(p) for p in baseline_files()},'primary_head':primary_git('rev-parse','HEAD'),
            'primary_status':primary_git('status','--porcelain')}
    assert not before['primary_status']
    dump(DELIVERY/'baseline_before.json',before)
    dump(DELIVERY/'simulation_lock_before.json',json.loads(LOCK.read_text()))
    dump(LIMITS,{'scope':'STGPlanner Jackal S1 isolation only','set_by':'explicit_user_request_2026-10-29','owner_thread':OWNER,'max_attempts':4,
                 'max_sim_seconds':180,'max_wall_seconds_including_startup':180,'next_stage_authorized':False,'attempts':[],
                 'case_order':['single_regression','dual_stationary','robot_1_only','robot_2_only_team_stop'],
                 'note':'Every fresh simulator launch attempt consumes one slot, including failures and aborts. No S2 or GBP2 experiments.'})
    old=json.loads(LOCK.read_text())
    old.update(owner_thread=OWNER,method='dual_stgp',trial=None,state='preparing',phase='dual_robot_s1',runtime_active=False,robot_ids=[],
               max_s1_attempts=4,used_s1_attempts=0,s1_next_stage_authorized=False)
    dump(LOCK,old)
    print(json.dumps({'initialized':True,'baseline_files':len(before['files']),'runtime':runtime()}))
def sub(parent,tag,**attrs):return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
def param(n,name,value,typ=None):
    x={'name':name,'value':str(value).lower() if isinstance(value,bool) else str(value)}
    if typ:x['type']=typ
    return ET.SubElement(n,'param',x)
def remaps(n,pairs):
    for a,b in pairs.items():sub(n,'remap',**{'from':a,'to':b})
def save_xml(path,tree):
    if hasattr(ET,'indent'):ET.indent(tree)
    ET.ElementTree(tree).write(str(path),encoding='utf-8',xml_declaration=True)
def urdf(ns,out):
    source=(BASE/'3rdparty/jackal/jackal_description/urdf/jackal.urdf.xacro').read_text()
    source=source.replace('name="namespace" value="jackal"','name="namespace" value="'+ns+'"')
    source=source.replace('$(optenv JACKAL_URDF_EXTRAS empty.urdf)',str(BASE/'3rdparty/jackal/jackal_description/urdf/empty.urdf'))
    xacro_path=out/(ns+'.xacro')
    xacro_path.write_text(source)
    generated=subprocess.run(['rosrun','xacro','xacro',str(xacro_path),'--inorder'],capture_output=True)
    (out/(ns+'_xacro.stderr')).write_bytes(generated.stderr)
    assert generated.returncode==0,generated.stderr.decode(errors='replace')
    raw=generated.stdout
    tree=ET.fromstring(raw);tree.set('name',ns)
    link_names={n.get('name'):n.get('name') if n.get('name').startswith(ns+'/') else ns+'/'+n.get('name') for n in tree.findall('link')}
    joint_names={n.get('name'):n.get('name') if n.get('name').startswith(ns+'/') else ns+'/'+n.get('name') for n in tree.findall('joint')}
    for n in tree.iter():
        if n.tag=='link' and n.get('name') in link_names:n.set('name',link_names[n.get('name')])
        if n.tag=='joint' and n.get('name') in joint_names:n.set('name',joint_names[n.get('name')])
        for attr in ('link','reference'):
            v=n.get(attr)
            if v in link_names:n.set(attr,link_names[v])
            elif v in joint_names:n.set(attr,joint_names[v])
        if n.tag in ('linkName','bodyName') and n.text in link_names:n.text=link_names[n.text]
        if n.tag=='childFrameId' and n.text in link_names:n.text=link_names[n.text]
    for plugin in tree.findall('.//plugin'):
        lib=plugin.get('filename','')
        if lib=='libgazebo_ros_control.so':
            plugin.find('robotNamespace').text='/'+ns
            sub(plugin,'robotParam').text='/'+ns+'/robot_description'
        if 'velodyne' in lib:
            plugin.set('name',ns+'_velodyne_laser')
            plugin.find('robotNamespace').text='/'+ns+'/velodyne'
            # The installed Velodyne plugin resolves this suffix in its robotNamespace.
            plugin.find('frameName').text='VLP_16'
    path=out/(ns+'.urdf');save_xml(path,tree)
    assert all(n.get('name').startswith(ns+'/') for n in tree.findall('link'))
    assert tree.find('.//plugin[@filename="libgazebo_ros_control.so"]/robotNamespace').text=='/'+ns
    assert all(n.find('child').get('link') in link_names.values() for n in tree.findall('joint'))
    return path,tree
def absolute_topics():
    paths=[BASE/'stgp_planner/robot_move/cmu_planner',BASE/'stgp_planner/robot_move/path_execution',BASE/'stgp_planner/sensor_conversion']
    result=set()
    for directory in paths:
        for path in directory.rglob('*.cpp'):
            for s in re.findall(r'"(/[^"]+)"',path.read_text(errors='replace')):
                if re.fullmatch(r'/[A-Za-z_][A-Za-z0-9_/]*',s):result.add(s)
    return sorted(result-{'/tf','/tf_static','/clock','/rosout','/rosout_agg'})
def make_case(index):
    import yaml
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_%02d'%index)
    if out.exists():
        assert not (out/'manifest.json').exists() and not (out/'events.jsonl').exists(),'Never overwrite prepared or attempted trials'
    out.mkdir(parents=True,exist_ok=True)
    frozen=out/'frozen';frozen.mkdir(exist_ok=True)
    count=1 if index==1 else 2
    sim=ET.Element('launch')
    param(sim,'/use_sim_time',True)
    incl=sub(sim,'include',file='$(find gazebo_ros)/launch/empty_world.launch')
    for k,v in {'world_name':str(BASE/'stgp_planner/exploration_manager/worlds/Scene4.world'),'gui':'false','headless':'true','paused':'false','use_sim_time':'true'}.items():sub(incl,'arg',name=k,value=v)
    stack=ET.Element('launch')
    for robot in range(1,count+1):
        ns='robot_'+str(robot);rout=out/ns;rout.mkdir(exist_ok=True)
        (rout/'ros_home').mkdir(exist_ok=True)
        for folder in ['diagnostics/exploration_data','diagnostics/vis2']:(rout/folder).mkdir(parents=True,exist_ok=True)
        package=rout/'sandbox/stgp_planner/planner';package.mkdir(parents=True,exist_ok=True)
        shutil.copy2(BASE/'stgp_planner/planner/package.xml',package/'package.xml')
        if not (rout/'sandbox/files').exists():(rout/'sandbox/files').symlink_to(rout/'diagnostics',target_is_directory=True)
        path,model=urdf(ns,frozen)
        x=0.;y=0. if robot==1 else 3.
        g=sub(sim,'group',ns=ns)
        sub(g,'param',name='robot_description',textfile=path)
        controllers=yaml.safe_load((BASE/'3rdparty/jackal/jackal_control/config/control.yaml').read_text())
        ctl=controllers['jackal_velocity_controller']
        for key in ['left_wheel','right_wheel']:ctl[key]=[ns+'/'+n for n in ctl[key]]
        ctl.update(base_frame_id=ns+'/base_link',odom_frame_id=ns+'/wheel_odom',enable_odom_tf=False)
        ctl['linear']['x']['max_velocity']=1.
        controlfile=frozen/(ns+'_controllers.yaml');controlfile.write_text(yaml.safe_dump(controllers))
        sub(g,'rosparam',command='load',file=controlfile)
        sub(g,'node',pkg='controller_manager',type='spawner',name='controller_spawner',args='jackal_joint_publisher jackal_velocity_controller --timeout 45',output='log')
        mux=sub(g,'node',pkg='twist_mux',type='twist_mux',name='twist_mux',output='log')
        sub(mux,'rosparam',command='load',file=str(BASE/'3rdparty/jackal/jackal_control/config/twist_mux.yaml'))
        remaps(mux,{'cmd_vel_out':'jackal_velocity_controller/cmd_vel','/diagnostics':'/'+ns+'/diagnostics'})
        sub(g,'node',pkg='robot_state_publisher',type='robot_state_publisher',name='robot_state_publisher',output='log')
        sub(g,'node',pkg='gazebo_ros',type='spawn_model',name='spawn',args='-urdf -model '+ns+' -param robot_description -x '+str(x)+' -y '+str(y)+' -z 0.20',output='log')
        group=sub(stack,'group',ns=ns)
        remaps(group,{t:'/'+ns+t for t in absolute_topics()})
        n=sub(group,'node',pkg='sensor_conversion',type='slam_sim_output_node',name='slam_sim_output',output='log',required='true')
        remaps(n,{'odometry':'/'+ns+'/velodyne/gazebo_gt/odometry','point_cloud':'/'+ns+'/velodyne/velodyne_points','odometry_init':'/'+ns+'/laser_odom_init','registered_scan':'/'+ns+'/registered_local_cloud'})
        for k,v in {'frame_id':ns+'/map','child_frame_id':ns+'/sensor','down_voxel_size':.1}.items():param(n,k,v)
        sub(group,'node',pkg='tf',type='static_transform_publisher',name='map_to_world',args=f'{x} {y} 0.456 0 0 0 world {ns}/map 10')
        sub(group,'node',pkg='tf',type='static_transform_publisher',name='sensor_to_base',args=f'0 0 -0.456 0 0 0 {ns}/sensor {ns}/base_link 10')
        n=sub(group,'node',pkg='sensor_conversion',type='sensor_odom_to_world_node',name='sensor_to_world',output='log',required='true')
        remaps(n,{'sensor/sensor_init/odometry':'/'+ns+'/laser_odom_init','sensor/world/odometry':'/'+ns+'/sensor_to_world/odometry','base_link/world/odometry':'/'+ns+'/base_link/odometry'})
        param(n,'world_frame','world');param(n,'target_frame',ns+'/base_link')
        n=sub(group,'node',pkg='sensor_conversion',type='pointcloud_to_map_node',name='registered_cloud_to_world',output='log',required='true')
        remaps(n,{'/input_pointcloud':'/'+ns+'/registered_local_cloud','/transformed_pointcloud':'/'+ns+'/registered_point_cloud'})
        param(n,'source_frame_id',ns+'/map');param(n,'target_frame_id','world')
        terrain=copy.deepcopy(ET.parse(str(ROOT/'benchmarks/config/terrain_static.launch')).getroot().find('node'))
        group.append(terrain)
        for old in terrain.findall('remap'):terrain.remove(old)
        remaps(terrain,{'/state_estimation':'/'+ns+'/sensor_to_world/odometry','/registered_scan':'/'+ns+'/registered_point_cloud'})
        param(terrain,'output_frame','world')
        execute=copy.deepcopy(ET.parse(str(BASE/'stgp_planner/robot_move/path_execution/launch/path_execution.launch')).getroot().find('node'))
        group.append(execute)
        for old in execute.findall('remap'):execute.remove(old)
        remaps(execute,{'odometry':'/'+ns+'/base_link/odometry','terrain_map':'/'+ns+'/traversability_analysis_node/terrain_map','goal':'/'+ns+'/move_base_simple/goal'})
        execute.find('param[@name="local_frame"]').set('value',ns+'/base_link')
        local=ET.parse(str(BASE/'stgp_planner/robot_move/cmu_planner/local_planner/launch/local_planner.launch')).getroot()
        defaults={a.get('name'):a.get('default') for a in local.findall('arg')}
        defaults.update(maxSpeed='1.0',autonomySpeed='1.0')
        for original in local.findall('node'):
            n=copy.deepcopy(original);group.append(n)
            for p in n.findall('param'):
                value=p.get('value','')
                value=re.sub(r'\$\(arg ([^)]+)\)',lambda m:defaults[m.group(1)],value)
                p.set('value',value)
            for old in n.findall('remap'):n.remove(old)
            remaps(n,{'/state_estimation':'/'+ns+'/sensor_to_world/odometry','/registered_scan':'/'+ns+'/registered_point_cloud','/way_point':'/'+ns+'/path_execution_node/look_ahead_goal'})
            if n.get('type')=='localPlanner':param(n,'output_base_frame',ns+'/base_link')
        n=sub(group,'node',pkg='planner',type='topo_planner_node',name='topo_planner_node',output='log',required='true')
        params=yaml.safe_load((BASE/'stgp_planner/planner/resource/topo_planner_Scene4.yaml').read_text())
        params['robot_base_frame_id']=ns+'/base_link';params['UFOMap']['robot_base_frame_id']=ns+'/base_link'
        yamlfile=frozen/(ns+'_planner.yaml');yamlfile.write_text(yaml.safe_dump(params))
        sub(n,'rosparam',command='load',file=yamlfile)
        remaps(n,{'odometry':'/'+ns+'/base_link/odometry','explorer_inited':'/'+ns+'/explorer_node/explorer_inited','point_cloud':'/'+ns+'/velodyne/velodyne_points','sensor_odometry':'/'+ns+'/sensor_to_world/odometry','base_odometry':'/'+ns+'/base_link/odometry','terrain_map':'/'+ns+'/traversability_analysis_node/terrain_map'})
        sub(n,'env',name='ROS_PACKAGE_PATH',value=str(package.parent)+':'+os.environ['ROS_PACKAGE_PATH'])
        sub(n,'env',name='ROS_HOME',value=str(rout/'ros_home'))
    save_xml(frozen/'simulation.launch',sim);save_xml(frozen/'stack.launch',stack)
    # Parse and resolve all launch includes and executable paths WITHOUT starting nodes.
    for name in ['simulation','stack']:
        for flag in ['--nodes','--dump-params']:
            result=subprocess.run(['roslaunch',flag,str(frozen/(name+'.launch'))],capture_output=True,text=True,timeout=30)
            (frozen/(name+flag+'.txt')).write_text(result.stdout+'\n'+result.stderr)
            assert result.returncode==0,result.stderr
    import roslib.packages
    executables={}
    for package,name in [('planner','topo_planner_node'),('local_planner','localPlanner'),('local_planner','pathFollower'),('terrain_analysis','terrainAnalysis'),('path_execution','path_execution_node'),('sensor_conversion','slam_sim_output_node'),('sensor_conversion','sensor_odom_to_world_node'),('sensor_conversion','pointcloud_to_map_node')]:
        found=roslib.packages.find_node(package,name)
        assert found,(package,name)
        binary=Path(found[0]).resolve()
        executables[package+'/'+name]={'path':str(binary),'sha256':sha(binary)}
    assert str(OVERLAY) in executables['local_planner/localPlanner']['path']
    assert str(OVERLAY) in executables['terrain_analysis/terrainAnalysis']['path']
    dump(out/'frozen/executables.json',executables)
    links=[]
    for robot in range(1,count+1):
        ns='robot_'+str(robot);tree=ET.parse(str(frozen/(ns+'.urdf')))
        names={n.get('name') for n in tree.findall('link')}
        assert not set(links)&names,'cross-robot URDF link collision'
        links.extend(names)
        env=os.environ.copy();env['ROS_PACKAGE_PATH']=str(out/ns/'sandbox/stgp_planner')+':'+env['ROS_PACKAGE_PATH'];env['ROS_HOME']=str(out/ns/'ros_home')
        resolved=subprocess.check_output(['rospack','find','planner'],text=True,env=env).strip()
        assert resolved==str(out/ns/'sandbox/stgp_planner/planner'),resolved
    manifest={'stage':'S1','index':index,'case':['single_regression','dual_stationary','robot_1_only','robot_2_only_team_stop'][index-1],
              'robot_count':count,'output':str(out),'prepared':True,'source_dir':str(CODE),'primary_head':'c251037117f67ae0cb87d81f2e81d7bbfbfa4c77',
              'max_sim_seconds':180,'max_wall_seconds':180,'isolation_max_speed_m_s':1.,'frozen_sha256':{str(p.relative_to(out)):sha(p) for p in frozen.rglob('*') if p.is_file()}}
    dump(out/'manifest.json',manifest)
    print(json.dumps({'prepared':str(out),'robots':count,'static_launch_and_urdf_checks':True}),flush=True)
def verify_baseline():
    before=json.loads((DELIVERY/'baseline_before.json').read_text())
    changed=[p for p,h in before['files'].items() if not Path(p).is_file() or sha(Path(p))!=h]
    for p in (BASE/'files/exploration_data').rglob('*'):
        if p.is_file() and str(p) not in before['files']:changed.append(str(p)+' (new baseline diagnostic file)')
    status=primary_git('status','--porcelain')
    return {'all_preserved':not changed and not status,'changed_files':changed,'primary_status':status,'file_count':len(before['files'])}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['bootstrap','prepare','idle','verify']);p.add_argument('--index',type=int)
    a=p.parse_args();WORK.mkdir(parents=True,exist_ok=True);DELIVERY.mkdir(parents=True,exist_ok=True)
    if a.mode=='bootstrap':bootstrap()
    elif a.mode=='prepare':assert_idle();make_case(a.index)
    elif a.mode=='idle':print(json.dumps(assert_idle(),indent=2))
    else:print(json.dumps(verify_baseline(),indent=2))

