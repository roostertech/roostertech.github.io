from pathlib import Path
import re, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
root=Path(__file__).parent;out=root.parent/'robotics-curriculum/images/cad';out.mkdir(parents=True,exist_ok=True)
palette=np.array([[.08,.38,.88],[.95,.55,.08],[.08,.68,.5],[.88,.22,.2],[.55,.3,.85],[.95,.78,.12],[.18,.22,.3],[.65,.7,.76],[.2,.75,.9],[.45,.3,.18]])
for stl in sorted((root/'stl').glob('*.stl')):
 nums=np.array(re.findall(r'vertex\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)',stl.read_text(errors='ignore')),float);tris=nums.reshape(-1,3,3)
 # connected components by shared quantized vertices, for part colors
 parent=list(range(len(tris)))
 def find(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 def union(a,b):
  a,b=find(a),find(b)
  if a!=b:parent[b]=a
 seen={}
 for i,tri in enumerate(tris):
  for v in tri:
   k=tuple(np.round(v,3))
   if k in seen:union(i,seen[k])
   else:seen[k]=i
 roots=np.array([find(i) for i in range(len(tris))]);uniq,comp=np.unique(roots,return_inverse=True)
 order=np.argsort(-np.bincount(comp));rank=np.empty(len(uniq),int);rank[order]=np.arange(len(uniq));comp=rank[comp]
 if len(tris)>10000:
  keep=np.arange(0,len(tris),len(tris)//10000+1);tris,comp=tris[keep],comp[keep]
 normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
 shade=.42+.55*np.abs(normals@np.array([-.45,-.65,.75]));colors=np.clip(palette[comp%len(palette)]*shade[:,None],0,1)
 fig=plt.figure(figsize=(8,5),dpi=105);ax=fig.add_axes([0,0,1,1],projection='3d')
 ax.add_collection3d(Poly3DCollection(tris,facecolors=colors,edgecolors=(.05,.08,.14,.18),linewidths=.16))
 mins,maxs=tris.reshape(-1,3).min(0),tris.reshape(-1,3).max(0);c=(mins+maxs)/2;r=max(maxs-mins)/2*1.02
 ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(mins[2]-r*.08,mins[2]+r*1.18);ax.view_init(elev=24,azim=-52);ax.set_axis_off();ax.set_box_aspect((1,1,.62));ax.dist=6.2
 fig.patch.set_facecolor('#eef3fa');ax.set_facecolor('#eef3fa')
 name=stl.stem.replace('-stage3','-outcome')+'.png';fig.savefig(out/name,facecolor=fig.get_facecolor());plt.close(fig);print(name,len(tris),len(uniq))
