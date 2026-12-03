"""CYBR GEO shell and gas-interface revision of an already exported fly GEO fixture."""
from pathlib import Path
import sys,json,base64,math,hashlib
from scipy.spatial import cKDTree
import numpy as np
import cybrgeo as g
from concurrent.futures import ThreadPoolExecutor
SOURCE=Path(sys.argv[1]); OUT=Path(sys.argv[2])
d=json.loads(SOURCE.read_text()); mats=d['materials'].copy(); nodes=d['nodes'].copy()
uri=d['buffers'][0]['uri'];raw=bytearray(base64.b64decode(uri.split(',')[1]))
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def read(p,k):
 a=d['accessors'][p['attributes'][k] if k!='indices' else p[k]];v=d['bufferViews'][a['bufferView']]
 return np.frombuffer(raw,dtype={5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']],count=(3 if a['type']=='VEC3' else 1)*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).copy().reshape((-1,3))
def rec(a,mode):
 a=np.ascontiguousarray(a); raw.extend(b'\0'*((-len(raw))%4)); i=len(d['bufferViews'])
 d['bufferViews'].append({'buffer':0,'byteOffset':len(raw),'byteLength':a.nbytes,'target':34963 if mode==5125 else 34962})
 j=len(d['accessors']); r={'bufferView':i,'componentType':mode,'type':'VEC3' if a.ndim==2 else 'SCALAR','count':len(a)}
 if a.ndim==2: r.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
 d['accessors'].append(r);raw.extend(a.tobytes());return j
def pack(m,j):
 v=np.asarray(m.vertices,dtype='<f4');f=np.asarray(m.faces,dtype='<u4')
 n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for k in range(3):np.add.at(n,f[:,k],c)
 return {'attributes':{'POSITION':rec(v,5126),'NORMAL':rec(unit(n).astype('<f4'),5126)},'indices':rec(f.ravel(),5125),'mode':4,'material':j}
def signvol(v,f):
 a,b,c=(v[f]-v.mean(axis=0)).transpose(1,0,2);return float(np.einsum('ij,ij->',a,np.cross(b,c))/6)
def welded(p):
 v=read(p,'POSITION'); f=read(p,'indices').astype(int); ids=np.arange(len(v))
 def root(i):
  while ids[i]!=i:
   i=ids[i]
  return i
 for a,b in cKDTree(v).query_pairs(2.5e-7):
  a,b=root(a),root(b)
  if a!=b:ids[max(a,b)]=min(a,b)
 _,first,inv=np.unique(np.array([root(i) for i in range(len(v))]),return_index=True,return_inverse=True)
 v=v[first]; f=inv.ravel()[f]
 mask=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])
 f=f[mask]; use=np.unique(f)
 ren=np.zeros(len(v),np.int64);ren[use]=np.arange(len(use))
 return g.Mesh(v[use],ren[f])
def dist_triangle(pt,q):
 A,B,C=q.transpose(1,0,2); AB,AC=B-A,C-A
 n=np.cross(AB,AC);n2=np.einsum('ij,ij->i',n,n)
 off=np.einsum('ij,ij->i',pt-A,n);p=pt-off[:,None]*n/np.maximum(n2[:,None],1e-120)
 sides=np.array([np.einsum('ij,ij->i',np.cross(v-u,p-u),n) for u,v in ((A,B),(B,C),(C,A))])
 res=np.where((sides>=-1e-20).all(axis=0)&(n2>1e-26),off**2/np.maximum(n2,1e-120),np.inf)
 for u,v in ((A,B),(B,C),(C,A)):
  e=v-u; t=np.clip(np.einsum('ij,ij->i',pt-u,e)/np.maximum(np.einsum('ij,ij->i',e,e),1e-120),0,1)
  res=np.minimum(res,np.sum((u+t[:,None]*e-pt)**2,axis=1))
 return np.sqrt(res)
scale=np.array([1.,1.10,.5])
orig_shell=welded(d['meshes'][0]['primitives'][0])
def resin_shape(p):
 uv=unit(p/scale);x,y,z=uv.T
 # Low-frequency warped resin, broad crown roll, and continuous tapered flow lines.
 crest=np.exp(-((x+.24)**2+(z-.38)**2)/.21)*np.clip((y-.54)*3.0,0,1)
 shoulder=np.exp(-((x-.71)**2+(y-.50)**2+(z-.12)**2)/.155)
 skirt=np.exp(-((x+.56)**2+(y+.49)**2+(z-.42)**2)/.18)
 ridge=.010*np.sin(6.0*x+4.0*y-2.0*z)+.008*np.sin(17.0*y+4.2*x-2.5*z)*(.45+.55*z*z)
 r= .070*crest + .040*shoulder - .033*skirt +ridge +.023*x*y-.018*z*z*x
 dr=uv*scale*r[:,None]
 dr[:,0]+=.032*(y*y-.27)*soft(y)
 dr[:,2]+=.023*y*x-.011*x*x
 return dr
def soft(y):return np.clip((y+.8)*.75,0,1)
shell=g.sculpt(orig_shell,resin_shape)
bound=float(dist_triangle(np.zeros(3),(shell.vertices/scale)[shell.faces]).min())
assert signvol(shell.vertices,shell.faces)*signvol(orig_shell.vertices,orig_shell.faces)>0
report={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'shell':{'method':'CYBR GEO Mesh seam weld validation and sculpt: smoothly warped broad asymmetric crown, shoulder and skirt with shallow flow striae; continuous original tessellation', 'initial':orig_shell.report(),'final':shell.report(), 'radial_inscribed_radius_in_original_anisotropic_space':bound,'max_vertex_displacement':float(np.linalg.norm(shell.vertices-orig_shell.vertices,axis=1).max())},'bubbles':[]}
all_fly=[]
for mesh in d['meshes'][81:94]:
 for prim in mesh['primitives']:
  v=read(prim,'POSITION');f=read(prim,'indices')
  all_fly.append(v[f])
fly=np.concatenate(all_fly)
fly_low=fly.min(1);fly_high=fly.max(1)
def close_fly(c):
 # triangulated exact nearest surface; bounding-box exclusion accelerates far bubbles.
 filt=(c>=fly_low-.09).all(1)&(c<=fly_high+.09).all(1)
 if not np.any(filt):return .090
 return min(.090,float(dist_triangle(c,fly[filt]).min()))
spec=[]
for i in range(1,81):
 p=d['meshes'][i]['primitives'][0];original=welded(p);v=original.vertices
 c=(v.min(0)+v.max(0))/2;q=v-c;rad=np.linalg.norm(q,axis=1).max()
 rng=np.random.default_rng(56053+i*1711)
 axes=rng.uniform(.82,1.19,3)
 R=np.linalg.qr(rng.normal(size=(3,3)))[0]
 if np.linalg.det(R)<0:R[:,0]*=-1
 axis=rng.uniform(-1,1,3);axis=unit(axis)
 anis=(q@R)*axes
 patch=unit(anis)@axis
 l=1+.077*np.cos(4.9*patch+.7*i)+.044*np.sin(2.1*patch+.31*i)
 warped=(anis*l[:,None])@R.T
 nr=float(np.linalg.norm(warped,axis=1).max())
 spec.append((i,original,c,warped,nr,rad,axes))
keepers=[]
for i,orig,c,warp,r,rad,axes in spec:
 s=min(1., (.94*max(.001,(bound-np.linalg.norm(c/scale))*scale.min()))/r)
 d0=close_fly(c)
 if d0<r*s+.0015:
  c0=c.copy(); best=(d0,c)
  # Move small amounts outward from the source body; then shrink only if needed.
  det=unit(c+np.array([.014,.012,.018]))
  for a in (0.008,.016,.023,.030):
   test=c0+det*a
   if np.linalg.norm(test/scale)+r*s/scale.min()>bound-.002:continue
   testd=close_fly(test)
   if testd>best[0]:best=(testd,test)
   if testd>r*s+.0025:break
  d0,c=best
  s=min(s,.92*max(.0011,d0-.0015)/r)
 for _,h,k in keepers:
  gap=np.linalg.norm(c-h)-k
  s=min(s,max(.0011,gap-.00125)/r)
 m=g.sculpt(orig,(warp*s+c)-orig.vertices)
 sr=signvol(orig.vertices,orig.faces);sv=signvol(m.vertices,m.faces)
 assert sr*sv>0
 r*=s
 shellgap=(bound-np.linalg.norm(c/scale)-r/scale.min())*scale.min()
 flygap=d0-r
 assert shellgap>0 and flygap>0
 keepers.append((i,c,r))
 d['meshes'][i]['primitives']=[pack(m,1)]
 report['bubbles'].append({'id':i,'method':'CYBR GEO sculpt authored non-spherical correlated anisotropy and smooth gas-meniscus harmonics', 'baselineRadius':float(rad),'boundingRadius':r,'axisRatiosAuthored':axes.tolist(),'shellGapConservative':float(shellgap), 'flySurfaceGapConservative':float(flygap),'winding_preserved':True,'faces':len(m.faces)})
d['meshes'][0]['primitives']=[pack(shell,0)]
gap=min(np.linalg.norm(a-b)-ra-rb for i,(_,a,ra) in enumerate(keepers) for _,b,rb in keepers[i+1:])
assert gap>0 and nodes==d['nodes'] and mats==d['materials']
report['conservative_min_bubble_pair_clearance']=float(gap)
report['unchanged_materials']=len(mats);report['unchanged_nodes']=len(nodes)
report['fly_thickness_and_parts']=str(SOURCE.with_name(SOURCE.stem+'-geometry.json').name)
d['buffers'][0]['byteLength']=len(raw);d['buffers'][0]['uri']=uri.split(',')[0]+','+base64.b64encode(raw).decode()
OUT.write_text(json.dumps(d,separators=(',',':')))
OUT.with_name(OUT.stem+'-geometry.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'minBubblePairGap':gap,'minShell':min(x['shellGapConservative'] for x in report['bubbles']),'minFlySurfaceClearance':min(x['flySurfaceGapConservative'] for x in report['bubbles']),'shell':report['shell']}))
