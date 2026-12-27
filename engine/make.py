"""Voice + render one or more videos from specs/. Usage: python3 engine/make.py 18 19 20 [--preview]
Output: out/cabinfacts-NN-name.mp4 (or out/NN-name.png contact sheet with --preview)."""
import sys,os,glob,json,subprocess,urllib.request,shutil
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=os.path.join(R,"models"); O=os.path.join(R,"out"); os.makedirs(M,exist_ok=True); os.makedirs(O,exist_ok=True)
for f in ("kokoro-v1.0.onnx","voices-v1.0.bin"):
    p=os.path.join(M,f)
    if not os.path.exists(p): urllib.request.urlretrieve("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"+f,p+".part"); os.rename(p+".part",p)
import soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro(M+"/kokoro-v1.0.onnx",M+"/voices-v1.0.bin"); pv="--preview" in sys.argv
for n in [a for a in sys.argv[1:] if a[0]!="-"]:
    spec,=glob.glob(f"{R}/specs/{n}-*.json"); name=os.path.basename(spec)[:-5]; vo=f"/tmp/vo-{n}"; wd=f"/tmp/wd-{n}"; shutil.rmtree(wd,ignore_errors=True); os.makedirs(vo,exist_ok=True)
    for i,s in enumerate(json.load(open(spec))["scenes"]):
        a,sr=k.create(s.get("say") or s["text"].replace("*",""),voice="af_heart",speed=1.0,lang="en-us"); sf.write(f"{vo}/{n}-{i:02d}.wav",a,sr)
    e=dict(os.environ,VO=vo,WD=wd,COVERPNG=f"{O}/cover-{name}.png"); subprocess.check_call([sys.executable,R+"/engine/render.py",spec,f"{O}/cabinfacts-{name}.mp4"]+(["preview"] if pv else []),env=e)
    if pv: shutil.copy(wd+"/sheet.png",f"{O}/{name}.png")
