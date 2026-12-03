"""Run native OpenCascade attachment detail independently of the main spline graph."""
import os,sys,warnings,json,hashlib,numpy as np
from pathlib import Path
import cybrgeo as g
warnings.filterwarnings('ignore',message='Canonicalized')
origin=np.array([-.090,.103,-.117]); axis=np.array([-.53,.50,-.679]);axis/=np.linalg.norm(axis)
hand=np.cross(axis,[0.,0.,1.]);hand/=np.linalg.norm(hand);axis_spin=np.cross([0.,0.,1.],axis)
theta=np.rad2deg(np.arccos(axis[2]))
out=[]
# Short filleted annulus around each antenna root, centered on its construction datum.
for sign in (-1,1):
 center=origin+hand*sign*.025
 solid=g.Solid.cylinder(.0075,.011).subtract(g.Solid.cylinder(.0041,.020).move((0,0,-.005)))
 solid=solid.rotate((0,0,0),axis_spin,theta).move(center.tolist())
 m=solid.mesh(tolerance=.00020,angular_tolerance=.20)
 out.append({'vol':float(solid.volume),'v':m.vertices.tolist(),'f':m.faces.tolist(),'r':m.report()})
print(json.dumps({'method':'CYBR GEO Solid.cylinder, Solid.subtract, Solid.rotate, Solid.move, Solid.mesh compiled CadQuery/OCP/OpenCascade. Annuli at antennal socket edges; no biological fluid modeling.', 'parts':out}))
