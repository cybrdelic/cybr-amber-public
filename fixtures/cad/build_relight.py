"""Reference-driven world-space HDR lighting for the verified solid-amber GEO scenes.
No reference pixels are used as textures, and the original mesh/material buffers are untouched.
"""
from pathlib import Path
import hashlib,math,json,zipfile,sys
P=Path(sys.argv[1]); SRC=P/"CYBR-GEO-Solid-Amber-Aether-Scene-Kit.zip"; LIGHT=P/"Amber-Cinematic-Inputs.zip"
Z=zipfile.ZipFile(SRC); A=zipfile.ZipFile(LIGHT); Q=Path(sys.argv[2]);Q.mkdir(exist_ok=True,parents=True)
O=Q/"payload";O.mkdir(exist_ok=True)
def h(p):return hashlib.sha256(p).hexdigest()
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    l=math.sqrt(dot(a,a));return tuple(x/l for x in a)
W,H=512,256
trig=[(math.cos(t),-math.sin(t)) for i in range(W) for t in [((i+.5)/W-.5)*2*math.pi]]
def bake(path,s):
    forward=unit([a-b for a,b in zip(s['cam'],s['target'])])
    right=unit(cross([0,1,0],forward))
    up=cross(forward,right)
    lamps=[]
    for name,d,color,ap in s['lights']:
        axis=unit([dot(row,d) for row in zip(right,up,forward)])
        r=unit(cross(up,axis));u=cross(axis,r)
        lamps.append((axis,r,u,color,*map(math.radians,ap)))
    with path.open("xb") as f:
        f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {H} +X {W}\n'.encode())
        for y in range(H):
            phi=(y+.5)/H*math.pi;si,co=math.sin(phi),math.cos(phi)
            channels=[bytearray() for _ in range(4)]
            for x,z in trig:
                d=(x*si,co,z*si); a=list(s['base'])
                for axis,r,u,color,ax,ay in lamps:
                    cos=dot(d,axis)
                    if cos<=0.:continue
                    dx,dy=math.atan2(dot(d,r),cos)/ax,math.atan2(dot(d,u),cos)/ay
                    m=math.exp(-.5*(dx*dx+dy*dy))
                    for c in range(3):a[c]+=m*color[c]
                frac,pow=math.frexp(max(a));scale=2.**(8-pow)
                for c in range(3):channels[c].append(min(255,int(a[c]*scale)))
                channels[3].append(pow+128)
            f.write(bytes((2,2,W>>8,W&255)))
            for row in channels:
                for i in range(0,W,128):
                    data=row[i:i+128];f.write(bytes([len(data)])+data)
src_shots=json.loads(A.read("shots.json"))["shots"]; ctrl=src_shots["02-cool-edge"]; raw=A.read("02-cool-edge.hdr")
(O/"source-02-cool-edge.hdr").write_bytes(raw)
bake(Q/"check-exact-source-A.hdr",ctrl)
byte_exact=(Q/"check-exact-source-A.hdr").read_bytes()==raw
assert byte_exact, "Original cool-edge HDR formula failed reconstruction."
B0={"cam":[1.95,.26,4.75],"target":[0,.025,0],"fov":34.,
    "base":[.0011,.0013,.0020],"lights":[
      ("amber crescent",[.90,-.15,-1],[23,14,5],[7.2,10]),
      ("cool rim",[-1,.18,-.46],[1.4,4.5,9.4],[6,21]),
      ("pin of warmth",[.82,.94,.12],[.77,.40,.22],[8,4])
      ]}
sourceB=O/"source-amber-eclipse-v2.hdr"
bake(sourceB,B0)
b_exact=h(sourceB.read_bytes())=="9ce03c11bee8e7e1d06530360f5ee44344ecf2cf9f84f10a78daf30c6c02449b"
assert b_exact,(h(sourceB.read_bytes()),"Eclipse source formula did not match the retained raw HDR.")

m=json.loads(Z.read("scenes/solid-manifest.json")); report={"sourceA":{"note":"Exact source HDR recipe and raw HDR from prior 02-cool-edge amber photograph, rerotated analytically to current camera frame. Original formula reproduced source HDR byte for byte before rebasing.","sha256":h(raw),"calibrationFrameMatched":True,"sourceOriginalCamera":ctrl["cam"],"sourceOriginalTarget":ctrl["target"],"sourceOriginalVFOV":ctrl["fov"],"exposure":.75,"exposureSource":"Retained Aether reference log: environment yaw zero and gain 1, sole HDR lighting, scene exposure scale 0.75."},
"sourceB":{"note":"Exact recovered eclipse source HDR formula. Reproduced the retained original bytes by SHA-256 before rebasing the panel axes to current camera.","sha256":h(sourceB.read_bytes()),"calibrationFrameMatched":b_exact,"exposure":.65,"profile":B0},"shots":{}}
for k, md in m.items():
    b=Z.read(f"scenes/{k}-solid.bin");s=Z.read(f"scenes/{k}-solid.gltf");d=json.loads(s)
    assert len(d["nodes"])==10 and d["nodes"][-1]["name"]=="Studio sweep"
    assert all(n>=0 for n in d["scenes"][0]["nodes"])
    original_geometry={k1:d[k1] for k1 in ("meshes","materials","nodes","buffers","bufferViews","accessors")}
    d["scenes"][0]["nodes"]=d["scenes"][0]["nodes"][:-1]
    assert len(d["scenes"][0]["nodes"])==9
    assert all(d[k1]==v for k1,v in original_geometry.items())
    d["nodes"]=d["nodes"][:9]
    d["meshes"]=d["meshes"][:9]
    assert d["nodes"]==original_geometry["nodes"][:9] and d["meshes"]==original_geometry["meshes"][:9]
    (O/f"{k}-solid.bin").write_bytes(b)
    (O/f"{k}-solid-studio.gltf").write_bytes(s)
    (O/f"{k}-solid-seamless.gltf").write_text(json.dumps(d,separators=(",",":")))
    assert d["buffers"][0]["byteLength"]==len(b)
    for look,rig,ev in [("A-cool-edge",ctrl,.75),("B-eclipse",B0,.65)]:
        spec=dict(rig,cam=md["camera"],target=md["target"]); path=O/f"{k}-{look}.hdr";bake(path,spec)
        assert path.stat().st_size==len(raw)
        gfx=f"{k}-solid-seamless.gltf"
        n=f'{k}-{look}'
        flags=["--headless","--reference","--neutral-gltf","--scene-exposure-scale",str(ev),"--gltf",gfx,"--authored-hdr",path.name,
            "--width","720","--height","450","--cam-pos",",".join(map(str,md["camera"])),"--cam-target",",".join(map(str,md["target"])),
            "--focal",str(md["focal"]),"--samples","1024","--render-frame",n+'.png']
        report["shots"][n]={"scene":gfx,"cadParts":9,"triangles":md["trueSourceTriangles"],"sceneBufferSHA256":h(b),"sourceSceneSHA256":h(s),"hdrSHA256":h(path.read_bytes()),"hdr":path.name,"camera":md["camera"],"target":md["target"],"focal":md["focal"],"flags":flags}
(O/"relight-manifest.json").write_text(json.dumps(report,indent=2)+"\n")
(O/"README.txt").write_text("""Reference-matched Aether studio relighting, two unchanged solid-amber CYBR GEO subjects.
Look A: exact analytic 02-cool-edge source HDR recipe, rebased to each camera, at exact reference exposure 0.75. The original raw source also ships as source-02-cool-edge.hdr, and the exact origin recipe is verified by byte equality with the archive HDR at its original camera.
Look B: exact recovered eclipse-v2 source lighting formula with the same neutral-reference exposure 0.65. The raw original is reproduced by SHA-256, supplied as source-amber-eclipse-v2.hdr. Panels are rebased unchanged to each camera.
The camera rays see the HDR background in the seamless version; the previous dark studio floor is the only scene-node omitted. Neither CAD shape nor any amber material changed, and original buffers are reused byte-for-byte. No screen-space additions, texture from reference, painted rim or transmission cheats. Full unchanged grounded scene also supplied for either look, if desired.
The two look names represent first staged native rendering passes, not already verified render matches. Aether RTX run and visual match still required. The matching objects in the user references are very differently shaped, and planar facets cannot place specular or transmitted contours exactly where a round lump placed them.
See relight-manifest.json for per-shot exact flags. Run these flags from payload (with Aether's usual runtime shaders available). Use 360x225 at 64-128 samples first for a fast visual gate; the final target is 960x600 and 4096 spp.
""")
out=P/"CYBR-GEO-Solid-Amber-Floorless-Exact-Lighting-Kit.zip"
with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for f in sorted(O.iterdir()):z.write(f,f.name)
    z.write(Path(__file__),"build_relight.py")
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(out,out.stat().st_size,h(out.read_bytes()),"source A/B exact RGBE:",byte_exact,b_exact)
for n,a in report["shots"].items():print(n,a["hdrSHA256"],a["triangles"])
