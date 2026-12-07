#!/usr/bin/env python3
"""Create new inputs from tested S1-04; only paths and the absent second instance differ."""
import copy,json,shutil,subprocess
import xml.etree.ElementTree as ET
from acceptance_common import *
REFERENCE=ROOT/'benchmarks/results/dual_stgp_20261029_s1_04'
def prepare(index):
    assert_idle()
    limits=json.loads(LIMITS.read_text());assert not limits['attempts'],'Finish preparation before starting either attempt'
    ref=json.loads((REFERENCE/'manifest.json').read_text())
    for n,h in ref['frozen_sha256'].items():assert sha(REFERENCE/n)==h,n
    out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s1_acceptance_%02d'%(index+4))
    out.mkdir(parents=True,exist_ok=False)
    frozen=out/'frozen';frozen.mkdir()
    count=1 if index==1 else 2
    for f in (REFERENCE/'frozen').iterdir():
        if f.is_file() and not f.name.startswith('simulation--') and not f.name.startswith('stack--'):
            if count==1 and f.name.startswith('robot_2'):continue
            shutil.copy2(f,frozen/f.name)
    for name in ['simulation.launch','stack.launch']:
        p=frozen/name
        text=p.read_text().replace(str(REFERENCE),str(out))
        tree=ET.fromstring(text)
        if count==1:
            for group in list(tree.findall('group')):
                if group.get('ns')=='robot_2':tree.remove(group)
        legacy.save_xml(p,tree)
    for robot in range(1,count+1):
        ns='robot_'+str(robot);rd=out/ns
        (rd/'ros_home').mkdir(parents=True)
        for folder in ['diagnostics/exploration_data','diagnostics/vis2']:(rd/folder).mkdir(parents=True)
        package=rd/'sandbox/stgp_planner/planner';package.mkdir(parents=True)
        shutil.copy2(REFERENCE/ns/'sandbox/stgp_planner/planner/package.xml',package/'package.xml')
        (rd/'sandbox/files').symlink_to(rd/'diagnostics',target_is_directory=True)
        for suffix in ['.urdf','_planner.yaml','_controllers.yaml']:
            assert sha(frozen/(ns+suffix))==sha(REFERENCE/'frozen'/(ns+suffix)),(ns,suffix)
        model=ET.parse(str(frozen/(ns+'.urdf')))
        laser=next(x for x in model.findall('.//plugin') if 'velodyne' in x.get('filename',''))
        assert laser.findtext('frameName')=='VLP_16'
        mux=ET.parse(str(frozen/'simulation.launch')).getroot().find('group[@ns="'+ns+'"]/node[@name="twist_mux"]')
        assert any(x.get('from')=='/diagnostics' and x.get('to')=='/'+ns+'/diagnostics' for x in mux.findall('remap'))
        env=__import__('os').environ.copy();env['ROS_PACKAGE_PATH']=str(package.parent)+':'+env['ROS_PACKAGE_PATH'];env['ROS_HOME']=str(rd/'ros_home')
        assert subprocess.check_output(['rospack','find','planner'],text=True,env=env).strip()==str(package)
    for launch in ['simulation','stack']:
        for flag in ['--nodes','--dump-params']:
            r=subprocess.run(['roslaunch',flag,str(frozen/(launch+'.launch'))],capture_output=True,text=True,timeout=30)
            (frozen/(launch+flag+'.txt')).write_text(r.stdout+'\n'+r.stderr)
            assert r.returncode==0,r.stderr
    if count==1:
        assert 'robot_2' not in (frozen/'simulation--nodes.txt').read_text()
        assert 'robot_2' not in (frozen/'stack--nodes.txt').read_text()
    binaries=json.loads((frozen/'executables.json').read_text())
    for info in binaries.values():assert sha(Path(info['path']))==info['sha256']
    m={'stage':'S1_supplemental_acceptance','index':index,'global_attempt_number':index+4,
       'case':['independent_single_regression','dual_stationary'][index-1],'robot_count':count,'output':str(out),'prepared':True,
       'source_dir':str(CODE),'reference_tested_trial':str(REFERENCE),'configuration_reused_without_algorithm_change':True,
       'allowed_differences':['new output/ROS_HOME/package-sandbox paths','single case omits robot_2 group'],
       'max_sim_seconds':180,'max_wall_seconds':180,'primary_head':primary_git('rev-parse','HEAD'),
       'frozen_sha256':{str(f.relative_to(out)):sha(f) for f in frozen.iterdir() if f.is_file()}}
    dump(out/'manifest.json',m)
    print(json.dumps({'prepared':str(out),'robot_count':count,'same_URDF_parameters_and_binaries_as_04':True}),flush=True)
if __name__=='__main__':
    for i in [1,2]:prepare(i)
    preserved=verify_baseline();assert preserved['all_preserved'],preserved
    dump(DELIVERY/'preflight.json',{'new_simulations_started':0,'both_inputs_prepared':True,'configuration_reference':'S1-04','preservation':preserved})

