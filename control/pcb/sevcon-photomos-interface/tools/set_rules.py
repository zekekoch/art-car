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
ds.m_ViasMinAnnularWidth = FromMM(0.254)
ds.m_ViasMinSize = FromMM(0.8)
ds.m_TrackWidthList.clear()
for w in (0.0, 0.4, 0.5, 0.8):            # first entry 0 = "use netclass width"
    ds.m_TrackWidthList.append(FromMM(w))
ns = ds.m_NetSettings
d = ns.GetDefaultNetclass()
d.SetClearance(FromMM(0.4))               # leaves room for a 1/64" end mill everywhere
d.SetTrackWidth(FromMM(0.4))
d.SetViaDiameter(FromMM(0.8)); d.SetViaDrill(FromMM(0.4))
pack = pcbnew.NETCLASS("PACK")
pack.SetDescription("Sevcon side of the PhotoMOS (B1- referenced, up to 58.4 V)")
pack.SetClearance(FromMM(0.8))
pack.SetTrackWidth(FromMM(0.5))
pack.SetViaDiameter(FromMM(0.8)); pack.SetViaDrill(FromMM(0.4))
pack.SetPriority(0)
ns.SetNetclass("PACK", pack)
ns.ClearNetclassPatternAssignments()
ns.SetNetclassPatternAssignment("/*_A", "PACK")
ns.SetNetclassPatternAssignment("/*_B", "PACK")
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
