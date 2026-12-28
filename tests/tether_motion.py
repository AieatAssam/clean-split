"""Run in a disposable Blender process from the project root.

blender -b --factory-startup --python-exit-code 1 -P tests/tether_motion.py -- out=/tmp/rig-test
"""
import runpy

import numpy as np


def check_pull():
    rig = runpy.run_path("art/blender/gunnel.py")
    bones = rig["BI"]
    unit = rig["unit"]
    angles = {"_l": [], "_r": []}
    for frame in range(240):
        # Two pulls cover both hands taking the lead.
        pose = rig["climb"](frame / 120)
        _, joints = rig["solve"](pose)
        for side, samples in angles.items():
            hip, knee, boot = (
                joints[bones[bone + side]] for bone in ("thigh", "shin", "foot")
            )
            miss = np.linalg.norm(pose["foot" + side]["at"] - boot)
            if miss > .01:
                raise AssertionError(f"Frame {frame}, {side} ankle missed by {miss:.2f} cm")
            dot = unit(knee - hip) @ unit(boot - knee)
            samples.append(np.degrees(np.arccos(np.clip(dot, -1, 1))))
    for side, samples in angles.items():
        print(f"{side} knee flexion {min(samples):.1f} to {max(samples):.1f} degrees")


if __name__ == "__main__":
    check_pull()
