# Face emotions + talking lips + hair fix on top of the pose-swap method.
# Needs 1000173508.png (4 poses) and 1000173502.png (face sheet).
import cv2,numpy as np
U='/mnt/user-data/uploads/'; W,H=400,1024; Z=3; CY=(20,520)   # work scale, upper-body crop
S=cv2.imread(U+'1000173508.png')
P=np.hstack([np.full((H,200,3),255,np.uint8),S,np.full((H,200,3),255,np.uint8)])
F=[P[:,c:c+W].copy() for c in (200,586,975,1368)]
T=F[0][780:1010,110:290]
for k in (1,2,3):
    r=cv2.matchTemplate(F[k][750:,60:340],T,cv2.TM_SQDIFF);_,_,(x,y),_=cv2.minMaxLoc(r)
    F[k]=cv2.warpAffine(F[k],np.float32([[1,0,50-x],[0,1,30-y]]),(W,H),borderValue=(255,255,255))
K=lambda n:np.ones((n,n),np.uint8)
def limb(f):
    v=cv2.cvtColor(f,cv2.COLOR_BGR2HSV);h,sat,val=[v[...,i].astype(int) for i in range(3)]
    m=(((f[...,2]>190)&(h<=22)&(sat>35)&(val>170))|(((h>=150)|(h<=5))&(sat>60)&(val>150))).astype(np.uint8)
    m[:125]=0;m[600:]=0;m[:,175:]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(3))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    m=np.isin(l,[i for i in range(1,n) if st[i,4]>250]).astype(np.uint8)
    box=((f.min(2)<247)&(val>115)).astype(np.uint8);box[:120]=0;box[236:]=0;box[:,:5]=0;box[:,100:]=0
    n,l,st,_=cv2.connectedComponentsWithStats(box)
    for i in range(1,n):
        if st[i,4]>600: m|=(l==i).astype(np.uint8)
    c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(m,c,-1,1,-1)
    return cv2.morphologyEx(m,cv2.MORPH_CLOSE,K(9))
# layers: everything is pose 1; fill only where the old arm hung, then put the new arm on top (tight cut)
L=[limb(f) for f in F]
def soft(m,s=.8): return cv2.GaussianBlur(m.astype(np.float32),(3,3),s)[...,None]
def over(a,b,al): return a*(1-al)+b*al
def old(k):
    m=cv2.dilate(L[0],K(11));u=cv2.morphologyEx(L[0]|L[k],cv2.MORPH_CLOSE,K(31));u[:300]=0
    return m|u
def base(k): return over(F[0].astype(np.float32),F[k],soft(old(k)))
def nohalo(al,src,dst): return al*(1-((src.min(2)>225)&(dst.max(2)<150)).astype(np.float32)[...,None])
def swap(k):
    b=base(k); return over(b,F[k],nohalo(soft(cv2.dilate(L[k],K(5))),F[k],b)).astype(np.uint8)
B,O,G=[swap(k) for k in (1,2,3)]
ink=cv2.dilate(L[2],K(3));ink[:120]=0;ink[232:]=0;ink[:,:5]=0;ink[:,97:]=0
n,l,st,_=cv2.connectedComponentsWithStats(ink)
HM=(l==1+np.argmax(st[1:,4])).astype(np.float32)
ARM=cv2.dilate(L[2],K(5)).astype(np.float32);ARM[:212]=0;cut=HM.copy();cut[222:]=0;ARM[cut>0]=0
def wave(a):
    M=cv2.getRotationMatrix2D((68,229),a,1)
    b=base(2); out=over(b,F[2],nohalo(soft(ARM),F[2],b))
    al=soft(cv2.warpAffine(HM,M,(W,H)))
    h=cv2.warpAffine(F[2],M,(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    return over(out,h,nohalo(al,h,out)).astype(np.uint8)
A=F[0]
# ---------- face ----------
SH=cv2.imread(U+'1000173502.png',cv2.IMREAD_UNCHANGED)
def part(x,y,w,h): return SH[y:y+h,x:x+w].copy()
MOUTH={'open':part(36,586,178,115),'mid':part(304,586,164,114),'o':part(537,602,59,95),
       'frown':part(700,624,124,48),'smile':part(52,746,165,54)}
MW={'open':25,'mid':19,'o':11,'frown':19,'smile':27}
HEYE=[part(605,422,178,69),part(862,426,179,65)]
BLUSH=[part(655,788,192,139),part(878,787,180,132)]
TEAR=part(1107,775,57,123)
def paste(img,p,cx,cy,w,op=1.0):
    s=w*Z/p.shape[1]
    q=cv2.resize(p,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    h,ww=q.shape[:2];x,y=int(round(cx*Z-ww/2)),int(round((cy-CY[0])*Z-h/2))
    a=q[...,3:]/255.*op; R=img[y:y+h,x:x+ww]
    img[y:y+h,x:x+ww]=(R*(1-a)+q[...,:3]*a).astype(np.uint8)
def erase(img,shapes):
    m=np.zeros(img.shape[:2],np.uint8)
    for x,y,ax,ay in shapes: cv2.ellipse(m,(x*Z,(y-CY[0])*Z),(ax*Z,ay*Z),0,0,360,255,-1)
    fill=cv2.inpaint(img,m,4*Z,cv2.INPAINT_TELEA)
    a=cv2.GaussianBlur(m,(7,7),2)[...,None]/255.
    return (img*(1-a)+fill*a).astype(np.uint8)
yy,xx=np.mgrid[0:(CY[1]-CY[0])*Z,0:W*Z].astype(np.float32)
def skinfill(img,shapes):   # flat cel-shade skin over the open eye
    p=img[(124-CY[0])*Z:(132-CY[0])*Z,196*Z:202*Z].reshape(-1,3)
    skin=np.median(p,0)
    m=np.zeros(img.shape[:2],np.uint8)
    for x,y,ax,ay in shapes: cv2.ellipse(m,(x*Z,(y-CY[0])*Z),(ax*Z,ay*Z),0,0,360,255,-1)
    X,Y=xx/Z,yy/Z+CY[0]
    m[((X<195)&(Y<115-(X-150)*.89))|((X>249)&(Y<101))]=0   # keep the hair strands
    a=cv2.GaussianBlur(m,(0,0),Z)[...,None]/255.
    return (img*(1-a)+skin*a).astype(np.uint8)
def brows(img,inner,lift):   # pixels move up: inner brow ends by `inner`, whole brow by `lift`
    dy=np.zeros_like(xx)
    for ix,ox in ((198,186),(224,237)):
        g=lambda cx,sx: np.exp(-(((xx-cx*Z)/(sx*Z))**2+((yy-(83-CY[0])*Z)/(5.5*Z))**2))
        dy+=inner*Z*g(ix,8)+lift*Z*g((ix+ox)/2,13)
    return cv2.remap(img,xx,yy+dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def face(body,emo='neutral',k=1.0,mouth=None,blink=0):
    img=cv2.resize(body[CY[0]:CY[1]],None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC)
    inner,lift={'neutral':(0,0),'happy':(0,2),'happy_closed':(0,2),'sad':(6,-.5),'surprised':(1.5,6),'angry':(-6.5,-1)}[emo]
    m=mouth if mouth is not None else {'neutral':None,'happy':'open','happy_closed':'open','sad':'frown','surprised':'o','angry':'frown'}[emo]
    closed=blink or emo=='happy_closed'
    if m: img=erase(img,[(206,150,17,10)])
    if closed: img=skinfill(img,[(179,106,19,15),(236,107,19,15)])
    img=brows(img,inner*k,lift*k)
    if m: paste(img,MOUTH[m],206,149 if m!='o' else 150,MW[m]*(1.25 if emo=='surprised' else 1))
    if closed:
        for p,x in zip(HEYE,(178,237)):
            paste(img,p if not blink else cv2.flip(p,0),x,108 if not blink else 111,33)
    if emo in ('happy','happy_closed'):
        for p,x in zip(BLUSH,(174,241)): paste(img,p,x,128,27,.45*k)
    if emo=='angry' and k>.9:
        for x,sg in ((207,1),(215,-1)): cv2.line(img,((x-sg)*Z,(81-CY[0])*Z),((x+sg)*Z,(89-CY[0])*Z),(80,100,170),Z,cv2.LINE_AA)
    if emo=='sad' and k>.9: paste(img,TEAR,168,127,6,.9)
    return img
