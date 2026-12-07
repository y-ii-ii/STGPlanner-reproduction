#!/usr/bin/env python3
"""Display archived Scene4 records in the native STGPlanner RViz view."""

import csv
import ctypes
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import rospy
import sip
import tf2_ros
import yaml
from geometry_msgs.msg import PoseStamped, TransformStamped
from nav_msgs.msg import OccupancyGrid, Path as PathMessage
from python_qt_binding.QtCore import QTimer
from python_qt_binding.QtGui import QImage
from python_qt_binding.QtWidgets import QApplication
from rviz import bindings as rviz


WORK = Path(__file__).resolve().parent
PROJECT = WORK.parents[2]
OUTPUT = PROJECT / 'codex/outputs/Scene4四算法RViz归档图'
RESOLUTION = 0.4
ORIGIN = (-50.0, -14.0)
WIDTH, HEIGHT = 330, 285
MAP_TOPIC = '/scene4_archive/final_known_plane'
PATH_TOPIC = '/path_execution_node/executed_path'
RUN_LABELS = {
    'formal_stgp_01': 'STGPlanner',
    'formal_tare_01': 'TARE',
    'repair_formal_fael_01': 'FAEL',
    'repair_formal_gbp2_09': 'GBP2',
}


def build_messages(trial):
    folder = PROJECT / 'benchmarks/results' / trial
    map_file, path_file, result_file = (folder / name for name in
                                         ('known_plane_cells.csv', 'trajectory.csv', 'result.json'))
    result = json.loads(result_file.read_text(encoding='utf-8'))
    if result['trial'] != trial:
        raise ValueError('Unexpected trial ID in result file')
    stamp = rospy.Time.now()

    grid = OccupancyGrid()
    grid.header.frame_id, grid.header.stamp = 'world', stamp
    grid.info.map_load_time = stamp
    grid.info.resolution, grid.info.width, grid.info.height = RESOLUTION, WIDTH, HEIGHT
    grid.info.origin.position.x, grid.info.origin.position.y = ORIGIN
    grid.info.origin.orientation.w = 1
    grid.data = [-1] * (WIDTH * HEIGHT)
    count = 0
    with map_file.open(newline='', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            xy = tuple(float(row[key]) for key in ('x', 'y'))
            offsets = tuple((coordinate - start) / RESOLUTION for coordinate, start in zip(xy, ORIGIN))
            ix, iy = tuple(math.floor(value) for value in offsets)
            if not (0 <= ix < WIDTH and 0 <= iy < HEIGHT):
                raise ValueError('An archived cell is outside the shared RViz grid')
            if any(not math.isclose(value - math.floor(value), 0.5, abs_tol=1e-5) for value in offsets):
                raise ValueError('Archived cell is not at the centre of a grid cell')
            index = iy * WIDTH + ix
            occupied = int(row['occupied'])
            if grid.data[index] != -1 or occupied not in (0, 1):
                raise ValueError('Duplicate cell or invalid occupancy flag')
            grid.data[index] = occupied * 100
            count += 1
    if not math.isclose(count * RESOLUTION ** 2, result['area_m2'], abs_tol=1e-5):
        raise ValueError('Archived grid area differs from the experiment result')

    trace = PathMessage()
    trace.header.frame_id, trace.header.stamp = 'world', stamp
    with path_file.open(newline='', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            pose = PoseStamped()
            pose.header = trace.header
            pose.pose.position.x, pose.pose.position.y = float(row['x']), float(row['y'])
            pose.pose.orientation.w = 1
            trace.poses.append(pose)
    if len(trace.poses) < 2:
        raise ValueError('Archive has insufficient trajectory points')

    inputs = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (map_file, path_file, result_file)}
    return grid, trace, result, inputs, count


def make_config(trial, label):
    source = WORK / 'upstream_topo_planner.rviz'
    config = yaml.safe_load(source.read_text(encoding='utf-8'))
    manager = config['Visualization Manager']
    path = next(display for display in manager['Displays'] if display.get('Topic') == PATH_TOPIC)
    path.update({'Name': 'Actual odometry path', 'Enabled': True, 'Value': True,
                 'Color': '36; 118; 181', 'Offset': {'X': 0, 'Y': 0, 'Z': 0.08}, 'Line Width': 0.32})
    manager['Displays'] = [
        {'Class': 'rviz/Map', 'Name': label + ' final map', 'Enabled': True, 'Value': True,
         'Topic': MAP_TOPIC, 'Alpha': 1, 'Color Scheme': 'map', 'Draw Behind': False, 'Use Timestamp': False},
        path,
    ]
    manager['Global Options'].update({'Background Color': '112; 112; 112', 'Fixed Frame': 'world'})
    manager['Views'] = {'Current': {'Class': 'rviz/TopDownOrtho', 'Name': 'Top Down',
                                    'Target Frame': '<Fixed Frame>', 'X': 15.0, 'Y': 42.0,
                                    'Angle': 0.0, 'Scale': 6.4}, 'Saved': []}
    config['Panels'] = [panel for panel in config['Panels'] if panel.get('Class') == 'rviz/Displays']
    for panel in config['Panels']:
        panel['Property Tree Widget']['Expanded'] = []
        panel['Property Tree Widget']['Splitter Ratio'] = 0.72
    config['Window Geometry'] = {'Width': 1360, 'Height': 900, 'X': 12, 'Y': 12,
                                 'Hide Left Dock': False, 'Hide Right Dock': True}
    target = WORK / (trial + '.rviz')
    target.write_text(yaml.safe_dump(config, sort_keys=False), encoding='utf-8')
    return target, [display['Name'] for display in manager['Displays']]


def statuses(group, names):
    observed = {}
    for index in range(group.numDisplays()):
        display = group.getDisplayAt(index)
        name = display.getName()
        if name in names:
            properties = (display.childAt(index) for index in range(display.numChildren()))
            observed[name] = [p.getName() for p in properties if p.getName().startswith('Status')]
    return observed


def main(trial):
    label = RUN_LABELS[trial]
    rospy.init_node('scene4_archive_view', anonymous=True, disable_signals=True)
    grid, path, result, inputs, cells = build_messages(trial)
    config_file, display_names = make_config(trial, label)
    map_publisher = rospy.Publisher(MAP_TOPIC, OccupancyGrid, queue_size=1, latch=True)
    path_publisher = rospy.Publisher(PATH_TOPIC, PathMessage, queue_size=1, latch=True)
    map_publisher.publish(grid)
    path_publisher.publish(path)
    frame_publisher = tf2_ros.StaticTransformBroadcaster()
    reference = TransformStamped()
    reference.header = grid.header
    reference.child_frame_id = 'scene4_archive_reference'
    reference.transform.rotation.w = 1
    frame_publisher.sendTransform(reference)

    app = QApplication(['scene4_archive_rviz'])
    frame = rviz.VisualizationFrame()
    frame.setSplashPath('')
    frame.initialize()
    config = rviz.Config()
    rviz.YamlConfigReader().readFile(config, str(config_file))
    frame.load(config)
    frame.setWindowTitle('STGPlanner RViz | Scene4 | ' + trial)
    frame.resize(1360, 900)
    frame.show()
    displays = frame.getManager().getRootDisplayGroup()

    capture = ctypes.CDLL('/opt/stgplanner/librviz_native_capture.so').capture_rviz
    capture.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    capture.restype = ctypes.c_int
    begin = time.monotonic()
    ready_since = None
    timer = QTimer()

    def save_when_ready():
        nonlocal ready_since
        observed = statuses(displays, display_names)
        now = time.monotonic()
        ready = (len(observed) == len(display_names) and all(states == ['Status: Ok'] for states in observed.values())
                 and map_publisher.get_num_connections() > 0 and path_publisher.get_num_connections() > 0)
        if not ready:
            ready_since = None
            if now - begin > 22:
                print(f'{trial} failed to render: {observed}', flush=True)
                app.exit(2)
            return
        if ready_since is None:
            ready_since = now
        if now - ready_since < 1.5:
            return

        timer.stop()
        temp = WORK / f'{label}_{trial}_RViz.png'
        code = capture(int(sip.unwrapinstance(frame)), str(temp).encode())
        png = QImage(str(temp))
        if code or png.isNull() or png.width() < 900 or png.height() < 700:
            print(f'{trial} native capture failed ({code})', flush=True)
            app.exit(3)
            return
        OUTPUT.mkdir(exist_ok=True)
        final = OUTPUT / temp.name
        temp.replace(final)
        (WORK / (trial + '_capture.json')).write_text(json.dumps({
            'trial': trial, 'result': result['finish_reason'], 'cells': cells, 'trajectory_points': len(path.poses),
            'source_sha256': inputs, 'rviz_displays': observed, 'image': str(final),
            'image_size': [png.width(), png.height()], 'image_sha256': hashlib.sha256(final.read_bytes()).hexdigest(),
        }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f'{trial} captured {cells} cells and {len(path.poses)} odometry points to {final}', flush=True)
        app.exit(0)

    timer.timeout.connect(save_when_ready)
    timer.start(400)
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
