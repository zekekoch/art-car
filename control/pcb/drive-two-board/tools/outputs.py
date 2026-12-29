import os, sys
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from place import *
W,H=96,75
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
# M3 as built (not turned): the isolation gap runs top to bottom, battery side on the right (Zeke, 28 December 2026)
SL3=PARTS['M5']['J34']['fp']
m3=placed('M3',300,0,58.4,0.3,remove={'J60','J61','J62','JP1','R6','U3','A1','R2','R3','H1','H2','H3','H4'},
    swap={'U4':('SOIC16','ULN2003ADR','B'),'C3':('C1206','10u','B')})
for p in m3:
    if p.ref=='U301': p.val='ISO7710FDR'
    if p.ref=='J364': p.fp=SL3; p.val='Sevcon throttle'
P+=m3
# M4 Steering moved to the Logic board, 28 December 2026
P+=placed('M5',500,90,12,53.0,remove={'J30','J31','J32','J34','R11','R12','C4','TP4','H1','H2','H3','H4'},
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
    pos={'U307':(101,68,0),'R330':(78,64,90),'C330':(81.5,64,90),'R331':(85,64,90),'C331':(88.5,64,90),'R332':(80,71,0),'C332':(86.5,71,90)}
    for r,k,v in FILT: x,y,a=pos[r]; P.append(new(r,k,v,x,y,a,'B'))
    for p in P:
        if p.ref=='TP503': p.val='3V3'
    # cable connectors on the edges, latch side out
    for r in ('J363','J366','J364'):
        q=get(P,r); x1,y1,x2,y2=q.bbox(); to_edge(q,'right',(y1+y2)/2 if r!='J364' else 57.5,W,H)
    import logic
    to_edge(get(P,'J2'),'left',(get(logic.P,'J2').bbox()[1]+get(logic.P,'J2').bbox()[3])/2,W,H,a=0)
    to_edge(get(P,'J365'),'left',22,W,H,a=0)
    # power on the top edge, logic side: Power in (J1) with its diodes and bulk capacitor, and the brake motor
    to_edge(get(P,'J1'),'top',19,W,H); to_edge(get(P,'J533'),'top',29,W,H)
    at(get(P,'D1'),27,16,0); at(get(P,'D2'),27,22.5,0); at(get(P,'C1'),40,15,0); at(get(P,'D3'),17,17,0)
    # M5's small parts, packed by hand around the driver (they were at their old board's spacing)
    for k,r in enumerate(('R514','C501','R515','R501','R502','R503','R504','R505','R506','R513')): at(get(P,r),22+3.5*k,47,90)
    at(get(P,'JP501'),59,47,0)
    at(get(P,'D503'),59.5,63.5,180); at(get(P,'D504'),59.5,69.5,180); at(get(P,'R508'),65,63.5,90); at(get(P,'R509'),65,69.5,90); at(get(P,'R507'),65,57,90)
    for k,r in enumerate(('TP501','TP502','TP503','TP505','TP506','TP507','TP508')): at(get(P,r),14+4*k,41,0)
    at(get(P,'C502'),40,33,0)
    at(get(P,'U1'),17,34,0); at(get(P,'C2'),13.5,29.5,90); at(get(P,'C3'),20.5,29.5,90)
    at(get(P,'D501'),28,31,0); at(get(P,'D502'),28,35,0)
    for r in ('J363','J366'): get(P,r).y+=5
    # Straight gap at x = 69.7 (Zeke, 28 December 2026): the PhotoMOS relays move onto the isolator's line, the ULN2003 and LED resistors with them
    G=69.7
    for r in ('U305','U306'): q=get(P,r); x1,y1,x2,y2=q.bbox(); q.x+=G-(x1+x2)/2
    for r in ('R320','R321','R322','R323'): q=get(P,r); x1,y1,x2,y2=q.bbox(); at(q,58.8,(y1+y2)/2,0)
    at(get(P,'U304'),51.2,15.5,0); at(get(P,'C310'),51.2,1.6,180)
    # battery side, packed into the column right of the gap
    at(get(P,'C305'),75.5,33,90); at(get(P,'C302'),79,33,90)
    at(get(P,'U302'),80,44.5,180); at(get(P,'C303'),85.5,40,90); at(get(P,'C308'),85.5,46,90)
    at(get(P,'R301'),75.5,51,90); at(get(P,'D301'),80.5,51.5,180)
    for r,x in (('R330',74.5),('C330',78),('R331',81.5),('C331',85)): at(get(P,r),x,58,90)
    at(get(P,'U307'),79,65,0); at(get(P,'C332'),85,65,90); at(get(P,'R332'),79,71,0)
    at(get(P,'C306'),90.5,38,90); at(get(P,'R305'),94,38,90); at(get(P,'R304'),92.2,46,0)
    for r in ('U501','JP502','C503','R510'): get(P,r).y-=1.2
    dx,dy,ca=OFF['M3']
    def T(x,y): X,Y=rot(x,y,ca); return X+dx,Y+dy
    cl=[(69.7,0),(69.7,H)]
    print('  gap centreline', [(round(a,1),round(b,1)) for a,b in cl])
    pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in cl)
    extra=f'<polyline points="{pts}" fill="none" stroke="#999" stroke-opacity="0.45" stroke-width="4"/><text x="{cl[-1][0]+4:.1f}" y="{H-1.5:.1f}" font-size="1.8" fill="#666">battery side</text>'
    check('Outputs',W,H,P)
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs')
    render('Outputs board (M3 Sevcon + M5 Brake)',W,H,P,os.path.join(D,'outputs-placement.svg'),extra)
    dump(P,os.path.join(D,'outputs-placement.json'),W,H)
