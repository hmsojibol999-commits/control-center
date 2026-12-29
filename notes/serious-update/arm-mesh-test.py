# Arm mesh-bend test: 4s wave clip. Needs 1000173503.png and 1000173504.png in U.
import subprocess,numpy as np,cv2
from PIL import Image
from scipy import ndimage
U='/mnt/user-data/uploads/'
OUT='/mnt/user-data/outputs/arm-wave-test.mp4'
def load(f):
    a=np.array(Image.open(U+f).convert('RGBA'))
    if a[0,0,3]>20: a[...,3]=np.where(a[...,:3].min(2)>244,0,255)
    return a
S=load('1000173504.png')
def part(a,box):
    x0,y0,x1,y1=box;c=a[y0:y1,x0:x1].copy()
    l,n=ndimage.label(c[...,3]>20)
    big=1+np.argmax(ndimage.sum(l>0,l,range(1,n+1)))
    c[...,3]*=ndimage.binary_dilation(l==big,iterations=2)
    return c
body=part(S,(50,4,691,1328));sleeve=part(S,(23,114,185,446))
fore=part(S,(19,470,121,699));hand=part(S,(21,731,105,895))
def put(dst,src,x,y):
    h,w=src.shape[:2];H,W=dst.shape[:2]
    X0,Y0=max(x,0),max(y,0);X1,Y1=min(x+w,W),min(y+h,H)
    if X1<=X0 or Y1<=Y0: return
    s=src[Y0-y:Y1-y,X0-x:X1-x].astype(float)/255;d=dst[Y0:Y1,X0:X1].astype(float)/255
    sa=s[...,3:];da=d[...,3:];oa=sa+da*(1-sa)
    rgb=(s[...,:3]*sa+d[...,:3]*da*(1-sa))/np.maximum(oa,1e-6)
    dst[Y0:Y1,X0:X1]=(np.dstack([rgb,oa])*255).astype(np.uint8)
# open palm for waving, cut above the pink cuff
w=load('1000173503.png')[10:345,470:710].copy()
r,g,b=[w[...,i].astype(int) for i in range(3)]
pink=(r>180)&(g<150)&(b>110)&(b>g)
ys=np.arange(w.shape[0])[:,None]
w[...,3]*=~((pink&(ys>230))|(ys>285))
w=part(w,(0,0,240,335))
def fade(a,rows,top=True):
    ys=np.nonzero(a[...,3].max(1)>20)[0];y=np.arange(a.shape[0])
    k=np.clip(((y-ys[0]) if top else (ys[-1]-y))/rows,0,1)
    a[...,3]=(a[...,3]*k[:,None]).astype(np.uint8);return a
hand=fade(hand,24);w=fade(w,30,False)
W,H,OX,OY=880,1120,180,110
A=np.array([47,-5.])+[OX,OY]
S0=np.array([215,140.])+A;E0=np.array([163,345.])+A;Wr=np.array([135,594.])+A
def layer(src,x,y):
    c=np.zeros((H,W,4),np.uint8);put(c,src,int(x),int(y));return c
fl=layer(fore,112+A[0],380+A[1]);sl=layer(sleeve,100+A[0],100+A[1])
def pm(a):
    f=a.astype(np.float32)/255;f[...,:3]*=f[...,3:];return f
def over(d,s): return s+d*(1-s[...,3:])
def rot(t):
    t=np.radians(t);return np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
u=(Wr-S0)/np.linalg.norm(Wr-S0)
def deform(P,t1,t2):
    s=np.clip(((P-E0)@u+85)/170,0,1);s=s*s*(3-2*s)
    th=np.radians(t1+(t2-t1)*s);d=P-E0;E=S0+rot(t1)@(E0-S0)
    return E+np.stack([np.cos(th)*d[:,0]-np.sin(th)*d[:,1],np.sin(th)*d[:,0]+np.cos(th)*d[:,1]],1)
def warp(img,t1,t2,step=14):
    src=pm(img);ys,xs=np.nonzero(img[...,3]);out=np.zeros_like(src)
    gx=np.arange(xs.min()-step,xs.max()+2*step,step);gy=np.arange(ys.min()-step,ys.max()+2*step,step)
    P=np.array([[x,y] for y in gy for x in gx],float);Q=deform(P,t1,t2);n=len(gx)
    for j in range(len(gy)-1):
        for i in range(n-1):
            k=j*n+i
            for tri in ((k,k+1,k+n),(k+1,k+n+1,k+n)):
                a=P[list(tri)].astype(np.float32);b=Q[list(tri)].astype(np.float32)
                x0,y0=np.floor(b.min(0)).astype(int)-1;x1,y1=np.ceil(b.max(0)).astype(int)+1
                x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,W),min(y1,H)
                if x1<=x0 or y1<=y0: continue
                M=cv2.getAffineTransform(a,(b-[x0,y0]).astype(np.float32))
                p=cv2.warpAffine(src,M,(x1-x0,y1-y0))
                m=np.zeros((y1-y0,x1-x0),np.uint8)
                cv2.fillConvexPoly(m,np.round((b-[x0,y0])*16).astype(np.int32),1,8,4)
                roi=out[y0:y1,x0:x1];roi[m>0]=p[m>0]
    return out
def sprite(img,pivot,at,ang,scale=1):
    c,s=np.cos(np.radians(ang))*scale,np.sin(np.radians(ang))*scale
    R=np.array([[c,-s],[s,c]]);M=np.hstack([R,(at-R@pivot)[:,None]])
    return cv2.warpAffine(pm(img),M.astype(np.float32),(W,H))
rest_piv=np.array([135,594.])-[97,578]
palm_piv=np.array([112,255.])
base=np.full((H,W,4),1,np.float32);base[...,:3]=np.array([253,236,226])/255
bl=layer(body,50+OX,4+OY)
stat=over(over(pm(fl),sprite(hand,rest_piv,Wr,0)),pm(sl))
cx=360+OX
mir=cv2.warpAffine(stat,np.float32([[-1,0,2*cx],[0,1,0]]),(W,H))
base=over(over(base,mir),pm(bl))
def ease(a,b,t):
    t=np.clip(t,0,1);return a+(b-a)*t*t*t*(t*(t*6-15)+10)
def key(t,K):
    if t<=K[0][0]: return K[0][1]
    for (a,va),(b,vb) in zip(K,K[1:]):
        if t<=b: return ease(va,vb,(t-a)/(b-a))
    return K[-1][1]
K1=[(0,0),(.35,0),(.55,-5),(1.25,54),(1.45,48),(2.9,48),(3.65,-4),(3.95,0)]
K2=[(0,0),(.35,0),(.6,-8),(1.38,166),(1.62,156),(2.95,156),(3.75,-5),(4,0)]
def wave(t): return np.sin(2*np.pi*1.7*(t-1.4))*key(t,[(1.3,0),(1.65,1),(2.6,1),(2.95,0)]) if t>1.3 else 0
def frame(t):
    t1=key(t,K1)+.6*np.sin(t*2.6)+3*wave(t);t2=key(t,K2)+15*wave(t)
    f=over(base,warp(fl,t1,t2))
    wr=deform(Wr[None],t1,t2)[0]
    if t2>80: h=sprite(w,palm_piv,wr,(t2+9)-194+16*wave(t-.11),.64)
    else: h=sprite(hand,rest_piv,wr,t2)
    f=over(over(f,h),warp(sl,t1,t2))
    return (np.clip(f[...,:3],0,1)*255).astype(np.uint8)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',OUT],stdin=subprocess.PIPE)
for i in range(120): p.stdin.write(frame(i/30).tobytes())
p.stdin.close();p.wait()
