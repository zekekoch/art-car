"""MC-480 conversion sketch: plan, side and end views in one SVG.

Inches. x runs from the rear bumper (0) to the front bumper (126); forward is right.
z is lateral, +z is the driver's left. y is height above ground.
Catalog numbers are from Motrec's MC-480 page and the Fairchild MC-480 Lithium sheet;
anything marked est. is read off the manual drawings and must be measured on a real unit.
Run:  python3 make_plan.py > plan.svg
"""
import math

# --- MC-480 catalog / manual numbers -------------------------------------------------
L, W, WB = 126.0, 45.0, 56.0          # overall length, width, wheelbase (catalog)
DECK_H, DECK_L = 31.0, 76.0           # deck height and length (catalog)
CLEAR = 6.0                           # ground clearance (catalog)
TIRE_D, TIRE_W = 18.0, 5.7            # 5.7x8 LRD pneumatic (catalog); HD ships 500x8 solid
TRACK = 38.0                          # est.: 45 in overall less one tire width each side
REAR_AXLE = 28.0                      # est. from the manual drawings; front = rear + 56
FRONT_AXLE = REAR_AXLE + WB
RAIL_TOP, RAIL_BOT = 29.0, 25.0       # est. chassis rail under the deck
STOCK_FLOOR = 17.0                    # est. cab floor
STOCK_SEAT, STOCK_BACK = 34.0, 54.0   # est. cushion; 54 in = catalog overall height
STOCK_WHEEL = (112.0, 45.0)           # est. steering-wheel hub (x, y)
GEARBOX = (119.0, 20.0)               # est. steering gearbox on the front cross member

# --- pod geometry from loveseat.md / the B-248 study ---------------------------------
R, R_DRV = 24.0, 26.0                 # passenger pod radius (48 wide), driver pod (52 wide)
SIDE_X = 33.0                         # side pod centres fore/aft of the pattern centre (18 in walkway)
RAIL_Z = W / 2                        # carrier rails sit on the deck edges
SIDE_Z = RAIL_Z                       # D pods: the flat face is the rail face, the arc is 24 in deep
LEG = 0.0                             # 48 x 24 pods have no legs over the deck
DRV_LEG = 16.0                        # driver pod keeps a 16 in floor forward for the pedals and gate
ARM_OUT = 20.0                        # pod arms reach this far outboard of the rail under the pod floor
RCV_LEN = 20.0                        # end-pod longitudinal receivers, lower tier
TIER = 3.5                            # end-pod receivers sit one tube height below the cross receivers
RCV_SPACING = 28.0                    # two receiver arms per pod, 28 in apart
RCV_H, RCV_W = 3.5, 2.5               # 2.5 x 3.5 receiver tube
RIM = 25.0                            # rim / backrest above the pod floor
PATTERN_SHIFT = -11.0                 # pod pattern centre relative to the body centre: -7 puts it on the
                                      # wheelbase centre (est.), a further -4 biases the load to the drive axle
XC = L / 2 + PATTERN_SHIFT            # pod-pattern centre, measured from the rear bumper

FLOOR = DECK_H                        # pod floor = deck height (carrier top flush with the deck)
REAR_POD_X = XC - SIDE_X - R                                          # flat face flush with the side pods' rear edge
DRV_POD_X = XC + SIDE_X + R + math.sqrt(R_DRV ** 2 - RAIL_Z ** 2)     # arc clears the front side pods' front corners
WHEEL_NEW = (DRV_POD_X + 12.0, FLOOR + 27.0)                          # 12 in ahead of pod centre, 27 in up

pods = [  # (name, xc, zc, radius, leg, arc direction in the plan: angle the arc faces)
    ('rear', REAR_POD_X, 0.0, R, 0.0, math.pi),
    ('rear left', XC - SIDE_X, SIDE_Z, R, LEG, math.pi / 2),
    ('rear right', XC - SIDE_X, -SIDE_Z, R, LEG, -math.pi / 2),
    ('front left', XC + SIDE_X, SIDE_Z, R, LEG, math.pi / 2),
    ('front right', XC + SIDE_X, -SIDE_Z, R, LEG, -math.pi / 2),
    ('driver', DRV_POD_X, 0.0, R_DRV, DRV_LEG, math.pi),  # arc faces rearward, legs run forward
]

# --- drawing helpers ------------------------------------------------------------------
S = 4.2                                # px per inch
INK, GREY, TEAL, AMBER, RED, PALE = '#263e3b', '#8a938f', '#477d78', '#b07932', '#b8322f', '#e6d6b5'
out = []
def add(s): out.append(s)
def px(v): return f'{v:.1f}'

def text(x, y, s, size=11, anchor='start', fill=INK, weight='normal', angle=0):
    tr = f' transform="rotate({angle} {px(x)} {px(y)})"' if angle else ''
    add(f'<text x="{px(x)}" y="{px(y)}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}"{tr}>{s}</text>')

def dim_h(X, x0, x1, y, label, above=True):
    add(f'<path d="M{px(X(x0))},{px(y)}H{px(X(x1))}M{px(X(x0))},{px(y-5)}v10M{px(X(x1))},{px(y-5)}v10" stroke="{GREY}" fill="none"/>')
    text((X(x0) + X(x1)) / 2, y - 4 if above else y + 13, label, 10, 'middle', GREY)

def dim_v(Y, y0, y1, x, label):
    add(f'<path d="M{px(x)},{px(Y(y0))}V{px(Y(y1))}M{px(x-5)},{px(Y(y0))}h10M{px(x-5)},{px(Y(y1))}h10" stroke="{GREY}" fill="none"/>')
    text(x + 5, (Y(y0) + Y(y1)) / 2 + 3, label, 10, 'start', GREY)

def pod_outline(p):
    """U outline in car coordinates: half round + two legs back to the rail/end face."""
    name, xc, zc, r, leg, d = p
    pts = []
    for i in range(0, 49):
        a = d - math.pi / 2 + i * math.pi / 48
        pts.append((xc + r * math.cos(a), zc + r * math.sin(a)))
    # legs: from each arc end, back along -d for `leg`
    for t in (r, -r):
        ex, ez = xc - math.sin(d) * t, zc + math.cos(d) * t
        pts.append((ex - math.cos(d) * leg, ez - math.sin(d) * leg))
    return pts

# =====================================================================================
WIDTH, HEIGHT = 1120, 1960
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Helvetica,Arial,sans-serif">')
add(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#f4f3ed"/>')
add('<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
    '<line x1="0" y1="0" x2="0" y2="6" stroke="#b8322f" stroke-width="1"/></pattern></defs>')
text(50, 40, 'ART CAR V2 / DONOR STUDY / 18 SEPTEMBER 2026', 11)
text(50, 68, 'Motrec MC-480 HD as the base: six-pod carrier, driver pod, raised steering column', 24, weight='bold')
def axle_split(per_pod=300, curb=1576, curb_front=0.5):
    items = [(curb, REAR_AXLE + curb_front * WB), (128, REAR_POD_X - 8), (200, DRV_POD_X), (256, XC - SIDE_X), (256, XC + SIDE_X), (625, XC),
             (per_pod, REAR_POD_X - 12.7), (per_pod, DRV_POD_X - 12.7), (2 * per_pod, XC - SIDE_X), (2 * per_pod, XC + SIDE_X)]
    gross = sum(w for w, _ in items); mx = sum(w * x for w, x in items) / gross
    front = gross * (mx - REAR_AXLE) / WB
    return gross, front, gross - front
GROSS, FRONT, REAR = axle_split()
text(50, 122, f'Pods 48 × 24 (D-shaped, flat face on the rail). Pattern centred {-PATTERN_SHIFT:.0f} in behind the body centre, {-(PATTERN_SHIFT + 7):.0f} in behind the estimated wheelbase centre: '
     f'12 riders ≈ {GROSS:,.0f} lb gross, {FRONT:,.0f} front / {REAR:,.0f} rear ({100*REAR/GROSS:.0f}% on the drive axle).', 11, fill=GREY)
text(50, 90, 'Inches · forward is right · grey = stock MC-480 (catalog and manual) · red hatch = remove · amber = new carrier and receivers · teal = pods', 11, fill=GREY)
text(50, 106, 'Positions marked est. are read from the manual drawings and must be measured on a real unit before anything is cut.', 11, fill=GREY)

# ---------------------------------------------------------------- PLAN VIEW
ox, oy = 210, 480                       # px origin of the plan: x=0 (rear bumper), z=0 (centre line)
X = lambda x: ox + x * S
Z = lambda z: oy - z * S
text(50, 160, 'PLAN', 13, weight='bold')

# pods (teal fill, drawn first so the carrier reads on top of the legs)
for p in pods:
    pts = pod_outline(p)
    add('<polygon points="' + ' '.join(f'{px(X(x))},{px(Z(z))}' for x, z in pts) + f'" fill="#d9e7e5" stroke="{TEAL}" stroke-width="1.5"/>')
    name, xc, zc, r, leg, d = p
    # cushion arc hint
    lz = zc + (12 if zc > 0 else -12 if zc < 0 else 0)
    lx = xc - 10 if name == 'rear' else xc
    text(X(lx), Z(lz) + 4, name, 9, 'middle', TEAL)

# stock body
add(f'<rect x="{px(X(0))}" y="{px(Z(W/2))}" width="{px(L*S)}" height="{px(W*S)}" fill="none" stroke="{GREY}" stroke-width="1.5"/>')
add(f'<line x1="{px(X(DECK_L))}" y1="{px(Z(W/2))}" x2="{px(X(DECK_L))}" y2="{px(Z(-W/2))}" stroke="{GREY}" stroke-dasharray="4 3"/>')
text(X(38), Z(SIDE_Z + R + 17), 'deck 76 × 45: plywood removed, carrier floor replaces it', 9, 'middle', GREY)
for side in (1, -1):
    add(f'<rect x="{px(X(XC - 8))}" y="{px(Z(max(side*RAIL_Z, side*(RAIL_Z+24))))}" width="{px(16*S)}" height="{px(24*S)}" fill="none" stroke="{TEAL}" stroke-dasharray="3 2"/>')
    text(X(XC), Z(side*(RAIL_Z+12)) + 3, 'stairs', 8, 'middle', TEAL)
# tires
for ax in (REAR_AXLE, FRONT_AXLE):
    for zc in (TRACK / 2, -TRACK / 2):
        add(f'<rect x="{px(X(ax - TIRE_D/2))}" y="{px(Z(zc + TIRE_W/2))}" width="{px(TIRE_D*S)}" height="{px(TIRE_W*S)}" fill="#33433e"/>')
# stock seats and wheel: remove
for zc in (10.5, -10.5):
    add(f'<rect x="{px(X(88))}" y="{px(Z(zc + 9))}" width="{px(18*S)}" height="{px(18*S)}" fill="url(#hatch)" stroke="{RED}" stroke-dasharray="3 2"/>')
add(f'<rect x="{px(X(76))}" y="{px(Z(W/2))}" width="{px(4*S)}" height="{px(W*S)}" fill="url(#hatch)" stroke="{RED}" stroke-dasharray="3 2"/>')
add(f'<circle cx="{px(X(STOCK_WHEEL[0]))}" cy="{px(Z(10.5))}" r="{px(6.5*S)}" fill="none" stroke="{RED}" stroke-dasharray="3 2"/>')
text(X(97), Z(SIDE_Z + R + 8), 'bucket seats (bolt-on rails), seat-back bulkhead and dash top: remove', 9, 'middle', RED)
# carrier rails and receivers
for zc in (RAIL_Z - 1, -(RAIL_Z - 1)):
    add(f'<rect x="{px(X(0))}" y="{px(Z(zc + 1))}" width="{px(L*S)}" height="{px(2*S)}" fill="{PALE}" stroke="{AMBER}"/>')
for xr in (XC - SIDE_X - 14, XC - SIDE_X + 14, XC + SIDE_X - 14, XC + SIDE_X + 14):
    add(f'<rect x="{px(X(xr - RCV_W/2))}" y="{px(Z(W/2 + 1))}" width="{px(RCV_W*S)}" height="{px((W+2)*S)}" fill="{PALE}" stroke="{AMBER}"/>')
# side-pod arms: 2x3 on edge, from inside the cross receiver out under the pod floor
for xr in (XC - SIDE_X - 14, XC - SIDE_X + 14, XC + SIDE_X - 14, XC + SIDE_X + 14):
    for side in (1, -1):
        z0, z1 = side * 6, side * (RAIL_Z + ARM_OUT)
        add(f'<rect x="{px(X(xr - 1))}" y="{px(Z(max(z0, z1)))}" width="{px(2*S)}" height="{px(abs(z1 - z0)*S)}" fill="none" stroke="{AMBER}" stroke-width="1.2"/>')
# end-pod longitudinal receivers (lower tier, dashed: they sit under the cross receivers) and arms
for zc in (14, -14):
    add(f'<rect x="{px(X(0))}" y="{px(Z(zc + RCV_W/2))}" width="{px(RCV_LEN*S)}" height="{px(RCV_W*S)}" fill="none" stroke="{AMBER}" stroke-dasharray="4 2"/>')
    add(f'<rect x="{px(X(L - RCV_LEN - 10))}" y="{px(Z(zc + RCV_W/2))}" width="{px((RCV_LEN + 10)*S)}" height="{px(RCV_W*S)}" fill="none" stroke="{AMBER}" stroke-dasharray="4 2"/>')
    # rear arm: from inside the receiver, past the bumper, under the rear pod to 4 in short of its rim
    add(f'<rect x="{px(X(REAR_POD_X - R + 4))}" y="{px(Z(zc + 1))}" width="{px((RCV_LEN - 2 - (REAR_POD_X - R + 4))*S)}" height="{px(2*S)}" fill="none" stroke="{AMBER}" stroke-width="1.2"/>')
    # driver arm: from inside the receiver forward to the gate
    add(f'<rect x="{px(X(L - RCV_LEN - 8))}" y="{px(Z(zc + 1))}" width="{px((DRV_POD_X + DRV_LEG - (L - RCV_LEN - 8))*S)}" height="{px(2*S)}" fill="none" stroke="{AMBER}" stroke-width="1.2"/>')
# new wheel
add(f'<circle cx="{px(X(WHEEL_NEW[0]))}" cy="{px(Z(0))}" r="{px(6.5*S)}" fill="none" stroke="{INK}" stroke-width="1.5"/>')
add(f'<line x1="{px(X(GEARBOX[0]))}" y1="{px(Z(10.5))}" x2="{px(X(WHEEL_NEW[0]))}" y2="{px(Z(0))}" stroke="{INK}" stroke-dasharray="2 2"/>')
text(X(WHEEL_NEW[0]), Z(-10), 'wheel', 9, 'middle')
# walkway
text(X(XC), Z(SIDE_Z + 20), '18 in walkway (stair module)', 9, 'middle', TEAL)
text(X(XC), Z(-SIDE_Z - 20), '18 in walkway', 9, 'middle', TEAL)
# axle centre lines
for ax, lab in ((REAR_AXLE, 'rear axle (est.)'), (FRONT_AXLE, 'front axle (est.)')):
    add(f'<line x1="{px(X(ax))}" y1="{px(Z(W/2 + 6))}" x2="{px(X(ax))}" y2="{px(Z(-W/2 - 6))}" stroke="{GREY}" stroke-dasharray="6 3"/>')
    text(X(ax), Z(-W/2 - 9), lab, 8, 'middle', GREY)
# dimensions
dim_h(X, 0, L, Z(-SIDE_Z - R - 14), '126 overall', above=False)
dim_h(X, REAR_AXLE, FRONT_AXLE, Z(-SIDE_Z - R - 30), '56 wheelbase', above=False)
pod_min = REAR_POD_X - R
pod_max = DRV_POD_X + DRV_LEG
dim_h(X, pod_min, pod_max, Z(-SIDE_Z - R - 46), f'{pod_max - pod_min:.0f} rim to gate', above=False)
dim_v(Z, -(W/2), W/2, X(pod_max) + 22, '45')
dim_v(Z, -(SIDE_Z + R), SIDE_Z + R, X(pod_max) + 60, f'{2*(SIDE_Z + R):.0f} over pods')
text(X(XC - SIDE_X), Z(SIDE_Z + R + 6), '28 in receiver spacing', 8, 'middle', AMBER)

# ---------------------------------------------------------------- SIDE VIEW
oy2 = 1290
Y = lambda y: oy2 - y * S
text(50, 960, 'SIDE ELEVATION (driver’s side)', 13, weight='bold')
# ground
add(f'<line x1="{px(X(pod_min - 10))}" y1="{px(Y(0))}" x2="{px(X(pod_max + 10))}" y2="{px(Y(0))}" stroke="{INK}"/>')
# stock: rails, deck, battery box, cowl, tires
add(f'<rect x="{px(X(4))}" y="{px(Y(RAIL_TOP))}" width="{px((L-8)*S)}" height="{px((RAIL_TOP-RAIL_BOT)*S)}" fill="#cfd4d1" stroke="{GREY}"/>')
add(f'<rect x="{px(X(34))}" y="{px(Y(RAIL_BOT))}" width="{px(36*S)}" height="{px((RAIL_BOT-12)*S)}" fill="none" stroke="{GREY}" stroke-dasharray="3 2"/>')
text(X(52), Y(18), 'battery box (roll-out option)', 8, 'middle', GREY)
add(f'<rect x="{px(X(0))}" y="{px(Y(DECK_H))}" width="{px(DECK_L*S)}" height="{px((DECK_H-RAIL_TOP)*S)}" fill="none" stroke="{GREY}" stroke-dasharray="3 2"/>')
# cowl / dash stock silhouette
cowl = [(DECK_L, RAIL_TOP), (DECK_L, STOCK_FLOOR), (104, STOCK_FLOOR), (104, DECK_H), (118, DECK_H), (122, 40), (L, 40), (L, RAIL_BOT)]
add('<polyline points="' + ' '.join(f'{px(X(x))},{px(Y(y))}' for x, y in cowl) + f'" fill="none" stroke="{GREY}"/>')
# stock seat
seat = [(86, STOCK_FLOOR), (86, STOCK_BACK), (89, STOCK_BACK), (90, STOCK_SEAT), (106, STOCK_SEAT), (106, STOCK_SEAT - 5), (90, STOCK_SEAT - 5)]
add('<polygon points="' + ' '.join(f'{px(X(x))},{px(Y(y))}' for x, y in seat) + f'" fill="url(#hatch)" stroke="{RED}" stroke-dasharray="3 2"/>')
add(f'<rect x="{px(X(104))}" y="{px(Y(40))}" width="{px(22*S)}" height="{px(9*S)}" fill="url(#hatch)" stroke="{RED}" stroke-dasharray="3 2"/>')
text(X(96), Y(STOCK_BACK + 4), 'stock seat, 54 in overall height', 9, 'middle', RED)
text(X(L + 3), Y(27), 'dash top and cowl cut down to 31', 8, 'start', RED)
# stock column
add(f'<line x1="{px(X(GEARBOX[0]))}" y1="{px(Y(GEARBOX[1]))}" x2="{px(X(STOCK_WHEEL[0]))}" y2="{px(Y(STOCK_WHEEL[1]))}" stroke="{RED}" stroke-width="2" stroke-dasharray="4 2"/>')
add(f'<line x1="{px(X(STOCK_WHEEL[0]-1.5))}" y1="{px(Y(STOCK_WHEEL[1]-6))}" x2="{px(X(STOCK_WHEEL[0]+1.5))}" y2="{px(Y(STOCK_WHEEL[1]+6))}" stroke="{RED}" stroke-width="3"/>')
# tires
for ax in (REAR_AXLE, FRONT_AXLE):
    add(f'<circle cx="{px(X(ax))}" cy="{px(Y(TIRE_D/2))}" r="{px(TIRE_D/2*S)}" fill="#33433e"/>')
    add(f'<circle cx="{px(X(ax))}" cy="{px(Y(TIRE_D/2))}" r="{px(4*S)}" fill="#f4f3ed"/>')
# motor + diff at rear axle
add(f'<rect x="{px(X(REAR_AXLE+8))}" y="{px(Y(15))}" width="{px(12*S)}" height="{px(9*S)}" fill="none" stroke="{GREY}"/>')
text(X(REAR_AXLE+14), Y(3), 'AC motor / diff', 8, 'middle', GREY)
# carrier: receiver tubes flush with the deck line, full length
add(f'<rect x="{px(X(0))}" y="{px(Y(DECK_H))}" width="{px(L*S)}" height="{px(RCV_H*S)}" fill="{PALE}" stroke="{AMBER}"/>')
# pods in profile: rear pod, side pods (rear and front), driver pod
def pod_profile(x0, x1, gate=None, rim=RIM, floor=FLOOR):
    pts = [(x0, floor), (x0, floor + rim), (x1, floor + rim), (x1, floor)]
    add('<polygon points="' + ' '.join(f'{px(X(x))},{px(Y(y))}' for x, y in pts) + f'" fill="#d9e7e5" stroke="{TEAL}" stroke-width="1.5" fill-opacity="0.45"/>')
    add(f'<line x1="{px(X(x0))}" y1="{px(Y(floor+17))}" x2="{px(X(x1))}" y2="{px(Y(floor+17))}" stroke="{TEAL}" stroke-dasharray="2 2"/>')
pod_profile(REAR_POD_X - R, REAR_POD_X)
pod_profile(XC - SIDE_X - R, XC - SIDE_X + R)
pod_profile(XC + SIDE_X - R, XC + SIDE_X + R)
# driver pod: arc at the rear, legs forward, low gate at the front
dx0, dx1 = DRV_POD_X - R_DRV, DRV_POD_X + DRV_LEG
drv = [(dx0, FLOOR), (dx0, FLOOR + RIM), (dx0 + 10, FLOOR + RIM), (dx0 + 14, FLOOR + 12), (dx1, FLOOR + 12), (dx1, FLOOR)]
add('<polygon points="' + ' '.join(f'{px(X(x))},{px(Y(y))}' for x, y in drv) + f'" fill="#d9e7e5" stroke="{TEAL}" stroke-width="1.5" fill-opacity="0.45"/>')
text(X(DRV_POD_X + 4), Y(FLOOR + 8), 'driver pod', 9, 'middle', TEAL)
text(X(XC - SIDE_X), Y(FLOOR + 6), 'rear side pod', 9, 'middle', TEAL)
text(X(XC + SIDE_X), Y(FLOOR + 6), 'front side pod', 9, 'middle', TEAL)
text(X(REAR_POD_X - 12), Y(FLOOR + 6), 'rear pod', 9, 'middle', TEAL)
# lower-tier receivers under the cross tubes at both ends, and the arms that rise out of them
for x0, x1, xa0, xa1 in ((0, RCV_LEN, REAR_POD_X - R + 4, RCV_LEN - 2), (L - RCV_LEN - 10, L, L - RCV_LEN - 8, DRV_POD_X + DRV_LEG)):
    add(f'<rect x="{px(X(x0))}" y="{px(Y(DECK_H - RCV_H))}" width="{px((x1 - x0)*S)}" height="{px(RCV_H*S)}" fill="{PALE}" stroke="{AMBER}" stroke-dasharray="4 2"/>')
    # arm: engaged length at the lower tier, then a 3.5 in rise just outside the bumper, then level under the pod floor
    bx = 0 - 2 if x0 == 0 else L + 2
    lo = DECK_H - RCV_H
    if x0 == 0:
        pts = [(xa1, lo + 0.5), (bx, lo + 0.5), (bx, lo + TIER + 0.5), (xa0, lo + TIER + 0.5), (xa0, lo + TIER + 3), (bx - 3, lo + TIER + 3), (bx - 3, lo + 3), (xa1, lo + 3)]
    else:
        pts = [(xa0, lo + 0.5), (bx, lo + 0.5), (bx, lo + TIER + 0.5), (xa1, lo + TIER + 0.5), (xa1, lo + TIER + 3), (bx + 3, lo + TIER + 3), (bx + 3, lo + 3), (xa0, lo + 3)]
    add('<polygon points="' + ' '.join(f'{px(X(x))},{px(Y(y))}' for x, y in pts) + f'" fill="{AMBER}" fill-opacity="0.6" stroke="{AMBER}"/>')
text(X(REAR_POD_X - R), Y(DECK_H - RCV_H - 9), 'end-pod receivers one tier down (24–27.5), 20 in engaged; the 2×3 arm rises 3.5 in outside the bumper, like a rise shank', 8, 'start', AMBER)
# stair module in the walkway
for i in range(3):
    add(f'<rect x="{px(X(XC - 8))}" y="{px(Y(8*(i+1)))}" width="{px(16*S)}" height="{px(8*S)}" fill="none" stroke="{TEAL}" stroke-dasharray="2 2"/>')
text(X(XC), Y(FLOOR - 4), 'stairs', 8, 'middle', TEAL)
# new column: gearbox -> u-joint -> long middle shaft -> support bearing on the driver console -> wheel
uj1 = (GEARBOX[0] - 1, GEARBOX[1] + 8)
sup = (WHEEL_NEW[0] - 4, WHEEL_NEW[1] - 4)
add(f'<polyline points="{px(X(GEARBOX[0]))},{px(Y(GEARBOX[1]))} {px(X(uj1[0]))},{px(Y(uj1[1]))} {px(X(sup[0]))},{px(Y(sup[1]))} {px(X(WHEEL_NEW[0]))},{px(Y(WHEEL_NEW[1]))}" fill="none" stroke="{INK}" stroke-width="2.5"/>')
for cx, cy in (uj1, sup):
    add(f'<circle cx="{px(X(cx))}" cy="{px(Y(cy))}" r="4" fill="{INK}"/>')
add(f'<rect x="{px(X(GEARBOX[0]-3))}" y="{px(Y(GEARBOX[1]+3))}" width="{px(6*S)}" height="{px(6*S)}" fill="{INK}"/>')
add(f'<line x1="{px(X(WHEEL_NEW[0]-2))}" y1="{px(Y(WHEEL_NEW[1]-6.5))}" x2="{px(X(WHEEL_NEW[0]+2))}" y2="{px(Y(WHEEL_NEW[1]+6.5))}" stroke="{INK}" stroke-width="3"/>')
mid_len = math.hypot(sup[0] - uj1[0], sup[1] - uj1[1])
mid_ang = math.degrees(math.atan2(sup[1] - uj1[1], sup[0] - uj1[0]))
text(X(sup[0]) - 8, Y(sup[1] + 12), f'new middle shaft ≈{mid_len:.0f} in at {mid_ang:.0f}°, support bearing on the driver console', 9, 'end')
text(X(STOCK_WHEEL[0]) - 6, Y(STOCK_WHEEL[1] + 3), 'stock column', 8, 'end', RED)
text(X(GEARBOX[0]), Y(GEARBOX[1] - 5), 'stock gearbox + pitman', 8, 'middle')
# pedals on the pod floor
add(f'<rect x="{px(X(DRV_POD_X + 4))}" y="{px(Y(FLOOR + 3))}" width="{px(5*S)}" height="{px(3*S)}" fill="{INK}"/>')
text(X(DRV_POD_X + 10), Y(FLOOR - 7), 'pedals + master cylinder move up to the pod floor', 8, 'start')
# dimensions
dim_v(Y, 0, DECK_H, X(pod_min - 8), '31 deck / pod floor')
dim_v(Y, FLOOR, FLOOR + RIM, X(pod_min - 8), '25 rim')
dim_v(Y, 0, WHEEL_NEW[1], X(pod_max + 8), f'{WHEEL_NEW[1]:.0f} wheel')
dim_v(Y, 0, CLEAR, X(REAR_AXLE + 26), '6')
dim_h(X, 0, pod_max, Y(-12), f'{pod_max:.0f} bumper-to-gate ({pod_max - L:.0f} past the front bumper)', above=False)
dim_h(X, pod_min, 0, Y(-12), f'{-pod_min:.0f} behind', above=False)
text(X(FRONT_AXLE), Y(-24), f'driver pod occupants sit ≈{DRV_POD_X - 12.7 - FRONT_AXLE:.0f} in ahead of the front axle; rear pod occupants ≈{REAR_AXLE - (REAR_POD_X - 12.7):.0f} in behind the rear axle', 9, 'middle', GREY)

# ---------------------------------------------------------------- END VIEW
ox3, oy3 = 560, 1700
XE = lambda z: ox3 - z * S * 0.75
YE = lambda y: oy3 - y * S * 0.75
text(50, 1430, 'END VIEW (from the rear, 3/4 scale)', 13, weight='bold')
add(f'<line x1="{px(XE(75))}" y1="{px(YE(0))}" x2="{px(XE(-75))}" y2="{px(YE(0))}" stroke="{INK}"/>')
for zc in (TRACK / 2, -TRACK / 2):
    add(f'<rect x="{px(XE(zc + TIRE_W/2))}" y="{px(YE(TIRE_D))}" width="{px(TIRE_W*S*0.75)}" height="{px(TIRE_D*S*0.75)}" fill="#33433e"/>')
add(f'<rect x="{px(XE(W/2))}" y="{px(YE(RAIL_TOP))}" width="{px(W*S*0.75)}" height="{px((RAIL_TOP-RAIL_BOT)*S*0.75)}" fill="#cfd4d1" stroke="{GREY}"/>')
add(f'<rect x="{px(XE(W/2 + 1))}" y="{px(YE(DECK_H))}" width="{px((W+2)*S*0.75)}" height="{px(RCV_H*S*0.75)}" fill="{PALE}" stroke="{AMBER}"/>')
for side in (1, -1):
    # receiver arm + pod floor + wall
    z_in, z_out = side * (W/2 + 1), side * (RAIL_Z + ARM_OUT)
    add(f'<rect x="{px(min(XE(z_in), XE(z_out)))}" y="{px(YE(DECK_H))}" width="{px(abs(XE(z_in) - XE(z_out)))}" height="{px(RCV_H*S*0.75)}" fill="{PALE}" stroke="{AMBER}" stroke-dasharray="3 2"/>')
    z_out = side * (SIDE_Z + R)
    wall = [(z_out, FLOOR), (z_out, FLOOR + RIM), (z_out - side * 3, FLOOR + RIM), (z_out - side * 3, FLOOR + 3), (side * RAIL_Z, FLOOR + 3), (side * RAIL_Z, FLOOR)]
    add('<polygon points="' + ' '.join(f'{px(XE(z))},{px(YE(y))}' for z, y in wall) + f'" fill="#d9e7e5" stroke="{TEAL}" stroke-width="1.5"/>')
    # seated figure
    fz = side * (SIDE_Z + 11)
    add(f'<circle cx="{px(XE(fz))}" cy="{px(YE(FLOOR + 17 + 24))}" r="{px(4*S*0.75)}" fill="none" stroke="{INK}"/>')
    add(f'<line x1="{px(XE(fz))}" y1="{px(YE(FLOOR + 17 + 20))}" x2="{px(XE(fz))}" y2="{px(YE(FLOOR + 17))}" stroke="{INK}" stroke-width="2"/>')
    add(f'<line x1="{px(XE(fz))}" y1="{px(YE(FLOOR + 17))}" x2="{px(XE(fz - side * 16))}" y2="{px(YE(FLOOR + 17))}" stroke="{INK}" stroke-width="2"/>')
    add(f'<line x1="{px(XE(fz - side * 16))}" y1="{px(YE(FLOOR + 17))}" x2="{px(XE(fz - side * 16))}" y2="{px(YE(FLOOR))}" stroke="{INK}" stroke-width="2"/>')
# ottoman in the middle
add(f'<rect x="{px(XE(8))}" y="{px(YE(FLOOR + 18))}" width="{px(16*S*0.75)}" height="{px(18*S*0.75)}" fill="none" stroke="{TEAL}" stroke-dasharray="2 2"/>')
text(XE(0), YE(FLOOR + 8), 'ottoman', 8, 'middle', TEAL)
dim_h(XE, -(SIDE_Z + R), SIDE_Z + R, YE(FLOOR + RIM + 32), f'{2*(SIDE_Z + R):.0f} over the pods')
dim_h(XE, -W/2, W/2, YE(FLOOR + RIM + 16), '45 deck')
dim_h(XE, -TRACK/2, TRACK/2, YE(-10), '38 track (est.)', above=False)
dim_v(YE, 0, FLOOR, XE(-(SIDE_Z + R) - 8), '31')
dim_v(YE, FLOOR + 17 + 28, 0, XE(SIDE_Z + R + 18), f'{FLOOR + 17 + 28:.0f} eye line')

# ---------------------------------------------------------------- NOTES
nx, ny = 50, 1790
notes = [
    'Base: MC-480 HD — 5,000 lb nominal (differential 012AJ549, rear disc brakes), 10 mph top speed from the factory, 48 V, 15 hp peak / 9 hp continuous AC, direct drive.',
    'Catalog: 126 × 45 × 54 in, 56 in wheelbase, 31 in deck height, 76 × 45 in deck, 6 in clearance, 1,325 lb without batteries (Lithium sheet), turning radius 126 in (HD).',
    'Steering column is gearbox → lower shaft → U-joint → middle shaft → U-joint → upper shaft (parts p.45). Only the middle shaft changes: longer, with a support bearing on the driver console.',
    'Brake pedal pushes a master cylinder (parts p.41): pedal box and master cylinder move to the pod floor, longer hydraulic line. Accelerator is electronic; F/N/R, EMB and seat switch are wires.',
    'Carrier: bolt-on ladder on the deck frame with the plywood removed; four full-width cross receivers (side pods) with their tops flush at 31; end-pod receivers one tier lower (24–27.5) so they pass under the cross tubes at x = 5 and 99 — their arms rise 3.5 in outside the bumper, like a rise shank.',
    'Open: real axle positions and rail section, what is under the deck at 24–27.5 in the last 20 in at each end (motor / EMB compartment at the rear, cab floor at the front), tire load (500×8 solid HD vs 5.7×8 LRD), wheel bolt pattern (5-hole split rim).',
]
import textwrap
row = 0
for n in notes:
    for j, part in enumerate(textwrap.wrap(n, 175)):
        text(nx + (0 if j == 0 else 12), ny + 16 * row, ('· ' if j == 0 else '') + part, 10)
        row += 1
add('</svg>')
print('\n'.join(out))
