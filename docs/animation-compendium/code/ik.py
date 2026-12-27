"""Two-bone inverse kinematics on positions (chapter 05). Bone lengths never change."""
from measure import sub, add, mul, dot, unit, length
MIN_KNEE = 2.2          # degrees. The straightest knee in the recordings of walking: end of the swing, slowest row of table 6-2
MAX_REACH = 0.9998      # share of thigh + shank at that angle, for equal bones: cos(MIN_KNEE/2)
def two_bone(root, target, l1, l2, bend, max_reach=MAX_REACH):
    """root: hip or shoulder. target: ankle or wrist. bend: direction in which the middle joint must point
    (knee: forward of the PELVIS. elbow: backward of the TRUNK). Returns (middle, end, error).
    error is the distance between end and target. It must be 0. If not, move the root first (rule FEET-7)."""
    d = sub(target, root); dist = length(d)
    if dist < 1e-6: raise ValueError("target lies on the root joint")
    u = mul(d, 1/dist)
    r = min(max(dist, abs(l1-l2) + 1e-4), (l1+l2)*max_reach)
    side = sub(bend, mul(u, dot(bend, u)))              # the part of bend that is perpendicular to the limb
    if length(side) < 1e-3:                             # bend is parallel to the limb: no plane. Use another vector
        raise ValueError("bend direction is parallel to the limb. Pass the direction of rule FEET-9")
    side = unit(side)
    c = (r*r + l1*l1 - l2*l2) / (2*r*l1); c = min(1.0, max(-1.0, c)); s = (1-c*c)**0.5
    middle = add(root, add(mul(u, l1*c), mul(side, l1*s)))
    end = add(root, mul(u, r))
    return middle, end, length(sub(end, target))
