"""DRC for a KiCad 7 session, where kicad-cli has no "pcb drc": pcbnew's own WriteDRCReport, with the rules
tools/set_rules.py saved in the project. No schematic parity; the board comes from the same netlist anyway.
usage (KiCad's Python): drc7.py <board.kicad_pcb> <report.txt>"""
import sys, os, pcbnew
pcb, out = os.path.abspath(sys.argv[1]), sys.argv[2]
b = pcbnew.LoadBoard(pcb)
pcbnew.WriteDRCReport(b, out, pcbnew.EDA_UNITS_MILLIMETRES, True)
t = open(out).read()
import re
for k in ("DRC violations", "unconnected pads", "Footprint errors"):
    m = re.search(r"Found (\d+) %s" % k, t)
    print("DRC: %s %s" % (m.group(1) if m else "?", k))
