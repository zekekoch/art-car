import os, sys
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from place import *
W,H=94,97
def placed(mod,prefix,ca,x0,y0,**kw):
    ps=cluster(mod,prefix,0,0,ca=ca,**kw)
    bb=[p.bbox() for p in ps if not p.ref.startswith('H')]
    mx=min(b[0] for b in bb); my=min(b[1] for b in bb)
    for p in ps: p.x+=x0-mx; p.y+=y0-my
    ps=[p for p in ps if not p.ref.startswith('H')]
    bb=[p.bbox() for p in ps]
    OFF[mod]=(x0-mx,y0-my,ca)
    print(f'  {mod} block {max(b[2] for b in bb)-x0:.1f} x {max(b[3] for b in bb)-y0:.1f} at {x0},{y0}')
    return ps
OFF={}
P=[]
# M3 rotated so its battery-side connectors face the top edge
SL3=PARTS['M5']['J34']['fp']
m3=placed('M3',300,90,13,0.3,remove={'J60','J61','J62','JP1','R6','U3','A1','R2','R3','H1','H2','H3','H4'},
    swap={'U4':('SOIC16','ULN2003ADR','B'),'C3':('C1206','10u','B')})
for p in m3:
    if p.ref=='U301': p.val='ISO7710FDR'
    if p.ref=='J364': p.fp=SL3; p.val='Sevcon throttle'
P+=m3
# M4 Steering moved to the Logic board, 28 December 2026
P+=placed('M5',500,90,12,53,remove={'J30','J31','J32','J34','R11','R12','C4','TP4','H1','H2','H3','H4'},
    swap={'D1':('SOD123','1N4148W','B'),'D2':('SOD123','1N4148W','B'),'J33':('MF2','To actuator motor','F')})
# power entry, from M1
P+=[new('J1','MF4','Power in',0,0,0,'F','Mini-Fit Jr. 2 x 2'),
    frompart('M1','D1','D1',0,0,90),frompart('M1','D2','D2',0,0,90),frompart('M1','C1','C1',0,0,0),frompart('M1','D3','D3',0,0)]
P+=[new('J2','BOX16','To Logic',0,0,0,'F','2 x 8 box header')]
# 3.3 V for the Outputs board's pull-ups, LEDs, isolator input side and the steering pot... (was +3V3 and +3V3_SENS over the cable)
P+=[new('U1','SOT23','MCP1700T-3302E/TT',0,0,0,'B','3.3 V for this board'),new('C2','C1206','1u',0,0,90,'B'),new('C3','C1206','1u',0,0,90,'B')]
P+=[new('H1','HOLE','M3',3.5,3.5,0,'F'),new('H2','HOLE','M3',W-3.5,3.5,0,'F'),new('H3','HOLE','M3',3.5,H-3.5,0,'F'),new('H4','HOLE','M3',W-3.5,H-3.5,0,'F')]
# throttle filter and buffer, battery side of M3 (positions refined by hand)
FILT=[('U307','SOIC8','MCP6002'),('R330','R1206','10k'),('C330','C1206','0.01u'),('R331','R1206','100k'),('C331','C1206','0.001u'),('R332','R1206','330'),('C332','C1206','0.1u')]
if __name__=='__main__':
    pos={'U307':(84,26,0),'R330':(79,14,90),'C330':(82.5,14,90),'R331':(86,14,90),'C331':(89.5,14,90),'R332':(81,33,0),'C332':(87.5,33,90)}
    for r,k,v in FILT: x,y,a=pos[r]; P.append(new(r,k,v,x,y,a,'B'))
    for p in P:
        if p.ref=='TP503': p.val='3V3'
    # cable connectors on the edges, latch side out
    for r in ('J363','J366','J364'):
        q=get(P,r); x1,y1,x2,y2=q.bbox(); to_edge(q,'top',(x1+x2)/2,W,H)
    # power on the right edge, below the gap: Power in (J1) with its diodes and bulk capacitor, then the brake motor
    to_edge(get(P,'J1'),'right',52,W,H)
    at(get(P,'D1'),79,55); at(get(P,'D2'),73,55); at(get(P,'C1'),75,69); at(get(P,'D3'),86,63,90)
    to_edge(get(P,'J533'),'right',80,W,H)
    to_edge(get(P,'J365'),'left',22,W,H,a=0)
    to_edge(get(P,'J2'),'left',50,W,H,a=0)
    at(get(P,'U1'),6,74,0); at(get(P,'C2'),2.5,79,90); at(get(P,'C3'),9.5,79,90)
    at(get(P,'D501'),84,88,0); at(get(P,'D502'),84,92.5,0)
    dx,dy,ca=OFF['M3']
    def T(x,y): X,Y=rot(x,y,ca); return X+dx,Y+dy
    cl=[T(x,y) for x,y in [(90,0+0*1) if False else (90,40),(90,78),(65,78),(65,120)]]
    cl.append((W, cl[-1][1])); cl.insert(0,(0,cl[0][1]))
    print('  gap centreline', [(round(a,1),round(b,1)) for a,b in cl])
    pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in cl)
    extra=f'<polyline points="{pts}" fill="none" stroke="#999" stroke-opacity="0.45" stroke-width="4"/><text x="{cl[0][0]+3:.1f}" y="{cl[0][1]-4:.1f}" font-size="1.8" fill="#666">battery side</text>'
    check('Outputs',W,H,P)
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs')
    render('Outputs board (M3 Sevcon + M5 Brake)',W,H,P,os.path.join(D,'outputs-placement.svg'),extra)
    dump(P,os.path.join(D,'outputs-placement.json'),W,H)
