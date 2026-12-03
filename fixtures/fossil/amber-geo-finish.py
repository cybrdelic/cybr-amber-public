"""Append the independently generated compiled socket parts. Validate rough radial shell fitting."""
from pathlib import Path
import numpy as np
import json,base64,sys,hashlib
src=Path(sys.argv[1]);compiled=Path(sys.argv[2]);out=Path(sys.argv[3])
a=json.loads(src.read_text());n=json.loads(compiled.read_text());b0=a['buffers'][0]['uri'];b=bytearray(base64.b64decode(b0.split(',')[1]))
def read(p,k):
 q=a['accessors'][p['attributes'][k] if k!='indices' else p[k]];v=a['bufferViews'][q['bufferView']]
 return np.frombuffer(b,dtype={5125:'<u4',5123:'<u2',5126:'<f4'}[q['componentType']],count=(3 if q['type']=='VEC3' else 1)*q['count'],offset=v.get('byteOffset',0)+q.get('byteOffset',0)).copy().reshape((-1,3))
def append(mat,verts,faces):
 xyz=np.asarray(verts,dtype='<f4'); idx=np.asarray(faces,dtype='<u4')
 nr=np.zeros_like(xyz);fc=np.cross(xyz[idx[:,1]]-xyz[idx[:,0]],xyz[idx[:,2]]-xyz[idx[:,0]])
 for k in range(3):np.add.at(nr,idx[:,k],fc)
 nr/=np.linalg.norm(nr,axis=1)[:,None]
 def store(x,typ):
  b.extend(b'\0'*((-len(b))%4)); v=len(a['bufferViews']);a['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':x.nbytes,'target':34963 if typ==5125 else 34962})
  i=len(a['accessors']); q={'bufferView':v,'componentType':typ,'type':'VEC3' if x.ndim==2 else 'SCALAR','count':len(x)}
  if x.ndim==2:
   q['min']=x.min(0).tolist();q['max']=x.max(0).tolist()
  a['accessors'].append(q);b.extend(x.tobytes());return i
 a['meshes'][83]['primitives'].append({'attributes':{'POSITION':store(xyz,5126),'NORMAL':store(nr,5126)},'indices':store(idx.ravel(),5125),'mode':4,'material':mat})
for p in n['parts']:append(2,p['v'],p['f'])
radial=[]
for i in range(81):
 p=a['meshes'][i]['primitives'][0]
 xyz=read(p,'POSITION');q=read(p,'indices');ctr=(xyz.min(0)+xyz.max(0))*.5 if i else np.zeros(3)
 p0,p1,p2=(xyz[q]-ctr).transpose(1,0,2)
 side=np.einsum('ij,ij->i',np.cross(p1-p0,p2-p0),(p0+p1+p2)/3)
 signed=np.sign(np.sum(side))
 radial.append([i,int(np.sum(side*signed<=0)),signed])
assert not any(p[1] for p in radial),str([p for p in radial if p[1]])[:1000]
a['buffers'][0].update(byteLength=len(b),uri=b0.split(',')[0]+','+base64.b64encode(b).decode())
out.write_text(json.dumps(a,separators=(',',':')))
report={'native_head_detail':n['method'],'compiled_parts':[{'volume':p['vol'],'topology':p['r']} for p in n['parts']],'radial_orientation_faces':{'mesh_count':len(radial),'reversed_tessellated_faces':sum(i[1] for i in radial),'original_polarity_handled':True},'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
out.with_name(out.stem+'-native-proof.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
