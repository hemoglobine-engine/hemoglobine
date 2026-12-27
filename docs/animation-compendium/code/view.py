"""First person (chapter 17). Camera axes: x right, y up, z forward. Metres, degrees, seconds. Every function gives an OFFSET that is added to the
resting place of the weapon or of the hands in the camera. The hands stay children of the thing (HAND-8): move the thing, then solve the arms."""
import math
INCH = .0254                                            # one length unit of the games [H30] [H31] taken as one inch
def ease(u): u = min(1.0, max(0.0, u)); return u*u*u*(10-15*u+6*u*u)
def bob(speed, stride_phase):
    """stride_phase: 0 to 1 over one stride (two steps), from the SAME walk that moves the feet and plays the step sounds. Size: [H30]."""
    b = min(320.0, speed/INCH)*.005; clamp = lambda x: max(-7.0, min(4.0, x)); V = clamp(b*(.3+.7*math.sin(4*math.pi*stride_phase))); L = clamp(b*(.3+.7*math.sin(2*math.pi*stride_phase)))
    return {"right": .8*L*INCH, "up": .1*V*INCH, "forward": .1*V*INCH, "roll": .5*V, "pitch": -.4*V, "yaw": -.3*L}
def idle(t, speed): a = (speed/INCH+40)*.01*math.sin(t); return {"roll": a, "pitch": a, "yaw": a}       # 0.4 degrees at rest, one swing in 6.3 s [H31]
class Lag:
    """The weapon stays behind when the view turns [H30]: 25 mm for each rad/s of a steady turn. facing: unit vector of the view in the WORLD.
    It counts in parts of at most 1/240 s, so 30 and 120 pictures per second give the same way."""
    def __init__(s): s.last = s.before = None
    def step(s, facing, right, up, pitch_down_deg, dt):
        s.last = s.last or facing; s.before = s.before or facing; parts = max(1, math.ceil(dt*240-1e-6))
        for i in range(1, parts+1):
            now = [b+(f-b)*i/parts for b, f in zip(s.before, facing)]; d = [f-l for f, l in zip(now, s.last)]; k = 1-math.exp(-5*dt/parts*max(1.0, math.sqrt(sum(x*x for x in d))/1.5)); s.last = tuple(l+x*k for l, x in zip(s.last, d))
        s.before = facing; o = [-5*INCH*(f-l) for f, l in zip(facing, s.last)]; at = lambda axis: sum(a*b for a, b in zip(o, axis)); p = pitch_down_deg*INCH
        return {"right": at(right)-.03*p, "up": at(up)-.02*p, "forward": at(facing)-.035*p}
def landing(t, view_drop):                              # view_drop: metres the CAMERA goes down (JUMP-5). 0.15 s down, 0.30 s back, the weapon gets a quarter more [H31]
    s = ease(t/.15) if t < .15 else 1-ease((t-.15)/.30); return {"view_up": -view_drop*s, "up": -.25*view_drop*s}
def kick(t, size, rise=.05):                            # recoil of one shot: top after `rise` [H32], 5 % left after 5.7 * rise. Add the kicks of all shots
    return size*math.e*(t/rise)*math.exp(-t/rise) if t > 0 else 0.0
def total(*parts): keys = {k for p in parts for k in p}; return {k: sum(p.get(k, 0.0) for p in parts) for k in keys}

def vertical_fov(horizontal_deg, aspect): return math.degrees(2*math.atan(math.tan(math.radians(horizontal_deg)/2)/aspect))       # aspect = width / height
def screen(p, horizontal_deg, aspect):                  # -1 to 1 on the picture, None behind the camera
    if p[2] <= 0: return None
    k = math.tan(math.radians(horizontal_deg)/2); return p[0]/(p[2]*k), p[1]*aspect/(p[2]*k)
def in_world(p, fov_weapon, fov_world):                 # point of a weapon that is drawn with its own fov -> the point of the world behind the same pixel (flash, shell, laser, hand on a door)
    k = math.tan(math.radians(fov_world)/2)/math.tan(math.radians(fov_weapon)/2); return p[0]*k, p[1]*k, p[2]
def shrink(points, near, room):
    """Factor toward the camera that keeps the weapon out of walls: the picture does not change. room: distance from the camera to the wall side of the
    player's own collision body. Raises when the near plane would cut the thing: then use a second depth range or pull the weapon back (VIEW-6)."""
    far = max(math.sqrt(sum(x*x for x in p)) for p in points); first = min(p[2] for p in points if p[2] > 0); k = min(1.0, room/far)
    if k*first <= near: raise ValueError(f"nearest point would be at {k*first:.3f} m, near plane {near} m")
    return k
