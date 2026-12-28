import os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from place import *
# Logic board: M1 Core + M2 Safety, plus the two pot inputs moved here from M4 and M5.
# Cable connectors: all on the top edge, latch side out. The link to Outputs (J2) is on the right edge.
W,H=121,70
P=[]
P+=cluster('M1',0,-40,-40,remove={'J1','J10','J11','J12','J13','J14','J15','D1','D2','D3','C1','H2','H4'},
    swap={'D4':('SMA','SS14','B'),'Q1':('SOT23','MMBT3904','B'),'U3':('SOT23','MCP1700T-3302E/TT','B'),'F1':('1812','MF-MSMF050-2','B')},
    move={'H3':(4,H-4,0)})
P+=cluster('M2',200,37,98,ca=90,remove={'J40','J41','J42','H1','H2','H3','H4'},
    swap={'F1':('1812','MF-MSMF010-2','B'),'Q1':('SOT23','MMBT3904','B'),'Q2':('SOT23','MMBT3906','B')})
# pot inputs, from M4 (angle pot) and M5 (actuator pot), with their filters
P+=[frompart('M4','J4','J16',0,0),frompart('M4','R10','R16',0,0),frompart('M4','R11','R17',0,0),frompart('M4','C4','C16',0,0),
    frompart('M5','J34','J17',0,0),frompart('M5','R11','R18',0,0),frompart('M5','R12','R19',0,0),frompart('M5','C4','C17',0,0)]
P+=[new('H2','HOLE','M3',W-4,4,0,'F'),new('H4','HOLE','M3',W-17,H-4,0,'F')]
P+=[new('J2','BOX20','To Outputs',0,0,0,'F','2 x 10 box header')]
for i,(n,x) in enumerate([('GND',80),('+5V',84),('+3V3',88),('VM',92)]):
    P.append(Part(f'TP{i+1}',PARTS['M5']['TP1']['fp'],n,x,H-3,0,'F','new'))

# top edge, left to right: Control box, Lights link, the two pots, E-stop, Neutral switch, AVR ISP
to_edge(get(P,'J6'),'top',16,W,H)
to_edge(get(P,'J8'),'top',33,W,H)
to_edge(get(P,'J16'),'top',44,W,H); to_edge(get(P,'J17'),'top',64,W,H)
to_edge(get(P,'J209'),'top',76,W,H); to_edge(get(P,'J207'),'top',97,W,H)
at(get(P,'J243'),87,5.5,0)
# lights driver beside J8; sensor 3.3 V (U3) between the pots
at(get(P,'Q1'),31,13,0); at(get(P,'R13'),35,13,90); at(get(P,'R14'),35,19.5,90)
y=13.5
for r,x in [('R16',39),('R17',42.5),('C16',46),('U3',50.5),('C4',54.5),('C5',58),('R18',61.5),('R19',65),('C17',68.5)]:
    at(get(P,r),x,y,0 if r=='U3' else 90)
# the link: same orientation as Outputs' J2, so a flat cable runs straight between the boards
to_edge(get(P,'J2'),'right',H-17.4,W,H,a=0)
if __name__=='__main__':
    check('Logic',W,H,P)
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','docs')
    render('Logic board (M1 Core + M2 Safety)',W,H,P,os.path.join(D,'logic-placement.svg'))
    dump(P,os.path.join(D,'logic-placement.json'),W,H)
