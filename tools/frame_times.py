import csv,sys,statistics as st
csv.field_size_limit(10**9);R=list(csv.reader(open(sys.argv[1])));h=R[0];print("rows",len(R))
def col(k):
    o=[]
    for r in R[1:]:
        try:o.append(float(r[h.index(k)]))
        except Exception:o.append(None)
    return o
f,g=col("FrameTime"),col("GPUTime")
for a in range(0,len(f),150):
    x=[v for v in f[a:a+150] if v is not None];y=[v for v in g[a:a+150] if v is not None]
    if x:print(a,"frame med",round(st.median(x),1),"max",round(max(x),1),"| gpu med",round(st.median(y),1) if y else None)
