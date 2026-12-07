import os,shutil,json,subprocess,xml.etree.ElementTree as E
from common4 import *
REF=ROOT/'benchmarks/results/dual_stgp_20261029_s3_acceptance_07'
def sandbox(folder):
    for n in ['ros_home','diagnostics/exploration_data','diagnostics/vis2']:(folder/n).mkdir(parents=True)
    p=folder/'sandbox/stgp_planner/planner';p.mkdir(parents=True);shutil.copy2(REF/'robot_1/sandbox/stgp_planner/planner/package.xml',p/'package.xml');(folder/'sandbox/files').symlink_to(folder/'diagnostics',target_is_directory=True);return p.parent
def prepare(i):
    assert_idle();limits=json.loads(LIMITS.read_text());assert not limits['attempts'];out=ROOT/'benchmarks/results'/('dual_stgp_20261029_s4_%02d'%i);out.mkdir(exist_ok=False);f=out/'frozen';f.mkdir()
    for p in (REF/'frozen').iterdir():
        if p.is_file() and '--' not in p.name:shutil.copy2(p,f/p.name)
    for launch in ['simulation','stack','mapping']:
        p=f/(launch+'.launch');t=E.fromstring(p.read_text().replace(str(REF),str(out)))
        if launch=='stack':
            n=t.find('node[@name="s3_safety_gate"]');n.set('pkg','team_communication_s4');n.set('type','safety_gate4.py')
            for g in t.findall('group'):
                package=sandbox(out/g.get('ns'))
                for env in g.findall('.//env[@name="ROS_PACKAGE_PATH"]'):env.set('value',str(package)+':'+os.environ['ROS_PACKAGE_PATH'])
        elif launch=='mapping':
            n=t.find('node[@name="team_s2"]');n.set('pkg','team_communication_s4');n.set('type','mapping4.py')
            for g in t.findall('group'):
                r=g.get('ns')
                for n in g.findall('node'):
                    package=sandbox(out/r/n.get('name'));n.find('param[@name="boot"]').set('value',out.name)
                    n.find('env[@name="ROS_PACKAGE_PATH"]').set('value',str(package)+':'+os.environ['ROS_PACKAGE_PATH'])
        p.write_text(E.tostring(t,encoding='unicode'))
    for name in ['simulation','stack','mapping']:
        for flag in ['--nodes','--dump-params']:
            r=subprocess.run(['roslaunch',flag,str(f/(name+'.launch'))],capture_output=True,text=True,timeout=30);(f/(name+flag+'.txt')).write_text(r.stdout+'\n'+r.stderr);assert r.returncode==0,r.stderr
    m=json.loads((REF/'manifest.json').read_text());m.update(index=i,stage='S4',case=limits['case_order'][i-1],scenario='communication_acceptance',mode='p0',reference=str(REF),max_sim_seconds=600,max_wall_seconds=600,communication=dict(model='serialized application-layer four directed team links; local sensing/control and test evaluator excluded',bytes_per_second=10000000 if i==1 else 125000,one_way_latency_s=0 if i==1 else .1,loss_probability=0 if i==1 else .05,seed=4100+i,range_m=6.0 if i==3 else None,blackout_wall_s=30 if i==4 else 0,heartbeat_expiry_wall_s=2.,map_chunk_tile_m=4.,recovery='precommitted reverse return then cancel' if i==3 else 'stop then same-owner same-epoch explicit generation resume' if i==4 else 'complete assigned branch jobs'),case_functional_target='two frontier branch tasks plus exact map/task replica convergence; C2 deliberately returns and cancels after reunion, not branch-task completion')
    if i>=3:m['communication'].update(map_chunk_tile_m=2.,chunk_request_window=8,chunk_retry_wall_s=1.6)
    m.pop('global_S3_index',None);m['frozen_sha256']={str(p.relative_to(out)):sha(p) for p in f.iterdir() if p.is_file()};dump(out/'manifest.json',m);print('prepared '+str(out),flush=True)
if __name__=='__main__':
    for i in range(1,5):prepare(i)
