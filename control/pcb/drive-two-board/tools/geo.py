import os, sys
import math, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sx import *
import os
B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')+'/'
STOCK=os.environ.get('KICAD_FOOTPRINT_DIR','/usr/share/kicad/footprints')+'/'
def rot(x,y,a):
    r=math.radians(a); return (x*math.cos(r)+y*math.sin(r), -x*math.sin(r)+y*math.cos(r))
class FP:
    def __init__(s,node,name):
        s.name=name; s.pads=[]; s.lines=[]; s.circles=[]; s.crt=[]
        for p in find(node,'pad'):
            at=one(p,'at'); sz=one(p,'size'); dr=one(p,'drill')
            d=None
            if dr:
                v=[x for x in dr[1:] if not isinstance(x,list) and x!='oval']
                d=float(v[0]) if v else None
            s.pads.append(dict(num=p[1],type=p[2],shape=p[3],x=float(at[1]),y=float(at[2]),a=float(at[3]) if len(at)>3 else 0.0,
                w=float(sz[1]),h=float(sz[2]),drill=d))
        for kind in ('fp_line','fp_rect','fp_circle','fp_poly','fp_arc'):
            for g in find(node,kind):
                lay=one(g,'layer'); lay=lay[1] if lay else ''
                if not any(k in lay for k in ('Fab','CrtYd','SilkS')): continue
                tgt='crt' if 'CrtYd' in lay else 'g'
                if kind in('fp_line','fp_rect'):
                    st=one(g,'start'); en=one(g,'end'); x1,y1,x2,y2=map(float,(st[1],st[2],en[1],en[2]))
                    segs=[(x1,y1,x2,y2)] if kind=='fp_line' else [(x1,y1,x2,y1),(x2,y1,x2,y2),(x2,y2,x1,y2),(x1,y2,x1,y1)]
                    for sg in segs: (s.crt if tgt=='crt' else s.lines).append((sg,lay))
                elif kind=='fp_circle':
                    c=one(g,'center'); e=one(g,'end'); cx,cy=float(c[1]),float(c[2]); r=math.hypot(float(e[1])-cx,float(e[2])-cy)
                    (s.crt if tgt=='crt' else s.circles).append(((cx,cy,r),lay))
                elif kind=='fp_poly':
                    pts=[(float(q[1]),float(q[2])) for q in one(g,'pts') if isinstance(q,list) and q[0]=='xy']
                    for i in range(len(pts)):
                        a=pts[i];b=pts[(i+1)%len(pts)]
                        (s.crt if tgt=='crt' else s.lines).append(((a[0],a[1],b[0],b[1]),lay))
        s.pthick=None
    def bbox(s,a=0,mirror=False):
        pts=[]
        src=s.crt if s.crt else s.lines
        for (x1,y1,x2,y2),_ in [c for c in src if len(c[0])==4]: pts+= [(x1,y1),(x2,y2)]
        for (cx,cy,r),_ in [c for c in src if len(c[0])==3]: pts+= [(cx-r,cy-r),(cx+r,cy+r),(cx-r,cy+r),(cx+r,cy-r)]
        for p in s.pads: pts+= [(p['x']-p['w']/2,p['y']-p['h']/2),(p['x']+p['w']/2,p['y']+p['h']/2)]
        if mirror: pts=[(-x,y) for x,y in pts]
        pts=[rot(x,y,a) for x,y in pts]
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        return min(xs),min(ys),max(xs),max(ys)
    def padarea(s):
        if not s.pads: return 0
        xs=[p['x']-p['w']/2 for p in s.pads]+[p['x']+p['w']/2 for p in s.pads]
        ys=[p['y']-p['h']/2 for p in s.pads]+[p['y']+p['h']/2 for p in s.pads]
        return (max(xs)-min(xs))*(max(ys)-min(ys))
def board_parts(b):
    t=parse(open(f'{B}{b}/{b}.kicad_pcb').read()); out={}
    for fp in find(t,'footprint'):
        at=one(fp,'at'); ref=prop(fp,'Reference')
        out[ref]=dict(fp=FP(fp,fp[1].split(':')[-1]),val=prop(fp,'Value'),x=float(at[1]),y=float(at[2]),a=float(at[3]) if len(at)>3 else 0.0,
            side='B' if one(fp,'layer')[1]=='B.Cu' else 'F')
    return out
def stock(lib,name):
    t=parse(open(f'{STOCK}{lib}.pretty/{name}.kicad_mod').read()); return FP(t,name)
