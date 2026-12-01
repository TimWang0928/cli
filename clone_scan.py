import sys,tokenize,io,glob,collections,keyword
root=sys.argv[1]; K=int(sys.argv[2]); norm=sys.argv[3]=='norm'
files=sorted(glob.glob(root+'/httpie/**/*.py',recursive=True))
seq=[]  # (tok, file, line)
skip={tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENCODING,tokenize.ENDMARKER}
for f in files:
    src=open(f,'rb').read()
    for t in tokenize.tokenize(io.BytesIO(src).readline):
        if t.type in skip: continue
        s=t.string
        if norm:
            if t.type==tokenize.NAME and not keyword.iskeyword(s): s='ID'
            elif t.type in (tokenize.STRING,tokenize.NUMBER): s='LIT'
        seq.append((s,f.replace(root+'/',''),t.start[0],t.end[0]))
    seq.append(('<EOF>',f,0,0))
# hash windows
idx=collections.defaultdict(list)
for i in range(len(seq)-K):
    w=tuple(x[0] for x in seq[i:i+K])
    if '<EOF>' in w: continue
    idx[hash(w)].append(i)
groups=[]; used=set()
for h,l in idx.items():
    if len(l)<2: continue
    for i in l:
        if i in used: continue
    # extend
    l=sorted(l)
    cur=[l[0]]
    # group all occurrences; extend maximal match
    base=l[0]; occ=[i for i in l if all(seq[i+k][0]==seq[base+k][0] for k in range(K))]
    if len(occ)<2: continue
    if all(o in used for o in occ): continue
    n=K
    while all(o+n<len(seq) and seq[o+n][0]==seq[occ[0]+n][0] and seq[o+n][0]!='<EOF>' for o in occ): n+=1
    for o in occ:
        for k in range(n): used.add(o+k)
    groups.append((n,[(seq[o][1],seq[o][2],seq[o+n-1][3]) for o in occ]))
groups.sort(key=lambda g:-g[0])
print(f'mode={"norm" if norm else "exact"} K={K} groups={len(groups)}')
for n,occ in groups: print(n,' | '.join(f'{f}:{a}-{b}' for f,a,b in occ))
