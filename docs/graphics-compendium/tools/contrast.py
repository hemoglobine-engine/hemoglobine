"""Estimate text/background contrast for two opaque sRGB hex colours."""
import argparse,re
def light(s):
    if not re.fullmatch('#?[0-9a-fA-F]{6}',s):raise ValueError('Use RRGGBB')
    rgb=bytes.fromhex(s.lstrip('#'))
    def linear(x):
        v=x/255
        return v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4
    return sum(c*linear(v) for c,v in zip([.2126,.7152,.0722],rgb))
def ratio(a,b):
    lo,hi=sorted([light(a),light(b)])
    return (hi+.05)/(lo+.05)
if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('text')
    cmd.add_argument('background')
    cmd.add_argument('--floor',type=float,default=4.5)
    opt=cmd.parse_args()
    if not 1<=opt.floor<=21:cmd.error('Choose a floor in [1,21]')
    try:r=ratio(opt.text,opt.background)
    except ValueError as err:cmd.error(str(err))
    print(f'{r:.3f}:1', 'PASS' if r>=opt.floor else 'FAIL')
    raise SystemExit(int(r<opt.floor))
