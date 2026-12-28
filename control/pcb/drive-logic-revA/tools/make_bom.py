"""Parts list from the KiCad netlist: docs/bom.csv, one row per value and footprint.
usage: make_bom.py <netlist.net> <bom.csv>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import *

net = parse(open(sys.argv[1]).read())[0]
rows = {}
for c in findall(find(net, "components"), "comp"):
    ref = find(c, "ref")[1]
    if ref.startswith("H"):
        continue
    f = {x[1][1]: (x[2] if len(x) > 2 else "") for x in findall(find(c, "fields") or [], "field")}
    key = (find(c, "value")[1], find(c, "footprint")[1], f.get("MPN", ""), f.get("Note", ""))
    rows.setdefault(key, []).append(ref)
def refkey(r):
    i = len(r.rstrip("0123456789"))
    return (r[:i], int(r[i:] or 0))
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Qty", "Refs", "Value", "Footprint", "MPN", "Note"])
    for (val, fp, mpn, note), refs in sorted(rows.items(), key=lambda kv: refkey(sorted(kv[1], key=refkey)[0])):
        refs.sort(key=refkey)
        w.writerow([len(refs), " ".join(refs), val, fp, mpn, note])
print("bom:", sum(len(r) for r in rows.values()), "parts,", len(rows), "lines")
