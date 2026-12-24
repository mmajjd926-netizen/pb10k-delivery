import bpy
from mathutils.bvhtree import BVHTree
from collections import defaultdict
s=bpy.context.scene; P=[o for o in s.objects if o.type=='MESH' and o.name.startswith('PRT_')]
G={o.name:([v.co.copy() for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]) for o in P}
hit=defaultdict(list)
for f in [1]+list(range(121,313,6))+list(range(433,577,6)):
    s.frame_set(f); T={}
    for o in P:
        m=o.matrix_world; T[o.name]=BVHTree.FromPolygons([m@v for v in G[o.name][0]],G[o.name][1])
    n=sorted(T)
    for i,a in enumerate(n):
        for b in n[i+1:]:
            k=len(T[a].overlap(T[b]))
            if k: hit[(a,b)].append((f,k))
for k,v in hit.items(): print('HIT',k,len(v),v[:4],v[-2:])
print('DONE')
