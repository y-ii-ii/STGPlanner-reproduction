#!/usr/bin/env python3
import json,shutil,os,subprocess
import xml.etree.ElementTree as ET
from s2_common import *
REF=ROOT/'benchmarks/results/dual_stgp_20261029_s1_acceptance_06'
def save(path,tree):old.legacy.save_xml(path,tree)
def sandbox(folder):
    (folder/'ros_home').mkdir(parents=True)
    for n in ['diagnostics/exploration_data','diagnostics/vis2']:(folder/n).mkdir(parents=True)
    p=folder/'sandbox/stgp_planner/planner';p.mkdir(parents=True);shutil.copy2(REF/'robot_1/sandbox/stgp_planner/planner/package.xml',p/'package.xml')
    (folder/'sandbox/files').symlink_to(folder/'diagnostics',target_is_directory=True)
    return p.parent
def node(parent,ns,name,typ,out,raw=False):
    folder=out/ns/name;package=sandbox(folder)
    n=ET.SubElement(parent,'node',pkg='team_mapping_s2',type=typ,name=name,output='log',required='true')
    ET.SubElement(n,'rosparam',command='load',file=str(out/'frozen'/(ns+'_planner.yaml')))
    for key,value in [('point_cloud','/'+ns+'/s2/'+('raw_cloud' if raw else 'cloud')),('sensor_odometry','/'+ns+'/s2/odom')]:ET.SubElement(n,'remap',{'from':key,'to':value})
    ET.SubElement(n,'param',name='output_directory',value=str(folder));ET.SubElement(n,'param',name='source',value=ns);ET.SubElement(n,'param',name='boot',value=out.name)
    for key in ['known_area','finish']:ET.SubElement(n,'remap',{'from':'/benchmark/'+key,'to':'/'+ns+'/'+name+'/'+key})
    ET.SubElement(n,'env',name='ROS_PACKAGE_PATH',value=str(package)+':'+os.environ['ROS_PACKAGE_PATH']);ET.SubElement(n,'env',name='ROS_HOME',value=str(folder/'ros_home'))
def prepare(i):
    assert_idle();out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s2_%02d'%i);out.mkdir(exist_ok=False)
    frozen=out/'frozen';frozen.mkdir()
    for f in (REF/'frozen').iterdir():
        if f.is_file() and '--' not in f.name:shutil.copy2(f,frozen/f.name)
    for r in ['robot_1','robot_2']:sandbox(out/r)
    for name in ['simulation','stack']:
        p=frozen/(name+'.launch');tree=ET.fromstring(p.read_text().replace(str(REF),str(out)))
        if i==3:
            g=tree.find('group[@ns="robot_2"]')
            if name=='simulation':
                spawn=g.find('node[@name="spawn"]')
                if spawn is None:spawn=next(n for n in g.findall('node') if n.get('type')=='spawn_model')
                spawn.set('args',spawn.get('args')+' -Y 1.5707963267948966')
            else:g.find('node[@name="map_to_world"]').set('args','0.0 3.0 0.456 1.5707963267948966 0 0 world robot_2/map 10')
        save(p,tree)
    maps=ET.Element('launch')
    for r in ['robot_1','robot_2']:
        g=ET.SubElement(maps,'group',ns=r);node(g,r,'s2_native','s2_native_map',out);node(g,r,'s2_reference','s2_score_reference',out)
        if i==4 and r=='robot_1':node(g,r,'s2_shadow','s2_native_map',out,raw=True)
    team=ET.SubElement(maps,'node',pkg='team_mapping_s2',type='team_s2.py',name='team_s2',output='log',required='true')
    ET.SubElement(team,'param',name='output',value=str(out/'team'));ET.SubElement(team,'param',name='yaw2',value=str(1.5707963267948966 if i==3 else 0));ET.SubElement(team,'param',name='shadow',value='true' if i==4 else 'false')
    save(frozen/'mapping.launch',maps)
    executables=json.loads((frozen/'executables.json').read_text())
    for name,path in [('s2_native_map','/opt/stgplanner/dual_robot_s2/bin/s2_native_map'),('s2_score_reference','/opt/stgplanner/benchmarks/bin/benchmark_coverage')]:executables[name]={'path':path,'sha256':sha(Path(path))}
    dump(frozen/'executables.json',executables)
    for name in ['simulation','stack','mapping']:
        for flag in ['--nodes','--dump-params']:
            r=subprocess.run(['roslaunch',flag,str(frozen/(name+'.launch'))],capture_output=True,text=True,timeout=30);(frozen/(name+flag+'.txt')).write_text(r.stdout+'\n'+r.stderr);assert r.returncode==0,r.stderr
    limits=json.loads(LIMITS.read_text())
    dump(out/'manifest.json',dict(stage='S2',index=i,case=limits['case_order'][i-1],robot_count=2,output=str(out),reference=str(REF),max_wall_seconds=240,max_sim_seconds=240,
        frozen_sha256={str(p.relative_to(out)):sha(p) for p in frozen.iterdir() if p.is_file()},source_dir=str(CODE),primary_head=primary_git('rev-parse','HEAD')))
    print('prepared '+str(out),flush=True)
if __name__=='__main__':
    for i in range(1,5):prepare(i)
