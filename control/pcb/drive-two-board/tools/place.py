import os, sys
"""Two-board placement study: copies parts from M1..M5 boards, applies swaps, writes SVG + JSON."""
import sys, json, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from geo import *
SRC={'M1':'drive-core-m1','M2':'drive-safety-m2-smd','M3':'drive-sevcon-m3-revB','M4':'drive-steering-m4','M5':'drive-brake-m5-revB'}
PARTS={k:board_parts(v) for k,v in SRC.items()}
S={'SOT23':('Package_TO_SOT_SMD','SOT-23'),'SMA':('Diode_SMD','D_SMA'),'SOD123':('Diode_SMD','D_SOD-123'),
   '1812':('Fuse','Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder'),'SOIC16':('Package_SO','SOIC-16_3.9x9.9mm_P1.27mm'),
   'SOIC8':('Package_SO','SOIC-8_3.9x4.9mm_P1.27mm'),'R1206':('Resistor_SMD','R_1206_3216Metric'),'C1206':('Capacitor_SMD','C_1206_3216Metric'),
   'MF4':('Connector_Molex','Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical'),'MF2':('Connector_Molex','Molex_Mini-Fit_Jr_5566-02A_2x01_P4.20mm_Vertical'),
   'BOX20':('Connector_IDC','IDC-Header_2x10_P2.54mm_Vertical'),'BOX16':('Connector_IDC','IDC-Header_2x08_P2.54mm_Vertical'),'HOLE':('MountingHole','MountingHole_3.2mm_M3')}
_c={}
def sfp(k):
    if k not in _c: _c[k]=stock(*S[k])
    return _c[k]
class Part:
    def __init__(s,ref,fp,val,x,y,a,side,origin,note=''):
        s.ref,s.fp,s.val,s.x,s.y,s.a,s.side,s.origin,s.note=ref,fp,val,x,y,a,side,origin,note
        s.mirror = (side=='B' and origin.startswith('new'))  # stock footprints flipped to the copper side
    def bbox(s):
        x1,y1,x2,y2=s.fp.bbox(s.a,s.mirror); return x1+s.x,y1+s.y,x2+s.x,y2+s.y
def cluster(mod,prefix_add,dx,dy,remove=(),swap={},move={},ca=0):
    out=[]
    for ref,p in PARTS[mod].items():
        if ref in remove: continue
        x,y=p['x'],p['y']
        if ca: x,y=rot(x,y,ca); 
        x+=dx; y+=dy; a=p['a']+ca
        fp=p['fp']; val=p['val']; side=p['side']; origin=f'{mod} {ref}'; note=''
        if ref in swap:
            k,val2,side2=swap[ref]; fp=sfp(k); val=val2 or val; side=side2; origin='new: '+origin; note=f'was {p["fp"].name}'
            o=p['fp'].bbox(a); n=fp.bbox(a, side=='B')
            x+=(o[0]+o[2])/2-(n[0]+n[2])/2; y+=(o[1]+o[3])/2-(n[1]+n[3])/2
        if ref in move: x,y,a=move[ref]
        newref=ref
        if prefix_add:
            import re
            m=re.match(r'([A-Z]+)(\d+)',ref); newref=f'{m.group(1)}{prefix_add+int(m.group(2))}'
        out.append(Part(newref,fp,val,x,y,a,side,origin,note))
    return out
def new(ref,k,val,x,y,a,side,note=''):
    return Part(ref,sfp(k),val,x,y,a,side,'new',note)
def frompart(mod,ref,newref,x,y,a=None):
    p=PARTS[mod][ref]; return Part(newref,p['fp'],p['val'],x,y,p['a'] if a is None else a,p['side'],f'{mod} {ref}')

def render(name,W,H,parts,path,extra=''):
    sc=6
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*sc+40}" height="{H*sc+90}" viewBox="-5 -12 {W+10} {H+22}" font-family="Helvetica, Arial, sans-serif">',
       f'<rect x="-5" y="-12" width="{W+10}" height="{H+22}" fill="white"/>',
       f'<text x="0" y="-7" font-size="2.4" font-weight="bold">{name}: {W:g} x {H:g} mm, seen from the top (plain) side</text>',
       f'<text x="0" y="-4" font-size="1.7">Black: through-hole parts on top. Blue, dashed: surface-mount parts on the copper side. Orange: changed or new.</text>',
       f'<text x="0" y="-1.5" font-size="1.7">Grey band: 4 mm isolation gap. Placement study only, not routed. Every cable connector sits on an edge with its latch side facing out.</text>',
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f6f1e4" stroke="black" stroke-width="0.3"/>', extra]
    for p in parts:
        col = '#d2691e' if p.origin.startswith('new') else ('#1f4e9c' if p.side=='B' else '#222')
        dash = ' stroke-dasharray="0.8,0.5"' if p.side=='B' else ''
        def T(x,y):
            if p.mirror: x=-x
            X,Y=rot(x,y,p.a); return X+p.x,Y+p.y
        g=[]
        for (x1,y1,x2,y2),lay in p.fp.lines:
            if 'Fab' not in lay and p.fp.lines and any('Fab' in l for _,l in p.fp.lines): continue
            a=T(x1,y1);b=T(x2,y2); g.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}"/>')
        for (cx,cy,r),lay in p.fp.circles:
            if 'Fab' not in lay and any('Fab' in l for _,l in p.fp.circles): continue
            c=T(cx,cy); g.append(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{r:.2f}" fill="none"/>')
        o.append(f'<g stroke="{col}" stroke-width="0.15" fill="none"{dash}>'+''.join(g)+'</g>')
        for q in p.fp.pads:
            c=T(q['x'],q['y']); w,h=q['w'],q['h']
            ang=q['a']
            pc = '#c8a24a' if q['type'] in('thru_hole','np_thru_hole') else '#7fa7d9'
            if q['type']=='np_thru_hole': pc='#bbb'
            if q['shape'] in('circle','oval') and abs(w-h)<0.01:
                o.append(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{w/2:.2f}" fill="{pc}" opacity="0.85"/>')
            else:
                rx = min(w,h)/2 if q['shape']=='oval' else 0
                o.append(f'<rect x="{-w/2:.2f}" y="{-h/2:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}" fill="{pc}" opacity="0.85" transform="translate({c[0]:.2f},{c[1]:.2f}) rotate({-ang:.1f})"/>')
            if q['drill']: o.append(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{q["drill"]/2:.2f}" fill="white"/>')
        x1,y1,x2,y2=p.bbox(); cx=(x1+x2)/2; cy=(y1+y2)/2
        fs=1.6 if (x2-x1)>6 and (y2-y1)>4 else 1.1
        lbl = p.ref if p.fp.name.startswith(('R_','C_')) else f'{p.ref} {p.val}'
        if p.ref.startswith('H'): lbl=''
        o.append(f'<text x="{cx:.2f}" y="{cy+fs*0.35:.2f}" font-size="{fs}" text-anchor="middle" fill="{col}" stroke="white" stroke-width="0.35">{lbl}</text>')
        o.append(f'<text x="{cx:.2f}" y="{cy+fs*0.35:.2f}" font-size="{fs}" text-anchor="middle" fill="{col}">{lbl}</text>')
    o.append('</svg>'); open(path,'w').write('\n'.join(o))

def check(name,W,H,parts):
    bad=[]
    for p in parts:
        x1,y1,x2,y2=p.bbox()
        if x1< -0.01 or y1< -0.01 or x2>W+0.01 or y2>H+0.01:
            bad.append(f'off board: {p.ref} {x1:.1f},{y1:.1f},{x2:.1f},{y2:.1f}')
    for i,a in enumerate(parts):
        for b in parts[i+1:]:
            th = lambda p: any(q['type']=='thru_hole' for q in p.fp.pads) or p.ref.startswith('H')
            if a.side!=b.side and not (th(a) and th(b)) and not (a.side=='F' and th(a) and b.side=='B') and not (b.side=='F' and th(b) and a.side=='B'): continue
            # TH parts' pads occupy both sides; SMD on bottom must not overlap TH pads (approx by bbox only for same-side bodies)
            if a.side!=b.side: continue
            A=a.bbox();B_=b.bbox()
            ov=min(A[2],B_[2])-max(A[0],B_[0]), min(A[3],B_[3])-max(A[1],B_[1])
            if ov[0]>0.2 and ov[1]>0.2: bad.append(f'overlap: {a.ref} / {b.ref} ({ov[0]:.1f} x {ov[1]:.1f})')
    # SMD on bottom vs TH pads of top parts
    def thpads(p):
        r=[]
        for q in p.fp.pads:
            if q['type']!='thru_hole': continue
            x,y=q['x'],q['y']
            if p.mirror: x=-x
            X,Y=rot(x,y,p.a); r.append((X+p.x,Y+p.y,max(q['w'],q['h'])/2))
        return r
    TH=[(p,t) for p in parts for t in thpads(p)]
    for p in parts:
        if p.side!='B': continue
        x1,y1,x2,y2=p.bbox()
        for q,(x,y,r) in TH:
            if q is p: continue
            if x1-r<x<x2+r and y1-r<y<y2+r and (x1-x if x<x1 else 0)**2+(y1-y if y<y1 else 0)**2<r*r+99:
                if x1-r+0.2<x<x2+r-0.2 and y1-r+0.2<y<y2+r-0.2:
                    bad.append(f'SMD {p.ref} on a hole of {q.ref}'); break
    area=sum(p.fp.padarea() for p in parts if not p.ref.startswith('H'))
    print(f'{name}: {W} x {H} = {W*H:.0f} mm2; pad area {area:.0f} mm2 = {100*area/(W*H):.1f} %; {len(parts)} parts')
    for b in bad: print('  ',b)
    return area

def dump(parts,path,W,H):
    rows=[dict(ref=p.ref,value=p.val,footprint=p.fp.name,x=round(p.x,2),y=round(p.y,2),rot=round(p.a,1),side=p.side,origin=p.origin,note=p.note) for p in parts]
    json.dump(dict(outline_mm=[W,H],origin='top left, x right, y down, seen from the top (plain) side',parts=sorted(rows,key=lambda r:r['ref'])),open(path,'w'),indent=1)

EDGE_A={'top':180,'right':90,'bottom':0,'left':-90}
def to_edge(p,side,t,W,H,m=0.3,a=None):
    """Put a connector on an edge, latch side (footprint +y) facing out. t = centre along the edge.
    Seen from outside the board, pin 1 is then at the left end on every edge."""
    p.a=EDGE_A[side] if a is None else a
    p.x=p.y=0; x1,y1,x2,y2=p.bbox()
    if side=='top': p.y=m-y1; p.x=t-(x1+x2)/2
    if side=='bottom': p.y=H-m-y2; p.x=t-(x1+x2)/2
    if side=='left': p.x=m-x1; p.y=t-(y1+y2)/2
    if side=='right': p.x=W-m-x2; p.y=t-(y1+y2)/2
    return p
def at(p,x,y,a=None):
    """Move a part so its bbox centre is at x,y."""
    if a is not None: p.a=a
    p.x=p.y=0; x1,y1,x2,y2=p.bbox(); p.x=x-(x1+x2)/2; p.y=y-(y1+y2)/2; return p
def get(P,ref): return next(p for p in P if p.ref==ref)
