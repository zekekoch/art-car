"""Othermill design rules and net classes, saved into the project file (run with /usr/bin/python3)."""
import sys, pcbnew
from pcbnew import FromMM
pcb = sys.argv[1]
import os
pro = os.path.abspath(pcb).replace(".kicad_pcb", ".kicad_pro")
sm = pcbnew.GetSettingsManager()
print("load project:", sm.LoadProject(pro))
b = pcbnew.LoadBoard(os.path.abspath(pcb))
ds = b.GetDesignSettings()
# Bantam Tools: Othermill 10 mil (0.254 mm) min trace / space / annular ring.
ds.m_TrackMinWidth = FromMM(0.254)
ds.m_MinClearance = FromMM(0.254)
ds.m_CopperEdgeClearance = FromMM(0.5)
ds.m_HoleClearance = FromMM(0.3)
ds.m_HoleToHoleMin = FromMM(0.5)
ds.m_MinThroughDrill = FromMM(0.8)        # 1/32" end mill cuts holes this size and up
ds.m_ViasMinAnnularWidth = FromMM(0.15)      # To Logic (J2): 1.34 mm pads on 1.0 mm holes leave 0.17 mm along the column (0.5 mm across it), so that a 0.4 mm track passes between two pins
ds.m_ViasMinSize = FromMM(0.8)
ds.m_TrackWidthList.clear()
for w in (0.0, 0.4, 0.8, 1.4):            # first entry 0 = "use netclass width"
    ds.m_TrackWidthList.append(FromMM(w))
ns = ds.m_NetSettings
d = ns.GetDefaultNetclass() if hasattr(ns, "GetDefaultNetclass") else ns.m_DefaultNetClass      # KiCad 7 has only the member
d.SetClearance(FromMM(0.4))               # leaves room for a 1/64" end mill everywhere
d.SetTrackWidth(FromMM(0.4))
d.SetViaDiameter(FromMM(2.0)); d.SetViaDrill(FromMM(0.9))   # a wire-link hole
ns.ClearNetclassPatternAssignments() if hasattr(ns, "ClearNetclassPatternAssignments") else None
ns.RecomputeEffectiveNetclasses() if hasattr(ns, "RecomputeEffectiveNetclasses") else None
b.SynchronizeNetsAndNetClasses(True)
pcbnew.SaveBoard(pcb, b)
print("rules saved")
import tempfile, shutil
tdir = tempfile.mkdtemp()
tmp = os.path.join(tdir, os.path.basename(pro))
sm.SaveProjectCopy(tmp)
shutil.copyfile(tmp, pro)
ok = os.path.getsize(pro)
print("project saved:", ok)
