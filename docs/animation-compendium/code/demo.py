"""Shows how the parts fit together. Usage: python3 demo.py walk 1.3 out.json      python3 demo.py run 3.5 out.json      then: python3 check.py out.json
Copy make_motion for your own character: replace the rig sheet, the path and the source of the joints (WORK-5: take them from the RUNNING program)."""
import json, sys
from walk import Rig, Walker, Gait
from run import Runner, RunGait
from check import JOINTS
RIG = Rig(hip_half=.0875, thigh=.425, shank=.413, ankle_up=.074, ankle_fwd=.045, ball_fwd=.158, toe_fwd=.251,
          spine=.504, shoulder_half=.166, upper_arm=.325, forearm=.255, neck_head=.21, arm_hang_out=8)      # H = 1.75 m
def rest_pose(R):                                       # standing, arms down. In a real project: read it from the rig file
    J = {"pelvis": (0, R.L, 0), "spine": (0, R.L+.3*R.spine, 0), "chest": (0, R.L+R.spine, 0), "head": (0, R.L+R.spine+R.neck_head, 0)}
    for n, s in (("l", 1), ("r", -1)):
        x, a, y = s*R.hip_half, s*R.shoulder_half, R.L+R.spine
        J.update({"hip_"+n: (x, R.L, 0), "knee_"+n: (x, R.shank+R.ankle_up, 0), "ankle_"+n: (x, R.ankle_up, 0), "heel_"+n: (x, 0, -R.ankle_fwd), "ball_"+n: (x, 0, R.ball_fwd-R.ankle_fwd), "toe_"+n: (x, 0, R.toe_fwd-R.ankle_fwd),
                  "shoulder_"+n: (a, y, 0), "elbow_"+n: (a, y-R.upper_arm, 0), "wrist_"+n: (a, y-R.upper_arm-R.forearm, 0)})
    return J
def make_motion(kind, speed, strides=3, fps=60, path=lambda s: (0.0, s, 0.0)):
    mover = (Walker if kind == "walk" else Runner)(RIG, path); period = (Gait(speed, RIG.L) if kind == "walk" else RunGait(speed, RIG)).period
    frames = [mover.step(speed, 1/fps)[0] for _ in range(int(period*strides*fps))]
    return {"kind": kind, "fps": fps, "loop": False, "axes": {"left": [1, 0, 0], "up": [0, 1, 0], "forward": [0, 0, 1], "units_per_metre": 1}, "ground": 0.0,
            "radii": {"trunk": .12, "forearm": .04, "shank": .045}, "rest": rest_pose(RIG), "frames": [{j: f[j] for j in JOINTS} for f in frames]}
if __name__ == "__main__": json.dump(make_motion(sys.argv[1], float(sys.argv[2])), open(sys.argv[3], "w"))
