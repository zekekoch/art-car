"""Minimal KiCad s-expression reader/writer."""
import re

class Q(str):
    """A quoted string atom."""

_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)

def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("bad token at %d: %r" % (pos, text[pos:pos+40]))
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            lst = stack.pop()
            stack[-1].append(lst)
        elif m.group(3) is not None:
            s = re.sub(r'\\(.)', lambda mm: {'n': '\n', 't': '\t'}.get(mm.group(1), mm.group(1)), m.group(3))
            stack[-1].append(Q(s))
        elif m.group(4) is not None:
            stack[-1].append(m.group(4))
    assert len(stack) == 1
    return stack[0]

def dump(x, indent=0):
    if isinstance(x, Q):
        return '"' + x.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(x, str):
        return x
    if isinstance(x, (int, float)):
        return fmt(x)
    # list
    simple = all(not isinstance(e, list) for e in x)
    if simple:
        return "(" + " ".join(dump(e) for e in x) + ")"
    out = "(" + dump(x[0])
    i = 1
    # keep leading atoms on the first line
    while i < len(x) and not isinstance(x[i], list):
        out += " " + dump(x[i]); i += 1
    for e in x[i:]:
        out += "\n" + "\t" * (indent + 1) + dump(e, indent + 1)
    out += "\n" + "\t" * indent + ")"
    return out

def fmt(v):
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s

def find(lst, key):
    for e in lst:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None

def findall(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]
