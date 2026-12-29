# Paper-doll rig v5: static pose + movement test. Run in a folder with in/10001734xx.png,
# 1000173500/502/503/504/505/506.png.  usage: python3 rig-girl-v5.py still | video
import sys, os, math, subprocess
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage

def sheet(n): return Image.open('in/1000173%d.png'%n).convert('RGBA')
B,C,D,S4,S5,S6=[sheet(n) for n in (500,502,503,504,505,506)]

def solids(img,minpx=1500):                       # separate parts of a sheet, reading order
    a=np.array(img); l,_=ndimage.label(a[...,3]>120); out=[]
    for i,s in enumerate(ndimage.find_objects(l),1):
        if (l[s]==i).sum()>minpx: out.append((i,s))
    out.sort(key=lambda b:(b[1][0].start//150,b[1][1].start))
    res=[]
    for i,(y,x) in out:
        x0,y0,x1,y1=max(x.start-2,0),max(y.start-2,0),x.stop+2,y.stop+2
        c=a[y0:y1,x0:x1].copy(); keep=ndimage.binary_dilation(l[y0:y1,x0:x1]==i,iterations=2)
        c[...,3]=np.where(keep,c[...,3],0); res.append((Image.fromarray(c),(x0,y0)))
    return res
body,hair,mouths=solids(S4),solids(S5),solids(S6)
def soft_top(part,a=8,b=26):                    # fade the cut edge at the wrist
    im,o=part; v=np.array(im).astype(float); r=np.clip((np.arange(v.shape[0])-a)/(b-a),0,1); v[...,3]*=r[:,None]
    return (Image.fromarray(v.astype(np.uint8)),o)
body[7]=soft_top(body[7])
def crop(img,box,main=True):
    a=np.array(img.crop(box))
    if main:
        l,_=ndimage.label(a[...,3]>40); k=np.bincount(l.ravel())[1:].argmax()+1
        a[...,3]=np.where(ndimage.binary_dilation(l==k,iterations=2),a[...,3],0)
    return (Image.fromarray(a),(box[0],box[1]))

CX=362; X0,Y0,W,H=-240,-400,1204,2300
def put(can,part,pivot,world,s=1.0,ang=0.0,sy=None):
    """pivot = point in SHEET coordinates that lands on world (character coords); ang = degrees, screen CCW"""
    im,(ox,oy)=part; sx=s; sy=s if sy is None else sy
    px,py=pivot[0]-ox,pivot[1]-oy; t=math.radians(ang); c,sn=math.cos(t),math.sin(t)
    M=np.array([[c,sn],[-sn,c]])@np.diag([sx,sy]); w=np.array([world[0]-X0,world[1]-Y0])
    pts=np.array([M@(np.array(q)-[px,py])+w for q in ((0,0),(im.width,0),(0,im.height),(im.width,im.height))])
    lo=np.floor(pts.min(0)).astype(int); hi=np.ceil(pts.max(0)).astype(int)
    Mi=np.linalg.inv(M); off=Mi@(lo-w)+[px,py]
    out=im.convert('RGBa').transform((int(hi[0]-lo[0]),int(hi[1]-lo[1])),Image.AFFINE,
        (Mi[0,0],Mi[0,1],off[0],Mi[1,0],Mi[1,1],off[1]),resample=Image.BICUBIC).convert('RGBA')
    dx,dy=int(lo[0]),int(lo[1])
    can.alpha_composite(out,(max(dx,0),max(dy,0)),(max(-dx,0),max(-dy,0)))
def rot(v,ang):
    t=math.radians(ang); return (v[0]*math.cos(t)+v[1]*math.sin(t), -v[0]*math.sin(t)+v[1]*math.cos(t))
def add(a,b): return (a[0]+b[0],a[1]+b[1])

def arm(sh,el,wr,breath):        # viewer-left arm: shoulder, elbow, wrist angles (relative)
    can=Image.new('RGBA',(W,H))
    S=(258,142+breath)
    E=add(S,rot((80-125,405-150),sh)); a2=sh+el
    Wp=add(E,rot((42-83,682-495),a2))
    put(can,body[3],(83,495),E,ang=a2)          # forearm under sleeve
    put(can,body[7],(60,748),Wp,ang=a2+wr)      # hand covers the wrist edge
    put(can,body[0],(125,150),S,ang=sh)         # sleeve on top
    return can
def mirror(layer): return layer.transpose(Image.FLIP_LEFT_RIGHT).transform((W,H),Image.AFFINE,(1,0,-(2*(CX-X0)-W),0,1,0))

hd=crop(B,(20,30,295,395),False); jaw=Image.new('L',hd[0].size,0)
ImageDraw.Draw(jaw).polygon([(x-20,y-30) for x,y in ((20,30),(295,30),(295,255),(242,258),(222,287),(200,301),(159,319),(118,301),(96,287),(76,258),(20,255))],fill=255)
h0=hd[0].copy(); h0.putalpha(Image.fromarray(np.minimum(np.array(h0.getchannel('A')),np.array(jaw)))); head=(h0,hd[1])
eyeW=[crop(C,(315,80,565,262)),crop(C,(710,80,962,262))]; iris=crop(B,(722,775,784,843))
shut=[crop(C,(605,422,782,492),False),crop(C,(864,422,1042,492),False)]
brows=[crop(C,(1044,56,1232,112)),crop(C,(1335,54,1522,108))]
nose=crop(C,(105,145,198,262)); earring=crop(D,(1325,108,1398,180))
bl=crop(C,(660,795,845,918),False); t=Image.new('RGBA',bl[0].size,(255,112,125,0))
t.putalpha(bl[0].getchannel('A').point(lambda v:int(v*.32))); blush=(t,bl[1])
def mid(p): return (p[1][0]+p[0].width/2,p[1][1]+p[0].height/2)
HS=1.25
def hp(x,y,dy=0): return (CX+HS*(x-159), 30+HS*(y-319)+dy)     # head coords -> character coords

def frame(sr=0,er=0,wr=0,sl=0,el=0,wl=0,mouth=None,blink=False,look=0,brow=0,breath=0,tilt=0,sway=0):
    can=Image.new('RGBA',(W,H),(253,236,226,255))
    piv=hp(159,319,breath)
    def H_(part,src,x,y,s,extra=0):               # a head item follows the head tilt
        p=hp(x,y,breath); q=add(piv,rot((p[0]-piv[0],p[1]-piv[1]),tilt)); put(can,part,src,q,s*HS,tilt+extra)
    b=hair[0]; H_(b,(b[1][0]+212,b[1][1]+20),162,14,0.92,sway*.5)
    for k,side in ((11,-75),(12,75)):
        f=body[k]; put(can,f,(808 if k==11 else 958,1362),(CX+side,1668))
    for k,side in ((5,-75),(6,75)):
        l=body[k]; put(can,l,(800 if k==5 else 960,1008),(CX+side,1690))
    put(can,body[1],(362,700),(362,700+breath*.6))
    dp=hair[8]; put(can,dp,(dp[1][0]+30,dp[1][1]+55),(232,122+breath),s=0.50,sy=1.0)
    L=arm(sl,el,wl,breath); R=mirror(arm(sr,er,wr,breath)); raised=sr<-20 or er<-60
    can.alpha_composite(L)
    if not raised: can.alpha_composite(R)
    H_(head,(159,319),159,319,1.0)
    for i,(x,sx) in enumerate(((115,455),(205,818))):
        if blink: H_(shut[i],mid(shut[i]),x,212,0.255)
        else:
            H_(eyeW[i],(sx,185),x,210,0.255); H_(iris,(752,809),x+look,213,0.53)
    for br,x in zip(brows,(113,207)): H_(br,mid(br),x,176-brow,0.27)
    H_(nose,(151,205),159,235,0.19)
    if mouth is None:
        H_(mouths[0],mid(mouths[0]),159,266,0.22)
    else:
        m=mouths[mouth]; H_(m,(mid(m)[0],m[1][1]+12),159,258,0.21)
    for x in (103,217): H_(blush,(752,857),x,244,0.22)
    for hi,x,src in ((1,162,(201,18)),(2,166,(74,18))):
        f=hair[hi]; H_(f,(f[1][0]+src[0],f[1][1]+src[1]),x,30,1.0,sway*(1 if hi==1 else -1)*.6)
    H_(earring,(1361,144),68,254,0.22)
    if raised: can.alpha_composite(R)
    return can.convert('RGB')

def ease(t,a,b):
    u=min(max((t-a)/(b-a),0),1); return u*u*(3-2*u)
def at(t):
    up=ease(t,1.0,1.5)-ease(t,3.0,3.5)               # wave with one arm
    talk=ease(t,3.5,3.9)-ease(t,5.4,5.8)             # explaining gesture with the other
    wv=math.sin((t-1.5)*2*math.pi*2.0)*up
    seq=[9,2,3,1,5,6,2,8,4,3,1,9,5,2,0]
    m=None
    if 3.6<=t<5.4: m=seq[int((t-3.6)/0.12)%len(seq)]
    elif 1.2<=t<3.2: m=9
    return dict(sr=-32*up, er=-112*up-14*wv, wr=-14*wv, sl=-10*talk, el=-62*talk, wl=-18*talk,
        mouth=m, blink=any(b<=t<b+0.12 for b in (0.5,2.6,4.6)), look=3*ease(t,.1,.3)*(1-ease(t,.8,1.0)),
        brow=5*(ease(t,1.1,1.3)-ease(t,2.9,3.2)), breath=3*math.sin(t*2*math.pi/3.2),
        tilt=-3*up+2*talk*math.sin(t*5), sway=1.4*math.sin(t*2*math.pi/2.1))

os.makedirs('out',exist_ok=True)
if sys.argv[1]=='still':
    frame().resize((602,1150),Image.LANCZOS).save('out/v5-still.png')
    s=Image.new('RGB',(1806,1150),'white')
    for i,t in enumerate((2.0,2.65,4.4)): s.paste(frame(**at(t)).resize((602,1150),Image.LANCZOS),(i*602,0))
    s.save('out/v5-poses.png')
else:
    os.makedirs('fr',exist_ok=True)
    for n in range(144):
        frame(**at(n/24)).resize((602,1150),Image.LANCZOS).save('fr/%03d.png'%n)
    subprocess.run('ffmpeg -y -loglevel error -framerate 24 -i fr/%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 out/v5-move.mp4',shell=True,check=True)
