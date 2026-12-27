"""Check UPPER-10 by differentiating played joint positions in the archive's axes."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import clip_info, coverage, unpack, chord_report, skin_report
from compendium_view import action_balance, check_digit_mesh


def measure(clip, body, hands):
    from measure import angle_deg, sub
    prop = {'throw_stone':'stone', 'throw_knife':'throwing_knife'}[clip['name']]
    frames, fps = body['frames'],body['fps']
    def check(passed, description):
        print('PASS' if passed else 'FAIL',description)
        if not passed:
            failures.append(description)
    failures = []
    cues = {e['name']:e['time'] for e in clip['events']}
    check(cues == dict(ready=.88,cocked=1.22,release=1.47),f'WORK-2 {cues}')
    if (clip['loops'] or len(frames)!=clip['count'] or abs(fps-1000)>.01
            or abs(clip['step']*fps-1)>1e-5):
        raise ValueError('WORK-5 requires all original millisecond keys')
    item, = clip['held']
    check((item['prop'],item['hand'],item['from'],item['to'])==(prop,1,0.,1.47),
          f'HAND-8 {prop} attached until release')
    release=round(cues['release']*fps)
    def axis(frame,bone):
        # The studio exports x right and z back. UPPER-10 turns toward -z.
        r,l=frame[bone+'_r'],frame[bone+'_l']
        return math.degrees(math.atan2(l[2]-r[2],r[0]-l[0]))
    def elbow(frame):
        return angle_deg(sub(frame['elbow_r'],frame['shoulder_r']),sub(frame['wrist_r'],frame['elbow_r']))
    hips, chest = [[axis(f,k) for f in frames] for k in ('hip','shoulder')]
    flex=list(map(elbow,frames))
    wrist=[f['wrist_r'] for f in frames]
    def extremum(label,values,key,target):
        value,i=key((v,i) for i,v in enumerate(values) if release-400<=i<=release)
        check(abs(i-release-target)<=1, f'UPPER-10 {label} {i-release} ms, {value:.5f}')
        return value
    def peak(label,values,target,speed):
        # Locate the peak from symmetric differences. The forward and
        # backward derivatives at the peak need not have equal curvature.
        v,i=max(((values[i+1]-values[i-1])*fps/2,i)
                for i in range(release-240,release+1))
        before=(3*values[i]-4*values[i-1]+values[i-2])*fps/2
        after=(-3*values[i]+4*values[i+1]-values[i+2])*fps/2
        check(abs(i-release-target)<=1 and abs(before-speed)<speed*.01 and abs(after-speed)<speed*.01,
              f'UPPER-10 {label} {i-release} ms, {before:.3f}/{after:.3f} degrees/s, target {speed}')
        return i
    extremum('pelvis back',hips,min,-270)
    extremum('chest back',chest,min,-241)
    # U19 defines reversal of the held object. The wrist can be
    # turning during that interval while the object is still moving.
    if hands:
        point,i=max((f['marks']['center'][2],i) for i,f in enumerate(hands['frames'])
                    if release-400<=i<release)
        check(i==release-145,f'UPPER-10 {prop} reversal {i-release} ms')
    bent=extremum('elbow bent',flex,max,-102)
    check(abs(bent-102)<.01 and abs(flex[release]-53)<.01,f'UPPER-10 release elbow {flex[release]:.4f} degrees')
    p=peak('pelvis',hips,-112,521)
    c=peak('chest',chest,-53,854)
    e=peak('elbow',[-x for x in flex],-17,1421)
    check(30<=c-p<=60 and c<e<release,f'UPPER-10 pelvis lead {c-p} ms')
    v=[x*fps for x in sub(wrist[release],wrist[release-1])]
    check(v[2]<0 and math.hypot(*v[:2])<.01 and wrist[release+1][2]<wrist[release][2]
          and math.dist(wrist[-1],wrist[-2])*fps<.01,
          'UPPER-10 hand velocity at release '+' '.join(f'{x:.5f}' for x in v)+' m/s')
    speeds=[math.dist(a,b)*fps for a,b in zip(wrist,wrist[1:])]
    tail=speeds[release-1:release+46]
    check(max(tail)<=tail[0]+.001 and tail[-1]<tail[0],
          f'UPPER-10 follow-through {tail[0]:.4f} to {tail[-1]:.4f} m/s, max {max(tail):.4f}')
    drift=max(math.dist(frames[0][part+'_'+s],f[part+'_'+s])
              for f in frames for s in 'lr' for part in ('heel','ball','toe'))
    check(drift<=.005,f'FEET-1 prints {1000*drift:.4f} mm')
    if hands is not None:
        coverage(hands,True)
        held,=hands['holds']
        check(len(hands['frames'])==len(frames) and held['hand']=='r' and held['from']==0
              and held['to'] in (release,release-1),f'HAND-8 {held}')
        for row in [*skin_report(hands), *chord_report(hands)]:
            print(*row)
        check_digit_mesh(hands)
    return not failures


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book',type=Path,required=True)
    parser.add_argument('clip',type=Path)
    parser.add_argument('body',type=Path)
    parser.add_argument('hands',type=Path,nargs='?')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        sys.path.insert(0,str(unpack(args.book,Path(temp))))
        hands=json.loads(args.hands.read_bytes()) if args.hands else None
        if hands:
            action_balance(hands,args.body)
        return not measure(clip_info(args.clip),json.loads(args.body.read_bytes()),hands)


if __name__=='__main__':
    sys.exit(main())
