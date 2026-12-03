"""Relationship-aware replacement of the sculpted contents of the source amber.
CYBR GEO patches/curves/sweeps/lofts/sculpt and its compiled OCC solid path;
glTF original optical and light materials are retained by ID and value.
"""
from pathlib import Path
import sys,os,copy,json,base64,math,hashlib
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
import cybrgeo as g
from scipy.interpolate import PchipInterpolator
SOURCE=Path(sys.argv[1]); OUT=Path(sys.argv[2]); STATS=OUT.with_name(OUT.stem+'-geometry.json')
d=json.loads(SOURCE.read_text());old=copy.deepcopy(d)
uri=d['buffers'][0]['uri'];raw=bytearray(base64.b64decode(uri.split(',')[1]))
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def read(i,key):
 p=old['meshes'][i]['primitives'][0]
 a=old['accessors'][p['attributes'][key] if key!='indices' else p[key]];v=old['bufferViews'][a['bufferView']]
 return np.frombuffer(raw,dtype={5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']],count=(3 if a['type']=='VEC3' else 1)*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).copy().reshape((-1,3))
def record(a,mode):
 global raw
 a=np.ascontiguousarray(a); raw.extend(b'\0'*((-len(raw))%4)); i=len(d['bufferViews'])
 d['bufferViews'].append({'buffer':0,'byteOffset':len(raw),'byteLength':a.nbytes,'target':34963 if mode==5125 else 34962})
 j=len(d['accessors']); rec={'bufferView':i,'componentType':mode,'type':'VEC3' if a.ndim==2 else 'SCALAR','count':len(a)}
 if a.ndim==2: rec.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
 d['accessors'].append(rec);raw.extend(a.tobytes());return j
def volume(v, f):
 q=v[f]-v.mean(axis=0);return np.sum(np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])))/6
def normals(v,f):
 n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for k in range(3):np.add.at(n,f[:,k],c)
 return unit(n)
def pack(objects,material):
 v=[];f=[];base=0
 for ob in objects:
  a,b=ob.vertices,ob.faces; v.append(a);f.append(b+base);base+=len(a)
 v=np.asarray(np.concatenate(v),dtype='<f4'); f=np.asarray(np.concatenate(f),dtype='<u4')
 return {'attributes':{'POSITION':record(v,5126),'NORMAL':record(normals(v,f).astype('<f4'),5126)},'indices':record(f.ravel(),5125),'mode':4,'material':material}
def fix(v,f,sign=1,**args):
 if np.sign(volume(v,f))!=sign:f=f[:,::-1]
 return g.Mesh(v,f,**args)
def weld(i):
 v,f=read(i,'POSITION'),read(i,'indices').astype(int)
 inv=np.unique(np.round(v,7),return_inverse=True,axis=0)[1].ravel()
 # Keep actual representative position, not rounded coordinates.
 _,first=np.unique(inv,return_index=True); f=inv[f]; ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0]);f=f[ok]; vv=v[first]
 f=f[np.linalg.norm(np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]),axis=1)>1e-14]
 return g.Mesh(vv,f)
def path_sweep(points,r,count=24,segments=9):
 p=g.sample_curve(lambda t:g.bezier(np.array(points),t),count=count,tolerance=1.5e-5)
 th=np.arange(segments)*2*np.pi/segments
 profile=np.column_stack((np.cos(th),np.sin(th)))
 def radius(t):
  if np.isscalar(r):return np.full_like(t,r)
  return np.interp(t,np.linspace(0,1,len(r)),r)
 return g.sweep(profile,p,scale=radius(np.linspace(0,1,len(p))))
def ring_body(origin,axis,up,x,sections,scale2=.95,flute=.05):
 # Section shape carries the joints. Rings are not disconnected decorations.
 n=28;v=2*np.pi*np.arange(n)/n
 lat=unit(np.cross(up,axis));norm=unit(np.cross(axis,lat))
 x=np.array(x);s=np.array(sections)
 pos=np.linspace(x[0],x[-1],39)
 rad=PchipInterpolator(x,s[:,0])(pos)
 drift=PchipInterpolator(x,s[:,1])(pos)
 rings=[]
 for j,z in enumerate(pos):
  t=j/(len(pos)-1);ff=1+flute*np.cos(v*7+.8*(1-t))+.028*np.cos(3*v-.9)
  rings.append(origin+z*axis+drift[j]*norm+rad[j]*ff[:,None]*(np.cos(v[:,None])*lat+scale2*np.sin(v[:,None])*norm))
 return g.loft(np.array(rings))
def mesh_shell(m,N1,N2,nref,thick):
 p=m.vertices; f=m.faces; n=normals(p,f)
 if np.dot(n.mean(axis=0),nref)<0:n=-n;f=f[:,::-1]
 taper=np.repeat(np.sin(np.linspace(.20,2.88,N1))*.78+.22,N2)
 t=thick*taper
 vv=np.vstack((p+n*t[:,None]*.5,p-n*t[:,None]*.5)); edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
 _,inv,cnt=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
 a,b=edges[cnt[inv]==1].T; o=len(p)
 wall=np.vstack((np.c_[b,a,a+o],np.c_[b,a+o,b+o]))
 return fix(vv,np.vstack((f,f[:,::-1]+o,wall)))
report={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'algorithm':'CYBR GEO BezierPatch, Graph, sweep, loft, sculpt, native Solid via compiled OpenCascade; glTF writer is fixture-specific transport only','wing':{},'shell':{},'bubbles':{},'anatomy_assumptions':'stylized fossil fly with no attributed species, shape/placement anchored to source, not a scan'}
wing_parts={}; replacement={};graph=g.Graph()
def wings(i):
 v=read(i,'POSITION'); root=v[np.argmin(np.linalg.norm(v,axis=1))]*.87
 tip=(v[0]+v[1])*.5
 span=unit(tip-root); ch=unit((v[1]-v[0])-np.dot(v[1]-v[0],span)*span)
 n=unit(np.cross(span,ch)); n=n if n[2]>=0 else -n
 # Seven spanwise rows × five chordwise controls. Broad leading shoulder,
 # tapered rear, and tip curl. Positive span projection makes patch injective.
 fractions=np.arange(7)/6; widths=np.array([.023,.072,.120,.143,.166,.131,.0055])
 sweep=np.array([0,.006,.013,.025,.022,.008,-.021])
 curve=np.array([.0,.007,.028,.032,.010,-.023,-.025]) * (1 if i==86 else .86)
 length=np.linalg.norm(tip-root)*1.045
 controls=[]
 for t,w,s,c in zip(fractions,widths,sweep,curve):
  row=[]
  for vq in np.linspace(-1,1,5):
   arch=(1-vq*vq)*(.009+.020*np.sin(np.pi*t))
   twist=vq*(.006*np.sin(2.2*np.pi*t)+.011*t)*(1 if i==86 else -1)
   row.append(root+span*(t*length)+ch*(s+w*.52*vq)+n*(c+arch+twist))
  controls.append(row)
 patch=g.BezierPatch(np.array(controls))
 nu,nv=39,21
 membrane=mesh_shell(patch.mesh(nu,nv),nu,nv,n,.00165)
 def vein(rails,rad,ncount=27):
  uv_path=g.bezier(np.column_stack((rails,np.zeros(len(rails)))),np.linspace(0,1,ncount))
  center=np.array([patch.point(t,v) for t,v,_ in uv_path])
  sn=np.array([unit(np.cross(patch.point(t,v,1,0),patch.point(t,v,0,1))) for t,v,_ in uv_path])
  sn*=np.where((sn@n)[:,None]>=0,1,-1)
  theta=np.arange(8)*2*np.pi/8; sec=np.c_[np.cos(theta),np.sin(theta)]
  r=np.interp(np.linspace(0,1,ncount),np.linspace(0,1,len(rad)),rad)
  # Radius larger than offset at the patch face: veins are seated, not floating.
  h=.00082+np.maximum(0,r*.42-.00015)
  return g.sweep(sec,center+sn*h[:,None],scale=np.c_[r,r*.66],initial_normal=n)
 curves=[
  ([(.005,.25),(.28,.02),(.70,.034),(.985,.30)],[.0026,.00205,.00115,.00054]),
  ([(.01,.44),(.27,.36),(.62,.28),(.992,.53)],[.00275,.00223,.00155,.00062]),
  ([(.035,.68),(.24,.90),(.69,.74),(.990,.77)],[.0022,.00185,.0011,.00046]),
  ([(.08,.57),(.27,.51),(.53,.56),(.89,.84)],[.0022,.00158,.00113,.00051]),
  ([(.37,.39),(.54,.58),(.63,.94)],[.0014,.0011,.00042]),
  ([(.58,.36),(.70,.15),(.76,.08)],[.00126,.00097,.00055]),
  ([(.49,.74),(.55,.80),(.61,.98)],[.00114,.00076,.00038]),
  ([(.24,.25),(.32,.30),(.405,.56)],[.00105,.00073,.00051]),
  ([(.38,.61),(.46,.55),(.52,.35)],[.00095,.00064,.00041]),
  ([(.69,.56),(.77,.60),(.87,.97)],[.0012,.00086,.00034]),
  ([(.80,.24),(.86,.36),(.91,.60)],[.00113,.00072,.00039]),
 ]
 veins=[vein(pts,r) for pts,r in curves]
 rootInside=(np.linalg.norm(root)<.13)
 assert rootInside and len(veins)==11
 report['wing'][str(i)]={'method':'CYBR GEO BezierPatch tessellation, closed thickness walls, longitudinal and cross veins using surface-registered rotation-minimizing sweep', 'root_xyz':root.tolist(),'root_inside_original_thorax_radius':bool(rootInside),'polynomial_controls':np.array(controls).tolist(),'membrane':membrane.report(),'signedVolume':float(volume(membrane.vertices,membrane.faces)),'veins':len(veins),'veinGeometry':sum(len(p.faces) for p in veins)}
 wing_parts[i]=(membrane,veins)
 return [membrane,*veins]
def posterior():
 o=np.array([.041,-.045,.058]); ax=unit(np.array([.492,-.545,.694]));up=np.array([0,0,1.]);x=np.array([-.046,-.025,0,.023,.051,.064,.080,.104,.127,.139,.153,.178,.193,.205,.219,.232,.244,.250])
 rad=np.array([.023,.054,.084,.100,.104,.095,.105,.106,.094,.101,.101,.085,.090,.075,.063,.040,.018,.004])
 drift=.011*np.sin(np.linspace(0,2.4,len(rad)))
 return ring_body(o,ax,up,x,np.c_[rad,drift],.83,.047)
def thorax():
 origin=np.array([.002,-.009,-.015]); ax=unit(np.array([-.53,.50,-.679])); t=np.linspace(-.116,.117,13)
 r=np.array([.016,.054,.083,.104,.114,.125,.122,.115,.102,.089,.068,.050,.022])
 return ring_body(origin,ax,np.array([0,0,1]),t,np.c_[r,np.zeros(len(r))],.92,.053)
def head():
 o=np.array([-.075,.079,-.102]);ax=unit(np.array([-.55,.48,-.61]))
 return ring_body(o,ax,np.array([0,0,1]),[-.051,-.032,-.012,.012,.037,.054,.065],np.c_[[.019,.046,.064,.066,.055,.032,.007],[0,0,0,.001,.005,.002,0]],.96,.034)
def joint_leg(i):
 a=read(i,'POSITION');c=a.mean(0);u,ss,v=np.linalg.svd(a-c,full_matrices=False);radial=v[0]
 z=(a-c)@radial; e0=c+radial*z.min();e1=c+radial*z.max()
 root,tip=(e0,e1) if np.linalg.norm(e0)<np.linalg.norm(e1) else (e1,e0)
 root*=.78
 away=unit(tip-root); side=unit(np.cross(away,np.array([-.46,.48,-.67]))); sign=1 if i%2==0 else -1
 knee=root+.49*(tip-root)+side*sign*.042+np.array([0,.002,-.016]); talus=root+.81*(tip-root)+side*sign*.011
 path1=path_sweep([root,root+(knee-root)*.4,knee], [.010,.0095,.0066],26,12)
 path2=path_sweep([knee*.97+root*.03,knee+(talus-knee)*.30,talus], [.0071,.0064,.0042],24,10)
 path3=path_sweep([talus*.96+knee*.04,talus+(tip-talus)*.57,tip,tip+away*.024-side*sign*.012], [.0047,.0044,.003,.00125],22,9)
 toe=path_sweep([tip,tip+away*.008,tip+away*.019+side*.013], [.0030,.0023,.001],14,8)
 return [path1,path2,path3,toe]
def compound_eye(i):
 v=read(i,'POSITION'); c=(v.max(axis=0)+v.min(axis=0))*.5
 n=unit(c-np.array([-.073,.079,-.098]));up=np.array([0,1.,0]);axis=unit(np.cross(n,up));t=np.cross(n,axis)
 centers=np.linspace(-.022,.037,18);rad=.044*np.sqrt(np.maximum(.006,1-((centers-.002)/.0375)**2))
 th=np.arange(36)*2*np.pi/36; control=[]
 for j,x in enumerate(centers):
  ij=1+.020*np.sin(9*th+j*2*np.pi/3)
  control.append(c+n*x+rad[j]*ij[:,None]*(np.cos(th[:,None])*axis+np.sin(th[:,None])*t*.95))
 return g.loft(np.array(control))
def head_extras():
 n=unit(np.array([-.075,.079,-.102]))
 ref=np.array([-.091,.101,-.123]);side=unit(np.cross(n,np.array([0,0,1.])))
 m=[]
 for sign in (-1,1):
  s=sign*side; b=ref+s*.025
  knot=b+n*.036+s*.018;tip=knot+n*.058+s*.024+np.array([0,.014,.017])
  m.append(path_sweep([b,b+n*.026,knot], [.005,.004,.0032],18))
  m.append(path_sweep([knot+n*-.002,knot+n*.016+s*.017,tip], [.0035,.0028,.00089],22))
  for j in range(3):
   existing=g.bezier(np.array([knot+n*-.002,knot+n*.016+s*.017,tip]),.50+j*.13)
   m.append(path_sweep([existing,existing+n*.005,existing+n*.013+s*(.004+.004*j)], [.0019,.0014,.00056],11))
 return m
graph.op('thorax',thorax);graph.op('abdomen',posterior);graph.op('head',head)
graph.op('faceappendages',head_extras)
for i in (84,85):graph.op('part'+str(i),lambda i=i:compound_eye(i))
for i in (86,87):graph.op('part'+str(i),lambda i=i:wings(i))
for i in range(88,94):graph.op('part'+str(i),lambda i=i:joint_leg(i))
def native_sockets():
 if os.getenv('CYBR_MESH_ONLY'): return []
 out=[]; report['compiled_mounts']=[]
 axis=unit(np.array([-.52,.52,-.68]));side=unit(np.cross(axis,np.array([0.,0.,1.])))
 for hand in (-1.,1.):
  origin=np.array([-.079,.087,-.110])+hand*side*.026
  q=np.linspace(0,2*np.pi,16,endpoint=False)
  b=unit(np.cross(axis,side))
  xx=np.array([-.014,-.007,0,.006,.012])
  radii=np.array([.007,.010,.0115,.0091,.004])
  sections=[origin+axis*t+r*(np.cos(q)[:,None]*side+np.sin(q)[:,None]*b*.84) for t,r in zip(xx,radii)]
  solid=g.Solid.loft(sections,ruled=False)
  mesh=solid.mesh(tolerance=.00025,angular_tolerance=.18)
  out.append(mesh)
  report['compiled_mounts'].append({'engine':'CYBR GEO Solid.loft (compiled CadQuery/OCP/OpenCascade)', 'volume':float(solid.volume),'topology':mesh.report()})
 return out
graph.op('compiled_antennal_sockets',native_sockets)
parts=graph.build()
def get(k):
 return parts.outputs[k]
for i,ks in {81:['thorax'],82:['abdomen'],83:['head','faceappendages','compiled_antennal_sockets'],**{j:['part'+str(j)] for j in range(84,94)}}.items():
 obs=[]
 for k in ks:
  q=get(k);obs.extend(q if isinstance(q,(tuple,list)) else [q])
 if i in (86,87): arr=[pack([obs[0]],4),pack(obs[1:],2)]
 else: arr=[pack(obs,3 if i in (84,85) else 2)]
 replacement[i]=(arr,obs)
 d['meshes'][i]['primitives']=arr
 print('GEO native-part',i, sum(len(o.vertices) for o in obs),sum(len(o.faces) for o in obs),flush=True)
report['fly_nodes']=list(sorted(replacement))
report['fly_triangles']={str(i):sum(len(x.faces) for x in objects) for i,(a,objects) in replacement.items()}
assert d['materials']==old['materials'] and d['nodes']==old['nodes'] and d['meshes'][:81]==old['meshes'][:81]
d['buffers'][0]['byteLength']=len(raw);d['buffers'][0]['uri']=uri.split(',')[0]+','+base64.b64encode(raw).decode()
OUT.write_text(json.dumps(d,separators=(',',':')))
STATS.write_text(json.dumps(report,indent=2))
