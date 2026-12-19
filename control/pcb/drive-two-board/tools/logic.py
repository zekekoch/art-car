import os, sys
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from place import *
W,H=121,76
P=[]
P+=cluster('M1',0,-40,-40,remove={'J1','J10','J11','J12','J13','J14','J15','D1','D2','D3','C1','H2','H4'},
    swap={'D4':('SMA','SS14','B'),'Q1':('SOT23','MMBT3904','B'),'U3':('SOT23','MCP1700T-3302E/TT','B'),'F1':('1812','MF-MSMF050-2','B')},
    move={'J8':(117.5,62,-90),'H3':(4,72,0)})
for p in P:
    if p.origin.split()[-1] in ('Q1','U3','C4','C5','R5','R6','R13','R14') and p.origin.split()[-2]=='M1': p.x+=14; p.y-=2
P+=cluster('M2',200,37,98,ca=90,remove={'J40','J41','J42','H1','H2','H3','H4'},
    swap={'F1':('1812','MF-MSMF010-2','B'),'Q1':('SOT23','MMBT3904','B'),'Q2':('SOT23','MMBT3906','B')})
for p in P:
    if p.ref=='J209': p.x,p.y,p.a=78,4.5,180
P+=[new('H2','HOLE','M3',117,4,0,'F'),new('H4','HOLE','M3',117,72,0,'F')]
P+=[new('J2','IDC26','To Outputs',31,65,90,'F','2 x 13 latched')]
for i,(n,x) in enumerate([('GND',88),('+5V',92),('+3V3',96),('VM',100)]):
    P.append(Part(f'TP{i+1}',PARTS['M5']['TP1']['fp'],n,x,73,0,'F','new'))
if __name__=='__main__':
    check('Logic',W,H,P)
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs')
    render('Logic board (M1 Core + M2 Safety)',W,H,P,os.path.join(D,'logic-placement.svg'))
    dump(P,os.path.join(D,'logic-placement.json'),W,H)
