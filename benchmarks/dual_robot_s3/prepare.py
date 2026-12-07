import json,shutil,os,math,subprocess,copy
import xml.etree.ElementTree as E
from common import *
REF=ROOT/'benchmarks/results/dual_stgp_20261029_s2_04'
def save(p,root):prior.old.legacy.save_xml(p,root)
def world(path,narrow=False):
    root=E.Element('sdf',version='1.6');w=E.SubElement(root,'world',name='default')
    reference=E.parse(BASE/'stgp_planner/exploration_manager/worlds/Scene4.world')
    w.append(copy.deepcopy(reference.find('world/light')));w.append(copy.deepcopy(reference.find('world/model[@name="ground_plane"]')))
    for plugin in reference.findall('world/plugin'):w.append(copy.deepcopy(plugin))
    E.SubElement(w,'gravity').text='0 0 -9.8';physics=E.SubElement(w,'physics',name='ode',type='ode');E.SubElement(physics,'max_step_size').text='.001';E.SubElement(physics,'real_time_update_rate').text='1000'
    scene=E.SubElement(w,'scene');E.SubElement(scene,'ambient').text='.6 .6 .6 1';E.SubElement(scene,'shadows').text='false'
    boxes=[]
    def box(name,x,y,lx,ly):
        m=E.SubElement(w,'model',name=name);E.SubElement(m,'static').text='true';E.SubElement(m,'pose').text=f'{x} {y} 1.25 0 0 0';link=E.SubElement(m,'link',name='link')
        for kind in ['collision','visual']:
            n=E.SubElement(link,kind,name=kind);g=E.SubElement(n,'geometry');E.SubElement(E.SubElement(g,'box'),'size').text=f'{lx} {ly} 2.5'
            if kind=='visual':mat=E.SubElement(n,'material');E.SubElement(mat,'ambient').text='.55 .60 .68 1';E.SubElement(mat,'diffuse').text='.55 .60 .68 1'
        boxes.append(dict(name=name,center=[x,y],size=[lx,ly]))
    if not narrow:
        for name,x,y,lx,ly in [('top',0,3.15,36.6,.3),('left_end',-18.15,0,.3,6.6),('right_end',18.15,0,.3,6.6),('left_bottom',-10.5,-3.15,15,.3),('right_bottom',10.5,-3.15,15,.3),('stem_left',-3.15,-6.5,.3,7),('stem_right',3.15,-6.5,.3,7),('stem_end',0,-10.15,6.6,.3)]:box(name,x,y,lx,ly)
    else:
        for name,x,y,lx,ly in [('left_end',-12.15,0,.3,6.6),('right_end',12.15,0,.3,6.6),('left_top',-7.5,3.15,9,.3),('left_bottom',-7.5,-3.15,9,.3),('right_top',7.5,3.15,9,.3),('right_bottom',7.5,-3.15,9,.3),('neck_top',0,.90,6.3,.3),('neck_bottom',0,-.90,6.3,.3),('left_shoulder_top',-3.15,1.95,.3,2.1),('left_shoulder_bottom',-3.15,-1.95,.3,2.1),('right_shoulder_top',3.15,1.95,.3,2.1),('right_shoulder_bottom',3.15,-1.95,.3,2.1)]:box(name,x,y,lx,ly)
    save(path,root);return boxes
def sandbox(folder):
    for name in ['ros_home','diagnostics/exploration_data','diagnostics/vis2']:(folder/name).mkdir(parents=True)
    package=folder/'sandbox/stgp_planner/planner';package.mkdir(parents=True);shutil.copy2(REF/'robot_1/sandbox/stgp_planner/planner/package.xml',package/'package.xml');(folder/'sandbox/files').symlink_to(folder/'diagnostics',target_is_directory=True)
    return package.parent
def prepare(i):
    assert_idle();out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s3_%02d'%i);out.mkdir(exist_ok=False);frozen=out/'frozen';frozen.mkdir()
    for p in (REF/'frozen').iterdir():
        if p.is_file() and '--' not in p.name:shutil.copy2(p,frozen/p.name)
    swapped=i in [2,4];starts={'robot_1':[-1.2 if not swapped else 1.2,-6.,math.pi/2],'robot_2':[1.2 if not swapped else -1.2,-6.,math.pi/2]}
    if i>=5:starts={'robot_1':[-6.,0.,0.],'robot_2':[6.,0.,math.pi]}
    boxes=world(frozen/'two_branch.world',i==6)
    for name in ['simulation','stack','mapping']:
        p=frozen/(name+'.launch');tree=E.fromstring(p.read_text().replace(str(REF),str(out)))
        if name=='simulation':
            tree.find('include/arg[@name="world_name"]').set('value',str(frozen/'two_branch.world'))
            for r,(x,y,yaw) in starts.items():
                tree.find('group[@ns="'+r+'"]/node[@name="spawn"]').set('args',f'-urdf -model {r} -param robot_description -x {x} -y {y} -z .20 -Y {yaw}')
        if name=='stack':
            for r,(x,y,yaw) in starts.items():
                group=tree.find('group[@ns="'+r+'"]');group.find('node[@name="map_to_world"]').set('args',f'{x} {y} .456 {yaw} 0 0 world {r}/map 10')
                for node in group.findall('node'):
                    for param in node.findall('param'):
                        if param.get('name') in ['maxSpeed','autonomySpeed']:param.set('value','.6')
                    if node.get('name')=='pathFollower':E.SubElement(node,'remap',{'from':'/cmd_vel','to':'/'+r+'/s3/raw_cmd_vel'})
                sandbox(out/r)
            E.SubElement(tree,'node',pkg='team_cooperation_s3',type='s3_safety_gate.py',name='s3_safety_gate',output='log',required='true')
        if name=='mapping':
            for group in tree.findall('group'):
                r=group.get('ns')
                for n in list(group.findall('node')):
                    if n.get('name')=='s2_shadow':group.remove(n);continue
                    name_node=n.get('name');package=sandbox(out/r/name_node)
                    for env in n.findall('env'):
                        if env.get('name')=='ROS_PACKAGE_PATH':env.set('value',str(package)+':'+os.environ['ROS_PACKAGE_PATH'])
            n=tree.find('node[@name="team_s2"]');n.set('pkg','team_cooperation_s3');n.set('type','mapping_s3.py')
            for param in list(n.findall('param')):
                if param.get('name') in ['x2','y2','yaw2','shadow']:n.remove(param)
            E.SubElement(n,'param',name='shadow',value='false')
            for j,r in enumerate(['robot_1','robot_2'],1):
                for key,value in zip(['x'+str(j),'y'+str(j),'yaw'+str(j)],starts[r]):E.SubElement(n,'param',name=key,value=str(value))
        save(p,tree)
    for name in ['simulation','stack','mapping']:
        for flag in ['--nodes','--dump-params']:
            proc=subprocess.run(['roslaunch',flag,str(frozen/(name+'.launch'))],capture_output=True,text=True,timeout=30);(frozen/(name+flag+'.txt')).write_text(proc.stdout+'\n'+proc.stderr);assert proc.returncode==0,proc.stderr
    limits=json.loads(LIMITS.read_text());mode='static' if i<=2 else 'p0' if i<=4 else 'directed'
    dump(out/'manifest.json',dict(index=i,stage='S3',case=limits['case_order'][i-1],mode=mode,robot_count=2,starts=starts,bounds=[-19,19,-11,4] if i<6 else [-13,13,-4,4],world_clock_origin_s=0,case_functional_target='two observed frontier tasks per robot and reach opposing branch | directed safety completion',max_sim_seconds=600,max_wall_seconds=600,reference=str(REF),world_evaluation_only={'boxes':boxes,'used_by_planner':False},frozen_sha256={str(p.relative_to(out)):sha(p) for p in frozen.iterdir() if p.is_file()}))
    print('prepared '+str(out),flush=True)
if __name__=='__main__':
    for i in range(1,7):prepare(i)
