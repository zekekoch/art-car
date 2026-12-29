"""One spelling for the pcbnew calls that differ between KiCad 7 (cloud sessions) and KiCad 8 to 10 (the Macs).

M1 to M4's scripts call the KiCad 10 names directly. M5 was first built in a cloud session with KiCad 7.0.11,
which cannot read footprint files saved by KiCad 10, so footprints from m5_brake.pretty are rebuilt there from
their text (pads, and the outline lines on F.Fab and F.CrtYd). With KiCad 8 and up every call goes to KiCad.
"""
import os
import pcbnew
from pcbnew import VECTOR2I, FromMM
from sexpr import parse, find, findall

OLD = not hasattr(pcbnew, "PCB_IO_MGR")          # KiCad 7
if OLD:
    IO = pcbnew.IO_MGR.PluginFind(pcbnew.IO_MGR.KICAD_SEXP)
else:
    IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
KEEP = []

def flip(fp):
    if OLD:
        fp.Flip(fp.GetPosition(), True)
    else:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

def set_field(fp, k, v):
    if OLD:
        fp.SetProperty(k, v)
        return
    fp.SetField(k, v)
    f = fp.GetField(k)
    if f:
        f.SetVisible(False)

def bbox(fp):
    """Bounding box without the reference and value texts."""
    try:
        return fp.GetBoundingBox(False)
    except TypeError:
        return fp.GetBoundingBox(False, False)

def pad_outline(pad):
    try:
        poly = pad.GetEffectivePolygon(pcbnew.B_Cu)
    except TypeError:
        poly = pad.GetEffectivePolygon()
    return poly.Outline(0)

_LAYER = {"F.Fab": pcbnew.F_Fab, "F.CrtYd": pcbnew.F_CrtYd, "F.SilkS": pcbnew.F_Fab, "B.Fab": pcbnew.B_Fab}
_SHAPE = {"rect": pcbnew.PAD_SHAPE_RECT, "oval": pcbnew.PAD_SHAPE_OVAL, "circle": pcbnew.PAD_SHAPE_CIRCLE,
          "roundrect": pcbnew.PAD_SHAPE_ROUNDRECT}

def _from_text(path, name):
    t = parse(open(os.path.join(path, name + ".kicad_mod")).read())[0]
    b = pcbnew.BOARD()
    fp = pcbnew.FOOTPRINT(b)
    KEEP.extend([b, fp])
    fp.SetReference("REF**")
    def V(e):
        return VECTOR2I(FromMM(float(e[1])), FromMM(float(e[2])))
    for p in findall(t, "pad"):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(p[1])
        kind = p[2]
        pad.SetAttribute({"thru_hole": pcbnew.PAD_ATTRIB_PTH, "smd": pcbnew.PAD_ATTRIB_SMD, "np_thru_hole": pcbnew.PAD_ATTRIB_NPTH}[kind])
        pad.SetShape(_SHAPE[p[3]])
        pad.SetSize(V(find(p, "size")))
        d = find(p, "drill")
        if d:
            nums = [float(x) for x in d[1:] if x != "oval" and not isinstance(x, list)]
            pad.SetDrillSize(VECTOR2I(FromMM(nums[0]), FromMM(nums[-1])))
            if "oval" in d:
                pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
            off = find(d, "offset")
            if off:                                    # the pad's copper sits off its hole
                pad.SetOffset(V(off))
        layers = find(p, "layers")[1:]
        if kind == "smd":
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.B_Cu if "B.Cu" in layers else pcbnew.F_Cu)
            pad.SetLayerSet(ls)
        else:
            pad.SetLayerSet(pcbnew.PAD.PTHMask() if kind == "thru_hole" else pcbnew.PAD.UnplatedHoleMask())
        at = find(p, "at")
        pad.SetPosition(V(at))
        if hasattr(pad, "SetPos0"):
            pad.SetPos0(V(at))
        if len(at) > 3:
            pad.SetOrientationDegrees(float(at[3]))
        fp.Add(pad)
    def shape(kind, e):
        layer = find(e, "layer")[1]
        if layer not in _LAYER:
            return
        s = pcbnew.FP_SHAPE(fp, kind) if hasattr(pcbnew, "FP_SHAPE") else pcbnew.PCB_SHAPE(fp, kind)
        s.SetLayer(_LAYER[layer])
        s.SetWidth(FromMM(float(find(find(e, "stroke"), "width")[1])))
        a, c = (find(e, "center"), find(e, "end")) if kind == pcbnew.SHAPE_T_CIRCLE else (find(e, "start"), find(e, "end"))
        s.SetStart(V(a)); s.SetEnd(V(c))
        if hasattr(s, "SetStart0"):
            s.SetStart0(V(a)); s.SetEnd0(V(c))
        fp.Add(s)
    for e in findall(t, "fp_line"):
        shape(pcbnew.SHAPE_T_SEGMENT, e)
    for e in findall(t, "fp_rect"):
        shape(pcbnew.SHAPE_T_RECT, e)
    for e in findall(t, "fp_circle"):
        shape(pcbnew.SHAPE_T_CIRCLE, e)
    d = find(t, "descr")
    if d:
        fp.SetDescription(d[1])
    return fp

def load_footprint(path, name):
    if OLD and open(os.path.join(path, name + ".kicad_mod")).read(400).find("(version 2026") >= 0:
        return _from_text(path, name)
    fp = IO.FootprintLoad(path, name)
    KEEP.append(fp)
    return fp
