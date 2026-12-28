import re
def parse(s):
    toks=re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+',s)
    st=[[]]
    for t in toks:
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(t[1:-1] if t.startswith('"') else t)
    return st[0][0]
def find(n,key): return [c for c in n if isinstance(c,list) and c and c[0]==key]
def one(n,key):
    r=find(n,key); return r[0] if r else None
def prop(fp,name):
    for p in find(fp,'property'):
        if p[1]==name: return p[2]
    for t in find(fp,'fp_text'):
        if t[1].lower()==name.lower(): return t[2]
    return None
