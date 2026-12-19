import os, sys
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from place import *
W,H=121,97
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
m3=placed('M3',300,90,44,1.5,remove={'J60','J61','J62','JP1','R6','U3','A1','R2','R3','H1','H2','H3','H4'},
    swap={'U4':('SOIC16','ULN2003ADR','B'),'C3':('C1206','10u','B')})
for p in m3:
    if p.ref=='U301': p.val='ISO7710FDR'
    if p.ref=='J364': p.fp=SL3; p.val='Sevcon throttle'
P+=m3
P+=placed('M4',400,-90,12,42.5,remove={'J20','H1','H2','H3','H4'},swap={'F1':('1812','MF-MSMF050-2','B')})
P+=placed('M5',500,90,60,50,remove={'J30','J31','J32','H1','H2','H3','H4'},
    swap={'D1':('SOD123','1N4148W','B'),'D2':('SOD123','1N4148W','B'),'J33':('MF2','To actuator motor','F')})
# power entry, from M1
P+=[new('J1','MF4','Power in',22,4,0,'F','Mini-Fit Jr. 2 x 2'),
    frompart('M1','D1','D1',27,22,180),frompart('M1','D2','D2',27,29,180),frompart('M1','C1','C1',30,38.5,0),frompart('M1','D3','D3',38,24)]
P+=[new('J2','IDC26','To Logic',5,25,0,'F','2 x 13 latched')]
P+=[new('H1','HOLE','M3',15.5,3.5,0,'F'),new('H2','HOLE','M3',W-3.5,3.5,0,'F'),new('H3','HOLE','M3',3.5,H-3.5,0,'F'),new('H4','HOLE','M3',W-3.5,H-3.5,0,'F')]
# throttle filter and buffer, battery side of M3 (positions refined by hand)
FILT=[('U307','SOIC8','MCP6002'),('R330','R1206','10k'),('C330','C1206','0.01u'),('R331','R1206','100k'),('C331','C1206','0.001u'),('R332','R1206','330'),('C332','C1206','0.1u')]
if __name__=='__main__':
    pos={'U307':(113,24,0),'R330':(108,14,90),'C330':(111,14,90),'R331':(114,14,90),'C331':(117,14,90),'R332':(110,32,0),'C332':(116,31,90)}
    for r,k,v in FILT: x,y,a=pos[r]; P.append(new(r,k,v,x,y,a,'B'))
    for p in P:
        if p.ref=='J533': p.x,p.y,p.a=110,48,90
        if p.ref=='D501': p.x,p.y,p.a=106,66,0
        if p.ref=='D502': p.x,p.y,p.a=106,70.5,0
        if p.ref=='J365': p.y-=1.2

    dx,dy,ca=OFF['M3']
    def T(x,y): X,Y=rot(x,y,ca); return X+dx,Y+dy
    cl=[T(x,y) for x,y in [(90,0+0*1) if False else (90,40),(90,78),(65,78),(65,120)]]
    cl.append((W, cl[-1][1])); cl.insert(0,(cl[0][0],0))
    print('  gap centreline', [(round(a,1),round(b,1)) for a,b in cl])
    pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in cl)
    extra=f'<polyline points="{pts}" fill="none" stroke="#999" stroke-opacity="0.45" stroke-width="4"/><text x="{cl[0][0]+3:.1f}" y="{cl[0][1]+3:.1f}" font-size="1.8" fill="#666">battery side</text>'
    check('Outputs',W,H,P)
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs')
    render('Outputs board (M3 Sevcon + M4 Steering + M5 Brake)',W,H,P,os.path.join(D,'outputs-placement.svg'),extra)
    dump(P,os.path.join(D,'outputs-placement.json'),W,H)
