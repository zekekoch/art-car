"""Stand-in for check_gaps.py on KiCad 7, whose DRC cannot be asked for every gap: measures the pad-to-track gaps itself.
Lists gaps of 0.79 to 1.10 mm more than 3 mm from any gap the 1/32" end mill cannot enter (control/pcb/CLAUDE.md, Layout).
Pads are taken as rectangles, so a round pad's gap reads a little small. check_gaps.py on a Mac has the last word.
usage (KiCad's Python): check_gaps7.py <board.kicad_pcb> [report.txt]"""
import math, sys, pcbnew
b=pcbnew.LoadBoard(sys.argv[1]); M=1e6
seg=[(t.GetStart().x/M,t.GetStart().y/M,t.GetEnd().x/M,t.GetEnd().y/M,t.GetWidth()/M/2,t.GetNetname()) for t in b.GetTracks()]
pads=[]
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox(); pads.append((q.GetLeft()/M,q.GetTop()/M,q.GetRight()/M,q.GetBottom()/M,p.GetNetname(),f.GetReference()+'.'+p.GetNumber()))
def dps(r,x,y): return math.hypot(max(r[0]-x,0,x-r[2]),max(r[1]-y,0,y-r[3]))
pts=[]
for s in seg:
    n=max(1,int(math.dist(s[:2],s[2:4])/.1))
    for k in range(n+1): pts.append((s[0]+(s[2]-s[0])*k/n,s[1]+(s[3]-s[1])*k/n,s[4],s[5]))
tight=[];cand={}
out=[]
e = b.GetBoardEdgesBoundingBox(); ox, oy = e.GetX() / M, e.GetY() / M
grid={}
for q in pts: grid.setdefault((int(q[0]//2),int(q[1]//2)),[]).append(q)
def near(x0,y0,x1,y1):
    for i in range(int(x0//2)-1,int(x1//2)+2):
        for j in range(int(y0//2)-1,int(y1//2)+2): yield from grid.get((i,j),())
for r in pads:
    for x,y,w,n in near(*r[:4]):
        if n==r[4]: continue
        d=dps(r,x,y)-w
        if d<.79: tight.append((x,y))
        elif d<=1.10:
            k=(r[5],n)
            if k not in cand or d<cand[k][0]: cand[k]=(d,x,y)
for x,y,w,n in pts:
    for X,Y,W,N in near(x,y,x,y):
        if N!=n and math.hypot(X-x,Y-y)-w-W<.79: tight.append((x,y)); break
for i,r in enumerate(pads):
    for q in pads[i+1:]:
        if r[4]!=q[4] and math.hypot(max(r[0]-q[2],q[0]-r[2],0),max(r[1]-q[3],q[1]-r[3],0))<.79: tight.append(((max(r[0],q[0])+min(r[2],q[2]))/2,(max(r[1],q[1])+min(r[3],q[3]))/2))
for k,(d,x,y) in sorted(cand.items()):
    m=min(math.hypot(x-a,y-c) for a,c in tight)
    if m > 3:
        out.append('%s to %s: %.2f mm at (%.1f, %.1f)' % (k[0], k[1], d, x - ox, y - oy))
out.append('%d gaps of 0.79 to 1.10 mm that the 1/32" end mill cuts alone' % len(out))
print('\n'.join(out))
if len(sys.argv) > 2:
    open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
