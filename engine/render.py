import sys, json, os, subprocess, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
FD="/usr/share/fonts/truetype/google-fonts/"
FB=FD+"Poppins-ExtraBold.ttf" if os.path.exists(FD+"Poppins-ExtraBold.ttf") else FD+"Poppins-Bold.ttf"
INK=(28,32,48); YEL=(236,186,72); PAPER=(242,238,230); RED=(196,84,60); BLUE=(92,124,150); GREEN=(56,128,96); GREY=(172,172,178); SKIN=YEL
VID=os.path.basename(sys.argv[1])[:2]; VO=os.path.abspath(os.environ["VO"]) if os.environ.get("VO") else None
spec=json.load(open(sys.argv[1])); out=os.path.abspath(sys.argv[2]); WD=os.environ.get("WD","/tmp/out"); os.makedirs(WD,exist_ok=True); os.chdir(WD); preview=len(sys.argv)>3
scenes=spec["scenes"]; WORD=0.17; IN=0.2; OUT=0.25
def parse(text):
    ws=[]; hl=False
    for tok in text.split():
        if tok.startswith("*"): hl=True
        end="*" in tok[1:]
        ws.append((tok.replace("*",""),hl))
        if end: hl=False
    return ws
t0=0
def speech(k):
    subprocess.check_call(["ffmpeg","-y","-loglevel","error","-i",f"{VO}/{VID}-{k:02d}.wav","-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse","-ar","44100","-ac","1",f"vo{k}.wav"])
    w=wave.open(f"vo{k}.wav"); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float)/32768; return a
for k,s in enumerate(scenes):
    s["words"]=parse(s["text"]); n=len(s["words"])
    if VO:
        s["vo"]=speech(k); D=len(s["vo"])/44100
        wts=[len(w)+ (5 if w[-1] in ",.:?!" else 0) for w,_ in s["words"]]; tot=sum(wts); c=0; s["wt"]=[]
        for x in wts: s["wt"].append(D*c/tot); c+=x
        s["wd"]=D/n; s["dur"]=round((IN+D+(0.9 if k==len(scenes)-1 else 0.4)+OUT)*FPS)/FPS
    else:
        s["wt"]=[q*WORD for q in range(n)]; s["wd"]=WORD; s["dur"]=round((IN+n*WORD+(s.get("hold",1.0)+0.25)+OUT)*FPS)/FPS
    s["t0"]=t0; t0+=s["dur"]
TOTAL=t0
rng=np.random.default_rng(3)
grain=rng.normal(0,5,(H,W,1)); yy,xx=np.mgrid[0:H,0:W]
vig=1-0.16*(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)[...,None]/2
bg=np.clip((np.array(PAPER)+grain)*vig,0,255).astype(np.uint8); BG=Image.fromarray(bg).convert("RGBA")
ease=lambda u: 1-(1-min(max(u,0),1))**3
lerp=lambda a,b,u: tuple(int(a[i]+(b[i]-a[i])*u) for i in range(3))
S=2; BW,BH=1000,760
class Pen:
    def __init__(s,seed): s.im=Image.new("RGBA",(BW*S,BH*S),(0,0,0,0)); s.d=ImageDraw.Draw(s.im); s.r=np.random.default_rng(seed)
    def j(s,pts,a=1.1):
        o=[]
        for i in range(len(pts)-1):
            (x1,y1),(x2,y2)=pts[i],pts[i+1]; n=max(1,int(math.hypot(x2-x1,y2-y1)/45))
            for k in range(n): o.append((x1+(x2-x1)*k/n,y1+(y2-y1)*k/n))
        o.append(pts[-1]); n=s.r.normal(0,a,(len(o),2))
        return [((x+n[i][0])*S,(y+n[i][1])*S) for i,(x,y) in enumerate(o)]
    def line(s,pts,w=6,fill=INK,a=1.1):
        p=s.j(pts,a); s.d.line(p,fill=fill,width=w*S,joint="curve")
        for q in (p[0],p[-1]): s.d.ellipse((q[0]-w*S/2,q[1]-w*S/2,q[0]+w*S/2,q[1]+w*S/2),fill=fill)
    def poly(s,pts,fill=None,w=6,outline=INK,a=1.1):
        p=s.j(pts+[pts[0]],a)
        if fill: s.d.polygon(p,fill=fill)
        if w: s.d.line(p+[p[1]],fill=outline,width=w*S,joint="curve")
    def ell(s,cx,cy,rx,ry,fill=None,w=6,outline=INK):
        s.poly([(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in np.linspace(0,6.283,28,endpoint=False)],fill,w,outline,min(1.1,min(rx,ry)*0.02))
    def text(s,xy,t,size,fill=INK,anchor="mm"): s.d.text((xy[0]*S,xy[1]*S),t,font=ImageFont.truetype(FB,size*S),fill=fill,anchor=anchor)
def rr(x1,y1,x2,y2,r):
    p=[]
    for cx,cy,a0 in ((x2-r,y1+r,-90),(x2-r,y2-r,0),(x1+r,y2-r,90),(x1+r,y1+r,180)):
        for a in np.linspace(a0,a0+90,7): p.append((cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))))
    return p
def bulb(p,t,s,lv=None):
    if lv is None: lv=1-0.9*ease((t-IN-3*WORD)/0.5)
    if lv>0.3:
        for a in range(-200,21,36):
            r1,r2=230,230+90*lv; c,sn=math.cos(math.radians(a)),math.sin(math.radians(a))
            p.line([(500+r1*c,320+r1*sn),(500+r2*c,320+r2*sn)],6,YEL)
    p.ell(500,320,165,180,lerp(GREY,YEL,lv)); p.line([(440,330),(470,270),(500,330),(530,270),(560,330)],7)
    p.poly([(430,490),(570,490),(560,600),(440,600)],(120,120,134)); p.line([(440,530),(560,530)],6); p.line([(445,565),(555,565)],6)
def sleeper(p,t,s):
    A=lambda cx,cy,r,a: (cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a)))
    p.poly([A(470,390,200,a) for a in np.linspace(50,310,30)]+[A(570,390,156,a) for a in np.linspace(280.6,79.4,24)],YEL)
    for k,(x,y,r) in enumerate(((720,230,34),(800,400,22),(690,520,26))):
        r=r*(1+0.12*math.sin(t*5+k)); p.poly([(x,y-r),(x+r*0.28,y-r*0.28),(x+r,y),(x+r*0.28,y+r*0.28),(x,y+r),(x-r*0.28,y+r*0.28),(x-r,y),(x-r*0.28,y-r*0.28)],INK,0,a=0.3)
    u=ease((t-IN-WORD)/0.3)
    if u>0: p.line([(210,640),(210+600*u,640-500*u)],12,RED,1.2)
def eye(p,t,s,wide=False):
    u=1 if wide else ease(t/(s["dur"]-0.4))
    top=[(170+660*k/14,380-205*math.sin(math.pi*k/14)) for k in range(15)]; bot=[(830-660*k/14,380+175*math.sin(math.pi*k/14)) for k in range(15)]
    p.poly(top+bot[1:-1],(255,255,255)); p.ell(500,375,140,140,BLUE); p.ell(500,375,38+78*u,38+78*u,INK,0); p.ell(555,320,22,22,(255,255,255),0)
    for a in (-130,-110,-90,-70,-50):
        c,sn=math.cos(math.radians(a)),math.sin(math.radians(a)); p.line([(500+330*c*1.0,400+235*sn),(500+385*c,400+290*sn)],6)
    if wide and t>0.5: 
        v=ease((t-0.5)/0.25); p.line([(730,640),(790,700),(790+110*v,700-150*v)] if v>0.4 else [(730,640),(790,700)],12,GREEN,1.2)
def watch(p,t,s,fast=False):
    sh=(8*math.sin(t*40) if fast else 0); cx=500+sh
    p.poly([(cx-40,60),(cx+40,60),(cx+40,120),(cx-40,120)],(120,120,134)); p.line([(cx+160,165),(cx+195,130)],9)
    p.ell(cx,340,225,225,(255,255,255),7)
    for k in range(12):
        a=k*math.pi/6; p.line([(cx+182*math.sin(a),340-182*math.cos(a)),(cx+204*math.sin(a),340-204*math.cos(a))],7,a=1)
    p.text((cx,675),s.get("label","90 sec"),104,RED); a=t*(9 if fast else 3.2)
    p.line([(cx,340),(cx+160*math.sin(a),340-160*math.cos(a))],8,RED,1); p.ell(cx,340,20,20,INK,0)
def exitp(p,t,s):
    p.poly(rr(230,60,770,290,40),GREEN); p.text((500,172),"EXIT",130,(255,255,255))
    p.line([(180,740),(420,380)],6); p.line([(820,740),(580,380)],6)
    for i in range(5):
        on=t>0.25+i*0.13; k=i/4; y=710-k*290; r=30-k*14
        for sx in (-1,1):
            x=500+sx*(250-k*150); p.ell(x,y,r,r*0.7,YEL if on else (210,205,195),6)
def window(p,t,s,u=None):
    u=ease((t-IN-4*WORD)/0.7) if u is None else u; L=Image.new("RGBA",(BW*S,BH*S),(196,218,230,255)); d=ImageDraw.Draw(L)
    d.ellipse((560*S,200*S,680*S,320*S),fill=YEL)
    for cx,cy,r in ((400,470,60),(460,440,75),(530,475,62),(465,490,70)): d.ellipse(((cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S),fill=(255,255,255))
    yb=660-(520*u); d.rectangle((0,0,BW*S,yb*S),fill=(205,203,210)); 
    for y in range(90,int(yb),48): d.line((300*S,y*S,700*S,y*S),fill=(170,168,178),width=5*S)
    d.rectangle((300*S,(yb-22)*S,700*S,yb*S),fill=(120,120,134))
    m=Image.new("L",(BW*S,BH*S),0); ImageDraw.Draw(m).rounded_rectangle((300*S,70*S,700*S,690*S),170*S,fill=255)
    p.im.paste(L,(0,0),m); p.poly(rr(300,70,700,690,170),None,8); p.poly(rr(262,32,738,728,205),None,4)
def planebody(p,by,wing=True):
    p.poly([(215,352+by),(170,215+by),(235,215+by),(350,340+by)],RED)
    p.poly([(190,392+by),(215,350+by),(700,335+by),(790,352+by),(835,385+by),(790,415+by),(700,428+by),(260,428+by)],(255,255,255))
    p.poly([(470,405+by),(590,405+by),(430,600+by),(375,600+by)] if wing else [(470,405+by),(600,405+by),(520,468+by),(450,468+by)],BLUE)
    p.poly([(205,395+by),(290,395+by),(215,455+by),(180,455+by)],BLUE)
    for x in range(330,700,46): p.ell(x,375+by,8,8,INK,0)
    p.poly([(735,352+by),(782,360+by),(800,378+by),(740,378+by)],BLUE,4)
def plane(p,t,s):
    by=14*math.sin(t*2.4)
    for i,(x,y) in enumerate(((880,170),(1100,610),(1350,330))):
        x=(x-t*220)%1300-150
        for dx,dy,r in ((-50,10,42),(0,-14,56),(55,12,42)): p.ell(x+dx,y+dy,r,r*0.75,(255,255,255),0)
    for k,y in enumerate((340,385,430)): p.line([(40+40*k,y+by),(140+40*k,y+by)],4,GREY)
    planebody(p,by)
DK=(120,120,134); LT=(226,226,232); SKY=(196,218,230)
def check(p,x,y,z,u):
    if u>0: p.line([(x,y),(x+z*0.4,y+z*0.4),(x+z*0.4+z*0.75*u,y+z*0.4-z*u)] if u>0.3 else [(x,y),(x+z*0.4,y+z*0.4)],12,GREEN,1.2)
def cross(p,x1,y1,x2,y2,u):
    if u>0: p.line([(x1,y1),(x1+(x2-x1)*min(u*2,1),y1+(y2-y1)*min(u*2,1))],14,RED,1.2)
    if u>0.5: p.line([(x2,y1),(x2-(x2-x1)*(u*2-1),y1+(y2-y1)*(u*2-1))],14,RED,1.2)
def arrow(p,x1,y1,x2,y2,col=RED,w=10):
    a=math.atan2(y2-y1,x2-x1); p.line([(x1,y1),(x2,y2)],w,col,1)
    for da in (2.6,-2.6): p.line([(x2,y2),(x2+42*math.cos(a+da),y2+42*math.sin(a+da))],w,col,0.6)
def ground(p,t,s):
    p.line([(40,572),(960,572)],6)
    for x in range(80,960,150): p.line([(x,625),(x+80,625)],5,GREY)
    for x in (330,360,640): p.line([(x,500),(x,548)],6); p.ell(x,552,17,17,INK,0)
    planebody(p,70,False)
def door(p,t,s):
    v=s.get("v",0); p.poly(rr(300,30,700,730,80),None,4); p.poly(rr(330,60,670,700,60),(255,255,255))
    p.poly(rr(445,140,555,275,38),SKY); a=0.5*math.sin(t*9)*(v==0)
    p.line([(500-90*math.cos(a),440-90*math.sin(a)),(500+90*math.cos(a),440+90*math.sin(a))],16); p.ell(500,440,24,24,DK)
    if v==1: cross(p,250,120,750,640,ease((t-0.5)/0.5))
    if v==2:
        for k,y in enumerate((180,380,580)):
            o=22*math.sin(t*6+k); arrow(p,40+o,y,230+o,y)
    if v==3 and t>0.5: p.poly(rr(400,540,600,620,14),RED,5); p.text((500,580),"ARMED",44,(255,255,255))
def weight(p,t,s):
    y=-320*(1-ease(t/0.35))+ (10*math.sin(t*30)*max(0,1-(t-0.35)*4) if t>0.35 else 0)
    p.ell(500,205+y,58,52,None,14); p.poly([(380,260+y),(620,260+y),(710,650+y),(290,650+y)],DK); p.text((500,470+y),"TONNES",76,(255,255,255))
    p.line([(180,662),(820,662)],6)
def mask(p,t,s):
    y=-420*(1-ease(t/0.45)); sw=14*math.sin(t*2.5)
    p.line([(500,-20),(500+sw,150+y)],5,GREY)
    p.line([(405+sw,310+y),(500+sw,150+y),(595+sw,310+y)],5)
    p.line([(500+sw,490+y),(500+sw,560+y)],8,DK); p.poly(rr(440+sw,555+y,560+sw,730+y,34),(232,238,240))
    p.poly([(400+sw,300+y),(600+sw,300+y),(645+sw,470+y),(355+sw,470+y)],YEL); p.ell(500+sw,470+y,145,34,(248,226,160))
def descent(p,t,s):
    p.line([(150,90),(150,650),(900,650)],6)
    for x in range(180,880,60): p.line([(x,545),(x+30,545)],4,GREY)
    p.text((330,598),"10,000 ft",46,DK); pts=[(190,170),(400,170),(520,230),(700,470),(770,535),(870,545)]
    u=ease((t-0.2)/1.6)*(len(pts)-1); k=int(min(u,len(pts)-2)); f=u-k; tip=(pts[k][0]+(pts[k+1][0]-pts[k][0])*f,pts[k][1]+(pts[k+1][1]-pts[k][1])*f)
    p.line(pts[:k+1]+[tip],10,RED,0.8); p.ell(tip[0],tip[1],20,20,RED,0)
def holewin(p,t,s):
    window(p,t,s,1); p.ell(500,640,9,9,INK,0); u=ease((t-0.35)/0.3)
    if u>0:
        p.line([(772,668),(850,746)],16); p.ell(700,596,100*u,100*u,SKY,8); p.ell(700,596,17*u,17*u,INK,0)
    if s.get("v"): check(p,770,250,110,ease((t-0.7)/0.3))
def panes(p,t,s):
    v=s.get("v",0); p.text((165,380),"outside",40,DK); p.text((850,380),"cabin",40,DK)
    p.poly(rr(330,110,380,650,10),YEL if v==2 else SKY); p.poly(rr(482,110,518,545,8),SKY); p.poly(rr(482,585,518,650,8),SKY); p.poly(rr(630,110,650,650,6),SKY)
    if v==1:
        o=14*math.sin(t*6); arrow(p,600+o,565,410+o,565,RED,8)
    if v==2:
        for k,y in enumerate((230,380,530)):
            o=14*math.sin(t*6+k)
            if y<540: arrow(p,470+o,y,400+o,y,RED,8)
def nosmoke(p,t,s):
    p.poly([(290,350),(600,350),(600,410),(290,410)],(255,255,255)); p.poly([(600,350),(700,350),(700,410),(600,410)],YEL)
    p.line([(270,330+0*t),(250+12*math.sin(t*4),270),(275-12*math.sin(t*4),210),(250,150)],5,GREY)
    u=ease((t-0.3)/0.4)
    if u>0:
        p.ell(500,380,275,275,None,18,RED)
        p.line([(306,186),(306+388*u,186+388*u)],18,RED,1)
def ashtray(p,t,s):
    p.poly(rr(230,150,770,610,34),LT); p.poly([(340,330),(660,330),(630,480),(370,480)],DK); p.line([(340,330),(660,330)],10)
    for x,y in ((270,190),(730,190),(270,570),(730,570)): p.ell(x,y,9,9,DK,0)
    if s.get("v"):
        y=-200*(1-ease((t-0.3)/0.35)); p.poly([(520,230+y),(562,222+y),(585,330+y),(543,338+y)],(255,255,255)); p.poly([(520,230+y),(562,222+y),(557,200+y),(516,208+y)],YEL)
    else: p.text((500,240),"?",120,RED)
def clipboard(p,t,s):
    p.poly(rr(290,110,710,710,30),(255,255,255)); p.poly(rr(420,70,580,150,20),DK)
    for k,y in enumerate((270,410,550)):
        p.line([(450,y),(640,y)],12,GREY); check(p,350,y-18,52,ease((t-0.3-k*0.3)/0.25))
def binx(p,t,s):
    p.poly([(350,250),(650,250),(615,680),(385,680)],LT); p.poly(rr(315,200,685,262,18),DK)
    for x in (440,500,560): p.line([(x,300),(x+(x-500)*-0.15,640)],5,GREY)
    cross(p,270,160,730,720,ease((t-0.3)/0.5))
def bubble(p,t,s):
    p.poly([(300,500),(390,500),(270,650)],(255,255,255)); p.poly(rr(150,110,850,520,80),(255,255,255)); p.line([(310,514),(382,514)],12,(255,255,255),0)
    for k,(y,x2) in enumerate(((230,760),(320,690),(410,540))):
        u=ease((t-0.15-k*0.25)/0.3)
        if u>0: p.line([(240,y),(240+(x2-240)*u,y)],18,DK,0.8)
def slide(p,t,s):
    u=ease((t-0.4)/0.6); p.line([(60,712),(960,712)],6); p.poly(rr(110,40,400,470,50),(60,66,84)); p.poly(rr(90,20,420,490,60),None,4)
    if u>0:
        ex,ey=400+480*u,470+230*u; p.poly([(190,470),(400,470),(ex,ey),(ex-190,ey+12)],YEL)
        p.line([(400,470),(ex,ey)],12,(206,156,46)); p.line([(190,470),(ex-190,ey+12)],12,(206,156,46))
def rot(pts,px,py,a):
    c,sn=math.cos(a),math.sin(a); return [(px+(x-px)*c-(y-py)*sn,py+(x-px)*sn+(y-py)*c) for x,y in pts]
def seatshape(p,ox,ang,col=BLUE):
    p.line([(ox+30,560),(ox+10,690)],8); p.line([(ox+230,560),(ox+250,690)],8)
    p.poly(rot(rr(ox,150,ox+70,520,28),ox+35,520,ang),col); p.poly(rr(ox,500,ox+270,565,24),col)
def seat(p,t,s):
    v=s.get("v",0); p.line([(40,692),(960,692)],6)
    if v==1:
        a=-0.5*ease((t-0.3)/0.6); seatshape(p,470,a); seatshape(p,90,0,LT); cross(p,300,180,430,330,ease((t-0.9)/0.4))
    elif v==2:
        seatshape(p,170,0); seatshape(p,640,0,LT); a=-1.45*ease((t-0.5)/0.6)
        p.poly(rot([(470,372),(650,372),(650,392),(470,392)],650,382,-a),(255,255,255))
    else:
        seatshape(p,360,0)
        if v==3: check(p,640,330,120,ease((t-0.5)/0.3))
        else: arrow(p,290,470,290,200,RED,10)
ILL={"bulb":bulb,"dimbulb":lambda p,t,s:bulb(p,t,s,0.1),"sleeper":sleeper,"eye":eye,"eyewide":lambda p,t,s:eye(p,t,s,True),"watch":watch,"watchfast":lambda p,t,s:watch(p,t,s,True),"exit":exitp,"window":window,"plane":plane,"ground":ground,"door":door,"weight":weight,"mask":mask,"descent":descent,"holewin":holewin,"panes":panes,"nosmoke":nosmoke,"ashtray":ashtray,"clipboard":clipboard,"bin":binx,"bubble":bubble,"slide":slide,"seat":seat}
WHT=(255,255,255); PEACH=(244,214,190); WATER=(150,200,236)
def bigtext(p,t,s):
    u=ease(t/0.3); z=s.get("lsize",200); p.text((500,370),s["label"],int(z*(0.7+0.3*u)),tuple(s.get("lcol",RED)))
    w=ImageFont.truetype(FB,z).getlength(s["label"]); v=ease((t-0.25)/0.4)
    if v>0: p.line([(500-w/2,500),(500-w/2+w*v,500)],12,YEL,1.5)
def food(p,t,s):
    for k,x in enumerate((400,500,600)):
        o=14*math.sin(t*4+k); p.line([(x,250),(x+o,200),(x-o,150),(x,100)],6,GREY)
    p.ell(500,470,380,150,WHT); p.ell(500,470,280,105,(246,244,238),4)
    p.ell(420,455,115,55,(250,246,232),5)
    for x,y in ((570,430),(610,465),(575,500),(630,430),(540,470)): p.ell(x,y,20,20,GREEN,4)
    p.poly([(360,505),(500,470),(512,498),(372,530)],(232,140,70),5)
    p.line([(75,330),(75,660)],10,GREY)
    for x in (55,75,95): p.line([(x,270),(x,350)],7,GREY)
    p.line([(925,420),(925,660)],10,GREY); p.poly([(908,270),(942,270),(942,420),(908,420)],GREY,5)
    if s.get("v"):
        o=15*math.sin(t*6); arrow(p,800+0*o,90+o,800,290+o,RED,12)
def salt(p,t,s):
    v=s.get("v",0); cx=380 if s.get("label") else 500; a=(2.4+0.12*math.sin(t*16))*ease(t/0.3) if v else 0; px,py=cx,450
    p.poly(rot(rr(cx-100,170,cx+100,280,40),px,py,a),GREY); p.poly(rot(rr(cx-100,260,cx+100,640,44),px,py,a),WHT)
    for dx,dy in ((-45,-215),(0,-232),(45,-215),(-22,-250),(22,-250)):
        x,y=rot([(px+dx,py+dy)],px,py,a)[0]; p.ell(x,y,9,9,DK,0)
    if not v: p.text((cx,470),"SALT",60,DK)
    else:
        hx,hy=rot([(px,py-235)],px,py,a)[0]
        for k in range(9):
            f=(t*1.6+k/9)%1; p.ell(hx+(k%3-1)*22+8*math.sin(k),hy+20+f*260,7,7,WHT,3)
    if s.get("label"):
        u=ease((t-0.2)/0.3)
        if u>0: p.text((770,390),s["label"],int(150*(0.6+0.4*u)),RED)
def drop(p,t,s):
    v=s.get("v",0); k=1-0.4*ease((t-0.3)/1.2) if v==2 else 1; cx,cy,r=500,470,190*k
    pts=[(cx,cy-2*r)]+[(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))) for a in np.linspace(-60,240,26)]
    p.poly(pts,WATER); p.ell(cx-75*k,cy-25*k,26*k,46*k,WHT,0)
    if v==1: cross(p,250,80,750,700,ease((t-0.3)/0.5))
    if v==2:
        for j,x in enumerate((260,740)):
            f=(t*0.9+j*0.5)%1; arrow(p,x,520-f*220,x,380-f*220,GREY,8)
def bottle(p,t,s):
    lv=380+14*math.sin(t*3)
    p.poly(rr(400,210,600,700,50),(226,240,248)); p.poly(rr(412,lv,588,688,40),WATER,0)
    p.poly([(400,440),(600,440),(600,530),(400,530)],BLUE,0); p.line([(425,485),(465,465),(505,490),(545,465),(578,482)],6,WHT)
    for k in range(3):
        y=670-((t*90+k*70)%120); p.ell(455+k*45,y,9,9,WHT,3)
    p.poly(rr(400,210,600,700,50),None,6); p.poly(rr(440,120,560,215,16),BLUE)
    if s.get("v"): check(p,680,300,110,ease((t-0.4)/0.3))
def ear(p,t,s):
    v=s.get("v",0); p.ell(540,380,190,285,PEACH)
    p.line([(540+120*math.cos(a),370+190*math.sin(a)) for a in np.linspace(-1.7,1.3,16)],8)
    p.ell(500,420,34,48,(196,140,120),0)
    if v==1:
        for k,y in enumerate((260,380,500)):
            o=18*math.sin(t*6+k); arrow(p,70+o,y,250+o,y)
    if v==2:
        u=ease((t-0.2)/0.25)
        if u>0:
            p.text((830,180),"POP!",int(110*(0.5+0.5*u)),RED)
            for a in np.linspace(0,6.28,9,endpoint=False): p.line([(830+120*math.cos(a),180+95*math.sin(a)),(830+(120+40*u)*math.cos(a),180+(95+30*u)*math.sin(a))],6,YEL)
    if v==3: check(p,790,300,120,ease((t-0.4)/0.3))
def mountain(p,t,s):
    p.line([(40,660),(960,660)],6)
    p.poly([(560,660),(770,390),(960,660)],(222,228,234)); p.poly([(120,660),(450,190),(780,660)],(200,208,218))
    p.poly([(450,190),(525,297),(490,280),(455,310),(415,280),(378,297)],WHT)
    u=ease((t-0.2)/0.5)
    for x in range(480,920,48):
        if x<480+440*u: p.line([(x,190),(x+24,190)],5,RED)
    if u>0.6: p.text((750,125),s.get("label","8,000 ft"),72,RED)
def tri(p,t,s):
    v=s.get("v",0)
    for x in (220,500,780):
        p.poly(rr(x-100,260,x+100,580,85),None,5); p.poly(rr(x-78,282,x+78,558,68),SKY)
    z=42*(1+0.1*math.sin(t*6)); p.poly([(500-z,160-z*0.55),(500+z,160-z*0.55),(500,160+z*0.75)],INK,0)
    if v==1:
        u=ease((t-0.2)/0.4)
        if u>0.05: p.ell(500,165,105*u,105*u,None,10,RED)
def wingview(p,t,s):
    v=s.get("v",0); L=Image.new("RGBA",(BW*S,BH*S),SKY+(255,)); d=ImageDraw.Draw(L); Q=lambda pts:[(x*S,y*S) for x,y in pts]
    for cx,cy,r in ((520,230,45),(575,205,58),(630,232,45)): d.ellipse(((cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S),fill=WHT)
    fl=ease((t-0.4)/0.5) if v==1 else 0
    d.polygon(Q([(250,690),(760,500),(770,520+60*fl),(250,720+70*fl)]),fill=BLUE)
    d.polygon(Q([(250,560),(760,430),(760,500),(250,690)]),fill=(214,216,224))
    d.polygon(Q([(250,545),(760,418),(760,436),(250,566)]),fill=(160,166,180))
    m=Image.new("L",(BW*S,BH*S),0); ImageDraw.Draw(m).rounded_rectangle((300*S,70*S,700*S,690*S),170*S,fill=255)
    p.im.paste(L,(0,0),m); p.poly(rr(300,70,700,690,170),None,8); p.poly(rr(262,32,738,728,205),None,4)
    if v==2: check(p,770,250,110,ease((t-0.5)/0.3))
def toilet(p,t,s):
    v=s.get("v",0); p.poly(rr(300,110,640,370,40),LT)
    p.poly([(290,385),(650,385),(600,520),(545,560),(565,690),(375,690),(395,560),(340,520)],WHT)
    p.ell(470,387,180,36,(236,238,242)); p.ell(470,392,105,18,DK,0); p.ell(800,250,44,44,BLUE)
    if v==1:
        o=18*math.sin(t*8); arrow(p,470,160+o,470,320+o,RED,12); u=ease((t-0.2)/0.3)
        if u>0: p.text((800,130),"WHOOSH",int(62*(0.5+0.5*u)),RED)
    if v==2:
        p.line([(470,690),(470,728),(835,728),(835,690)],14,GREY); p.poly(rr(735,470,945,690,30),DK); p.text((840,580),"TANK",46,WHT)
        for k in range(4):
            f=(t*0.8+k*0.25)%1; p.ell(470+365*f,728,9,9,RED,0)
def tank(p,t,s):
    v=s.get("v",0)
    if v==2:
        p.line([(40,690),(960,690)],6); p.line([(330,600),(330,690)],10,DK); p.line([(670,600),(670,690)],10,DK)
        p.line([(740,520),(850,520),(850,575)],14,GREY); p.poly(rr(760,570,960,665,20),YEL); p.ell(810,675,22,22,INK,0); p.ell(910,675,22,22,INK,0)
    p.poly(rr(260,250,740,600,60),DK)
    for x in (300,700):
        for y in (290,560): p.ell(x,y,10,10,LT,0)
    p.text((500,425),"SEALED",70,WHT)
    if v==1: arrow(p,500,225,500,70,GREY,10); cross(p,400,50,600,240,ease((t-0.4)/0.4))
def leftside(p,t,s):
    v=s.get("v",0)
    p.poly([(470,332),(570,332),(440,95),(385,95)],LT); p.poly([(470,428),(570,428),(440,665),(385,665)],LT)
    p.poly([(150,350),(110,245),(160,245),(220,350)],LT); p.poly([(150,410),(110,515),(160,515),(220,410)],LT)
    p.poly([(110,352),(140,330),(820,330),(895,355),(918,380),(895,405),(820,430),(140,430),(110,408)],WHT)
    for x in range(200,780,48): p.ell(x,380,6,6,GREY,0)
    p.poly(rr(745,318,795,336,4),RED,3); p.text((230,120),"LEFT",46,DK); p.text((230,640),"RIGHT",46,DK)
    o=12*math.sin(t*5); arrow(p,770,120+o,770,290+o,GREEN,12)
    if v==1:
        u=ease((t-0.2)/0.4)
        if u>0:
            y=700-170*u; p.poly(rr(600,y-45,740,y+40,16),YEL); p.text((670,y),"FUEL",36,DK); p.poly(rr(770,y-45,930,y+40,16),BLUE); p.text((850,y),"BAGS",36,WHT)
    if v==2:
        r=34+8*math.sin(t*6); p.ell(860,365,15,15,RED,0); p.ell(860,365,r,r,None,6,RED)
def ship(p,t,s):
    by=6*math.sin(t*2.5)
    p.poly([(690,250+by),(740,250+by),(750,330+by),(680,330+by)],RED); p.poly(rr(360,320+by,780,450+by,20),WHT)
    for x in range(410,740,58): p.ell(x,385+by,13,13,SKY,4)
    p.poly([(110,440+by),(880,440+by),(840,570+by),(240,570+by)],BLUE)
    if s.get("label"): p.text((520,505+by),s["label"],56,WHT)
    for k in range(3):
        y=605+k*45; o=(t*60+k*40)%120
        for x0 in range(-120+int(o),1000,120): p.line([(x0,y),(x0+30,y-12),(x0+60,y)],5,SKY)
def wing(p,t,s):
    v=s.get("v",0); d=190*ease((t-0.2)/0.9) if v==1 else 45+25*math.sin(t*3); tip=930
    yat=lambda x,b: b-d*((x-330)/(tip-330))**2; xs=np.linspace(330,tip,16)
    if v==1: p.line([(330,470),(950,470)],4,GREY)
    p.poly([(x,yat(x,440)) for x in xs]+[(x,yat(x,505-50*(x-330)/(tip-330))) for x in xs[::-1]],LT)
    p.line([(560,yat(560,500)),(560,yat(560,525))],8); p.ell(560,yat(560,560),80,50,(205,209,219)); p.ell(560,yat(560,560),40,28,DK,0)
    p.ell(210,470,140,140,WHT)
    for dx in (-75,-28,28,75): p.poly([(210+dx-20,395),(210+dx+20,395),(210+dx+16,430),(210+dx-16,430)],DK,0)
    p.ell(210,600,22,40,DK,0)
    if v==1 and t>0.7:
        arrow(p,955,470,955,470-d+25,RED,10); p.text((770,170),s.get("label","7.6 m"),84,RED)
    if v==2: check(p,720,170,110,ease((t-0.4)/0.3))
ILL.update({"bigtext":bigtext,"food":food,"salt":salt,"drop":drop,"bottle":bottle,"ear":ear,"mountain":mountain,"tri":tri,"wingview":wingview,"toilet":toilet,"tank":tank,"leftside":leftside,"ship":ship,"wing":wing})
def sqwin(p,t,s):
    v=s.get("v",0); p.poly(rr(262,72,738,688,34),None,4); p.poly(rr(310,120,690,640,10),SKY,8)
    for cx,cy,r in ((440,430,46),(495,400,60),(555,430,46)): p.ell(cx,cy,r,r*0.8,WHT,0)
    if v>=1:
        for k,(x,y) in enumerate(((310,120),(690,120),(310,640),(690,640))):
            r=30+9*math.sin(t*6+k); p.ell(x,y,r,r,None,9,RED)
    if v==2:
        u=ease((t-0.3)/0.9)
        for x,y,dx,dy in ((310,120,-1,-1),(690,120,1,-1),(310,640,-1,1),(690,640,1,1)):
            pts=[(x,y),(x+dx*38,y+dy*14),(x+dx*52,y+dy*46),(x+dx*96,y+dy*60),(x+dx*120,y+dy*92)]; k=max(2,int(1+u*4)); p.line(pts[:k],9,RED,1.4)
def roundwin(p,t,s):
    window(p,t,s,1); v=s.get("v",0)
    if v==1:
        for a in range(0,360,45):
            c,sn=math.cos(math.radians(a)),math.sin(math.radians(a)); o=10*math.sin(t*5); x,y=500+(262+o)*c,380+(370+o*0.4)*sn
            if 20<y<740: p.line([(x,y),(x+46*c,y+30*sn)],9,GREEN,0.8)
        check(p,800,330,100,ease((t-0.5)/0.3))
def contrail(p,t,s):
    v=s.get("v",0); L=430 if v==0 else (430*(1-0.85*ease((t-0.4)/1.2)) if v==1 else 430+110*ease((t-0.2)/1.0)); w=26 if v!=2 else 26+22*ease((t-0.4)/1.2)
    for y0 in (262,318):
        x1=640-(230 if v==1 else 0)*0; n=int(L/34)
        for k in range(n):
            x=x1-60-k*34; r=w*(0.75+0.012*k)*(1+0.08*math.sin(k*2.1+int(t*5)))*min(1,(n-k)/4+0.15); p.ell(x,y0+0.38*(x1-x)*0.9+0,r*1.25,r,WHT,0)
    X=lambda pts:[(640+x*0.95,290+y*0.95) for x,y in pts]
    p.poly(X([(-10,10),(-60,-70),(-28,-74),(50,0)]),RED,5); p.poly(X([(-20,62),(30,20),(230,-92),(292,-108),(300,-78),(250,-42),(60,58),(0,82)]),WHT,6)
    p.poly(X([(120,8),(60,-100),(88,-108),(190,-32)]),BLUE,5); p.poly(X([(130,20),(170,150),(200,146),(205,-14)]),BLUE,5)
def jet(p,t,s):
    p.poly(rr(470,250,800,510,110),LT); p.ell(780,380,48,122,DK); p.ell(780,380,16,40,WHT,4); p.poly([(480,290),(400,325),(400,435),(480,470)],DK); p.poly([(560,250),(700,250),(660,150),(590,150)],BLUE)
    for k in range(9):
        f=(t*0.8+k/9)%1; r=16+44*f; p.ell(390-330*f,380+(k%3-1)*46*(0.4+f),r,r*0.75,(255,255-int(40*(1-f)),255-int(90*(1-f))),0)
    for k,y in enumerate((300,380,460)):
        o=16*math.sin(t*6+k); arrow(p,330+o,y,190+o,y,RED,8)
def flake(p,t,s):
    u=ease(t/0.5); R=240*u; a0=0.12*math.sin(t*1.5)
    for k in range(6):
        a=a0+k*math.pi/3; c,sn=math.cos(a),math.sin(a); p.line([(500,380),(500+R*c,380+R*sn)],14,BLUE,1)
        for f,l in ((0.45,0.28),(0.72,0.2)):
            for da in (0.8,-0.8): p.line([(500+R*f*c,380+R*f*sn),(500+R*f*c+R*l*math.cos(a+da),380+R*f*sn+R*l*math.sin(a+da))],10,BLUE,0.8)
    for x,y,k in ((200,190,0),(810,220,1),(790,600,2),(215,580,3)): p.ell(x,y+12*math.sin(t*3+k),13,13,WHT,4)
def breath(p,t,s):
    p.ell(330,360,170,190,PEACH); p.poly([(165,300),(495,300),(470,180),(400,130),(260,130),(190,180)],RED); p.ell(330,120,34,34,WHT); p.poly(rr(155,280,505,330,20),WHT)
    p.ell(410,370,13,17,INK,0); p.ell(470,455,20,15,DK,4); p.poly(rr(190,535,480,610,34),BLUE); p.poly([(230,600),(300,600),(290,720),(225,720)],BLUE)
    for k in range(6):
        f=(t*0.55+k/6)%1; r=16+50*f; p.ell(520+350*f,450-70*f+14*math.sin(k*2),r,r*0.75,WHT,3,GREY)
def rows(p,t,s):
    v=s.get("v",0); a,b,m=s.get("nums",["12","14","13"]); u=ease((t-0.4)/0.4)
    for x,n in ((60,a),(670,b)): seatshape(p,x,0); p.poly(rr(x+75,300,x+235,410,20),WHT); p.text((x+155,355),n,72,INK)
    p.line([(40,692),(960,692)],6)
    if v==0: p.text((500,390),"?",int(190*(0.9+0.1*math.sin(t*5))),RED)
    else:
        p.text((500,370),m,120,GREY); cross(p,410,285,590,455,u)
def clover(p,t,s):
    a0=0.08*math.sin(t*3); p.line([(500,390),(520,540),(490,700)],16,GREEN)
    for k in range(4):
        a=a0+math.pi/4+k*math.pi/2; c,sn=math.cos(a),math.sin(a); nx,ny=-sn,c
        for d in (1,-1): p.ell(500+130*c+d*52*nx,350+130*sn+d*52*ny,72,72,GREEN)
        p.poly([(500,350),(500+150*c+100*nx,350+150*sn+100*ny),(500+190*c,350+190*sn),(500+150*c-100*nx,350+150*sn-100*ny)],GREEN,0)
        p.line([(500,350),(500+150*c,350+150*sn)],6,(30,84,62))
ILL.update({"sqwin":sqwin,"roundwin":roundwin,"contrail":contrail,"jet":jet,"flake":flake,"breath":breath,"rows":rows,"clover":clover})
def dog(p,t,s,ox=0,oy=0,z=1.0):
    o=ease(max(0,math.sin(t*9))); q=lambda pts:[(ox+x*z,oy+y*z) for x,y in pts]; e=lambda x,y,a,b,*k:p.ell(ox+x*z,oy+y*z,a*z,b*z,*k)
    p.poly(q([(330,470),(560,440),(610,700),(270,700)]),PEACH)
    p.poly(q([(560,410),(745,425),(735,455+45*o),(570,470+25*o)]),RED,5)
    e(450,330,165,155,PEACH); p.poly(q([(545,265),(720,300),(775,345),(765,400),(560,425)]),PEACH); e(760,330,32,26,INK,0)
    p.poly(q([(330,215),(395,200),(405,330),(365,450),(300,440),(280,330)]),(150,104,76)); e(500,275,17,21,INK,0)
    p.poly(q([(330,455),(560,440),(566,480),(334,497)]),RED,5)
    if s.get("v")==1: cross(p,800,480,930,610,ease((t-0.4)/0.5))
def barkplane(p,t,s):
    ground(p,t,s); p.text((560,150),"WOOF!",int(120*(0.94+0.06*math.sin(t*9))),RED)
    for k in range(3):
        a=34+34*k+6*math.sin(t*9); p.line([(530+a*1.5*math.cos(x),325-a*0.85*math.sin(x)) for x in np.linspace(0.6,2.54,10)],7,YEL)
def hydro(p,t,s):
    v=s.get("v",0); low=0.62*ease((t-0.3)/0.7) if v==1 else (0.62-0.5*(0.5-0.5*math.cos(t*5)) if v==2 else 0)
    p.line([(300,600),(300,690),(700,690),(700,600)],16,DK)
    for x,f,c in ((180,0.0,GREEN),(580,low,YEL)):
        p.poly(rr(x,170,x+240,610,40),WHT); y=230+350*f; p.poly(rr(x+16,y,x+224,594,24),c,0); p.poly(rr(x,170,x+240,610,40),None,7)
    for x in (300,700): p.text((x,570),"PRESSURE",34)
    p.text((300,115),"1",80); p.text((700,115),"2",80)
    if v==1: arrow(p,875,260,875,480,RED,12)
    if v==2:
        o=12*math.sin(t*9); p.ell(500,690,62,62,RED)
        for k in range(3):
            a=t*8+k*2.094; p.line([(500,690),(500+42*math.cos(a),690+42*math.sin(a))],9,WHT)
        arrow(p,445+o,520,545+o,520,RED,12)
def oneeng(p,t,s):
    p.line([(40,660),(960,660)],6)
    p.poly([(400,395),(400,425),(70,375),(70,360)],LT); p.poly([(600,395),(600,425),(930,375),(930,360)],LT); p.poly([(478,240),(522,240),(512,80),(488,80)],RED)
    for x in (500,): p.line([(x,520),(x,620)],10,DK); p.ell(x,630,18,28,INK,0)
    p.ell(500,380,145,150,WHT); p.poly([(415,335),(585,335),(565,290),(435,290)],DK)
    for x,on in ((255,1),(745,0)):
        p.line([(x,405),(x,425)],12); p.ell(x,485,75,75,LT); p.ell(x,485,54,54,DK,4)
        for k in range(4):
            a=(t*9 if on else 0.4)+k*math.pi/2; p.line([(x,485),(x+44*math.cos(a),485+44*math.sin(a))],7,WHT if on else GREY)
    p.text((255,615),"ON",56,GREEN); p.text((745,615),"OFF",56,RED)
ILL.update({"dog":dog,"barkplane":barkplane,"hydro":hydro,"oneeng":oneeng})
def nowin(p,t,s):
    v=s.get("v",0); xs=(70,410,750); sh=36*math.sin(t*3) if v==3 else 0
    p.poly([(20,60),(980,60),(980,690),(20,690)],WHT,0); p.line([(20,60),(980,60)],6); p.line([(20,690),(980,690)],6)
    for x in ((130,377,623,870) if v not in (0,5) else (130,870)):
        p.poly(rr(x-62,110,x+62,300,58),SKY); p.poly(rr(x-80,92,x+80,318,72),None,4)
        if v==2:
            for dx in (-80,80): p.ell(x+dx,205,11,11,RED,0)
    if v==3: p.poly(rr(30,664,970,690,8),YEL,5)
    o=0
    if v==4: o=-1
    for k,x in enumerate((65,380,695) if v not in (0,5) else (365,)):
        x+=sh+(o*(k-1)*40*ease((t-0.3)/0.6) if o else 0); q=0.86
        p.line([(x+40,600),(x+25,664)],8); p.line([(x+200,600),(x+215,664)],8)
        p.poly(rr(x,300,x+62,590,26),BLUE); p.poly(rr(x,565,x+235,618,22),BLUE)
    if v==0: p.text((500,205),"?",int(190*(0.94+0.06*math.sin(t*5))),RED)
    if v==3: arrow(p,430,500,300,500); arrow(p,570,500,700,500)
    if v==4:
        for a in (255,530): arrow(p,a+95,470,a+15,470); arrow(p,a+95,470,a+175,470)
    if v==5: cross(p,420,130,580,270,ease((t-0.4)/0.5))
def wtip(p,t,s):
    v=s.get("v",0); g=ease((t-0.2)/0.6) if v==4 else 1
    if v in (2,3): tip=[(700,430),(880,400),(880,425),(700,470)]
    p.poly([(60,470),(700,420),(790,395),(860,190),(905,190),(860,430),(720,478),(60,560)] if v not in (2,3) else [(60,470),(780,412),(800,440),(60,560)],LT)
    if v not in (2,3): p.poly([(790,395),(860,190),(905,190),(860,430)],RED)
    if v==0:
        a=8*math.sin(t*5); arrow(p,700,300+a,790,220+a,YEL,12)
    if v==1:
        p.poly(rr(330,130,520,360,18),GREEN); p.poly(rr(355,155,495,225,10),WHT,5); p.line([(520,200),(570,200),(570,320),(545,340)],10)
        arrow(p,240,150,240,330,GREEN,14); p.text((425,295),"FUEL",48,WHT)
    if v==2:
        for x in (260,430,600):
            o=12*math.sin(t*6+x); arrow(p,x,680+o,x+60,590+o,RED,9)
        pts=[(720+150*math.cos(a),425-150*math.sin(a)) for a in np.linspace(-1.1,1.9,16)]; k=max(2,int(16*ease((t-0.3)/0.9))); p.line(pts[:k],12,RED)
        if k==16: arrow(p,pts[-2][0],pts[-2][1],pts[-1][0]-10,pts[-1][1]+6,RED,12)
    if v in (3,4):
        z=1 if v==3 else 1-0.6*g; cx,cy=(835,330) if v==3 else (885,120)
        n=46; pts=[(cx+(14+a*9.5)*z*math.cos(a-t*7),cy+(14+a*9.5)*z*math.sin(a-t*7)) for a in np.linspace(0,14.5,n)]; p.line(pts,10 if v==3 else 7,RED if v==3 else GREY)
        if v==4: check(p,480,200,120,ease((t-0.7)/0.3))
def navl(p,t,s):
    v=s.get("v",0); L=s.get("v",0)
    p.poly(rr(30,40,970,720,50),(48,56,84))
    for k,(x,y) in enumerate(((110,120),(240,210),(400,110),(620,130),(790,100),(900,220),(90,610),(300,650),(690,640),(890,600))): p.ell(x,y,5+1.5*math.sin(t*4+k),5+1.5*math.sin(t*4+k),WHT,0)
    G=(70,190,130); RD=(226,74,58); pu=1+0.12*math.sin(t*7)
    def glow(x,y,c):
        for a in np.linspace(0,6.28,8,endpoint=False): p.line([(x+44*pu*math.cos(a),y+44*pu*math.sin(a)),(x+68*pu*math.cos(a),y+68*pu*math.sin(a))],7,c)
        p.ell(x,y,28,28,c,5)
    if v in (1,2):
        # seen from above, nose up: left wing = picture left
        p.poly([(455,330),(455,450),(150,540),(150,500)],LT); p.poly([(545,330),(545,450),(850,540),(850,500)],LT)
        p.poly([(470,600),(470,650),(370,690),(370,662)],LT,5); p.poly([(530,600),(530,650),(630,690),(630,662)],LT,5)
        p.poly([(500,130),(535,175),(545,240),(540,600),(515,690),(485,690),(460,600),(455,240),(465,175)],WHT); p.poly([(472,205),(528,205),(520,180),(480,180)],BLUE,4)
        glow(150,515,RD); glow(850,515,G)
        if v==1: arrow(p,700,330+12*math.sin(t*5),700,160+12*math.sin(t*5),YEL,14)
        else: p.text((190,400),"LEFT",60,WHT); p.text((800,400),"RIGHT",60,WHT)
    else:
        # nose-on view: the plane's left wing is on the picture's right
        p.poly([(400,410),(400,445),(130,375),(130,358)],LT); p.poly([(600,410),(600,445),(870,375),(870,358)],LT); p.poly([(480,270),(520,270),(511,130),(489,130)],RED)
        for x in (290,710): p.ell(x,465,50,50,LT); p.ell(x,465,33,33,DK,4)
        p.ell(500,400,120,130,WHT); p.poly([(425,365),(575,365),(558,322),(442,322)],DK)
        glow(130,362,G); glow(870,362,RD)
        if v==0: p.text((500,625),"?",120,YEL)
        if v==4: check(p,450,590,90,ease((t-0.4)/0.3))
def vent(p,t,s):
    v=s.get("v",0); k0=1 if v!=4 else 1-ease((t-0.4)/1.3)
    p.poly([(60,70),(940,70),(900,230),(100,230)],LT); p.line([(130,232),(870,232)],16,DK)
    for x in (300,500,700): p.ell(x,150,42,34,WHT,5); p.ell(x,150,16,13,DK,0)
    if k0>0.04:
        for k in range(18):
            f=(t*0.35+k/18)%1; x=170+((k*7)%18)*39; r=(26+52*f)*k0*(0.7 if v in (2,3) else 1); p.ell(x+16*math.sin(t*2+k),262+(300 if v in (0,1) else 170)*f,r*1.35,r,WHT,3,GREY)
    if v==1:
        u=ease((t-0.3)/0.4)
        if u>0.1:
            for x,y,r in ((400,630,62),(500,590,88),(605,630,66)): p.ell(x,y,r*u,r*0.85*u,SKY,6)
            p.poly(rr(345,625,665,695,34),SKY,0); p.line([(372,696),(640,696)],6)
    if v==2:
        p.ell(500,600,78,78,YEL)
        for a in np.linspace(0,6.28,10,endpoint=False): a+=t*0.6; p.line([(500+100*math.cos(a),600+100*math.sin(a)),(500+132*math.cos(a),600+132*math.sin(a))],9,YEL)
        for x in (230,770): 
            q=lambda c,r:[(c,600-2*r)]+[(c+r*math.cos(math.radians(a)),600+r*math.sin(math.radians(a))) for a in np.linspace(-60,240,20)]
            p.poly(q(x,44),WATER)
    if v==3:
        o=12*math.sin(t*6)
        for x in (320,680): arrow(p,x,300+o,x,430+o,BLUE,14); arrow(p,x,690-o,x,560-o,RED,14)
        p.text((500,365),"COLD",62,BLUE); p.text((500,630),"WARM",62,RED)
    if v==4: check(p,440,440,130,ease((t-1.2)/0.3))
ILL.update({"nowin":nowin,"wtip":wtip,"navl":navl,"vent":vent})
def layout(words,size):
    f=ImageFont.truetype(FB,size); sp=f.getlength(" "); lines=[[]]; w=0
    for i,(t,h) in enumerate(words):
        tw=f.getlength(t)
        if lines[-1] and w+sp+tw>920: lines.append([]); w=0
        x=w+(sp if lines[-1] else 0); lines[-1].append((i,t,h,x,tw)); w=x+tw
    lh=size*1.22; y0=1120; pos=[]; r=np.random.default_rng(len(words))
    for li,l in enumerate(lines):
        lw=l[-1][3]+l[-1][4]; x0=(W-lw)/2
        for i,t,h,x,tw in l: pos.append((i,t,h,x0+x,y0+li*lh+r.uniform(-2,2),tw))
    return f,pos,size
bf=ImageFont.truetype(FB,38)
def frame(si,t):
    global WORD
    s=scenes[si]; WORD=s["wd"]; g=s["t0"]+t; boil=int(g*5); im=BG.copy(); d=ImageDraw.Draw(im)
    d.text((W/2,235),spec["brand"],font=bf,fill=INK,anchor="mm"); tw=bf.getlength(spec["brand"])
    r=np.random.default_rng(boil); d.line([(W/2-tw/2+k*tw/6,267+r.normal(0,1.5)) for k in range(7)],fill=RED,width=6)
    p=Pen(boil*100+si); ILL[s["art"]](p,t,s)
    art=p.im.resize((BW,BH),Image.LANCZOS)
    pop=ease(t/0.22); fade=1-ease((t-(s["dur"]-OUT))/OUT)
    if fade<1: art.putalpha(art.getchannel("A").point(lambda v:int(v*fade)))
    im.alpha_composite(art,(40,int(330+40*(1-pop))))
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); f,pos,size=s["lay"]; r=np.random.default_rng(boil+si)
    for i,tx,h,x,yv,tw in pos:
        u=ease((t-IN-s["wt"][i])/0.12)
        if u>0 and h:
            n=r.normal(0,1.2,8); d.polygon([(x-12+n[0],yv+size*0.2+n[1]),(x-12+(tw+24)*u+n[2],yv+size*0.14+n[3]),(x-12+(tw+24)*u+n[4],yv+size*1.22+n[5]),(x-12+n[6],yv+size*1.28+n[7])],fill=YEL+(int(255*fade),))
    for i,tx,h,x,yv,tw in pos:
        u=ease((t-IN-s["wt"][i])/0.12)
        if u>0: d.text((x,yv+18*(1-u)),tx,font=f,fill=INK+(int(255*u*fade),))
    return Image.alpha_composite(im,ov).convert("RGB")
for s in scenes: s["lay"]=layout(s["words"],s.get("size",92))
CN=6  # cover card held for the first CN frames; composed inside the centre square so profile grids crop it cleanly
def cover():
    s=scenes[0]; im=BG.copy(); d=ImageDraw.Draw(im)
    d.text((W/2,462),spec["brand"],font=bf,fill=INK,anchor="mm"); tw=bf.getlength(spec["brand"])
    d.line([(W/2-tw/2+k*tw/6,493) for k in range(7)],fill=RED,width=6)
    p=Pen(7); ILL[s["art"]](p,s["dur"]-OUT-0.05,s)
    aw=700; ah=int(BH*aw/BW); art=p.im.resize((aw,ah),Image.LANCZOS); im.alpha_composite(art,((W-aw)//2,505))
    d=ImageDraw.Draw(im); f,pos,size=s["lay"]
    for i,tx,h,x,yv,tw in pos:
        if h: d.polygon([(x-12,yv-55+size*0.2),(x+tw+12,yv-55+size*0.14),(x+tw+12,yv-55+size*1.22),(x-12,yv-55+size*1.28)],fill=YEL)
    for i,tx,h,x,yv,tw in pos: d.text((x,yv-55),tx,font=f,fill=INK)
    return im.convert("RGB")
COVER=cover()
if os.environ.get("COVERPNG"): COVER.save(os.environ["COVERPNG"])
if os.environ.get("COVERONLY"): sys.exit()
CD=CN/FPS
for s in scenes: s["t0"]+=CD
TOTAL+=CD
if preview:
    for si in range(len(scenes)): frame(si,scenes[si]["dur"]-OUT-0.05).resize((360,640)).save(f"p{si}.png")
    ims=[Image.open(f"p{i}.png") for i in range(len(scenes))]; n=len(ims); C=8; sh=Image.new("RGB",(360*C,640*((n+C-1)//C)),"white")
    for i,m in enumerate(ims): sh.paste(m,(360*(i%C),640*(i//C)))
    sh.save("sheet.png"); print("total",TOTAL); sys.exit()
files=[]
for si,s in enumerate(scenes):
    tmp=f"s{si}.tmp.mp4"; fin=f"s{si}.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p",tmp],stdin=subprocess.PIPE)
    if si==0:
        for k in range(CN): p.stdin.write(COVER.tobytes())
    for k in range(round(s["dur"]*FPS)): p.stdin.write(frame(si,k/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0; os.rename(tmp,fin); files.append(fin)
open("list.txt","w").write("".join(f"file '{f}'\n" for f in files))
# music: light plucky loop, 100 bpm
SR=44100; N=int(TOTAL*SR); t=np.arange(N)/SR; L=np.zeros(N); R=np.zeros(N); beat=60/spec.get("bpm",100); KEY=2**(spec.get("key",0)/12)
def note(st,fq,amp,dec,pan=0.5,h=0.3):
    i0=int(st*SR)
    if i0>=N: return
    tt=np.arange(min(N-i0,int(SR*1.5)))/SR; v=amp*np.exp(-tt*dec)*(np.sin(2*np.pi*fq*tt)+h*np.sin(2*np.pi*fq*4*tt)*np.exp(-tt*12))*np.clip(tt*400,0,1)
    L[i0:i0+len(v)]+=v*(1-pan); R[i0:i0+len(v)]+=v*pan
ch=[[261.63,329.63,392,523.25],[220,261.63,329.63,440],[174.61,220,261.63,349.23],[196,246.94,293.66,392]]; pat=[0,2,1,3,2,1,3,2]
nz=np.random.default_rng(1)
for b in range(int(TOTAL/beat)+1):
    c=ch[(b//4)%4]; st=b*beat
    if b%2==0: note(st,c[0]/2*KEY,0.5,3.5,0.5,0.1)
    for e in range(2):
        k=pat[(b*2+e)%8]; note(st+e*beat/2,c[k]*2*KEY,0.22,7,0.3+0.4*((b*2+e)%2))
    i0=int((st+beat/2)*SR); n=int(0.05*SR)
    if i0+n<N: sh=nz.normal(0,0.05,n)*np.exp(-np.arange(n)/SR*60); L[i0:i0+n]+=sh; R[i0:i0+n]+=sh
fd=np.clip(t/0.4,0,1)*np.clip((TOTAL-t)/1.8,0,1); st=np.stack([L,R],1)*fd[:,None]; st=st/np.abs(st).max()*0.6
if VO:
    v=np.zeros(N)
    for s in scenes:
        i0=int((s["t0"]+IN)*SR); a=s["vo"][:N-i0]; v[i0:i0+len(a)]+=a
    v=v/np.abs(v).max()*0.9; st=np.stack([v,v],1)
with wave.open("m.wav","wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
subprocess.check_call(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","list.txt","-c","copy","v.mp4"])
subprocess.check_call(["ffmpeg","-y","-loglevel","error","-i","v.mp4","-i","m.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",out])
print("done",TOTAL)
