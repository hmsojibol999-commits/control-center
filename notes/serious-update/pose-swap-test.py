# Pose-swap wave clip from 1000173508.png (4 full-body poses in a row).
import cv2,numpy as np,subprocess
S=cv2.imread('/mnt/user-data/uploads/1000173508.png')
white=lambda h,w:np.full((h,w,3),255,np.uint8)
C=[200,586,975,1368];W,H=400,1024
P=np.hstack([white(H,200),S,white(H,200)])
F=[P[:,C[0]:C[0]+W].copy()]
T=F[0][780:1010,110:290]
# align each pose to pose 1 by the legs
for c in C[1:]:
    im=P[:,c:c+W].copy();r=cv2.matchTemplate(im[750:,60:340],T,cv2.TM_SQDIFF)
    _,_,(x,y),_=cv2.minMaxLoc(r);dx,dy=x+60-110,y+750-780
    F.append(cv2.warpAffine(im,np.float32([[1,0,-dx],[0,1,-dy]]),(W,H),borderValue=(255,255,255)))
# keep pose 1 everywhere except the moving arm (and the open mouth)
def blend(k,m):
    m=cv2.GaussianBlur(m,(15,15),4)[...,None]
    return (F[0]*(1-m)+F[k]*m).astype(np.uint8)
def mask(top,right):
    m=np.zeros((H,W),np.float32);m[top:600,:right]=1;m[300:440,:185]=1;return m
A=F[0];B=blend(1,mask(125,165));G=blend(3,mask(155,140))
m=mask(125,165);m[138:160,180:222]=1;O=blend(2,m)
# hair/background always stays from pose 1, so hair does not travel with the hand
def plain(f):
    v=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)
    hair=(v[...,2]<135)&((v[...,0]<22)|(v[...,0]>160))&(f[...,2]<135)
    k=np.ones((5,5),np.uint8)
    hair=cv2.morphologyEx(cv2.morphologyEx(hair.astype(np.uint8),cv2.MORPH_CLOSE,k),cv2.MORPH_OPEN,k)>0
    return hair|(f.min(2)>244)
def keep_hair(out,k):
    same=(plain(F[0])&plain(F[k])).astype(np.float32);same[345:]=0
    same=cv2.GaussianBlur(same,(3,3),.7)[...,None]
    return (out*(1-same)+F[0]*same).astype(np.uint8)
B=keep_hair(B,1);O=keep_hair(O,2);G=keep_hair(G,3)
# clip 4: swap only arm pixels, all other hair stays from pose 1 (replaces blend/keep_hair above)
def limb(f):
    v=cv2.cvtColor(f,cv2.COLOR_BGR2HSV);h,sat,val=[v[...,i].astype(int) for i in range(3)]
    m=(((f[...,2]>190)&(h<=22)&(sat>35)&(val>170))|(((h>=150)|(h<=5))&(sat>60)&(val>150))).astype(np.uint8)
    m[:125]=0;m[600:]=0;m[:,175:]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    m=np.isin(l,[i for i in range(1,n) if st[i,4]>250]).astype(np.uint8)
    box=((f.min(2)<247)&(val>115)).astype(np.uint8);box[:120]=0;box[236:]=0;box[:,:5]=0;box[:,100:]=0
    n,l,st,_=cv2.connectedComponentsWithStats(box)
    for i in range(1,n):
        if st[i,4]>600: m|=(l==i).astype(np.uint8)
    c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(m,c,-1,1,-1)
    return cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
def only_arm(k):
    m=cv2.dilate(limb(F[0])|limb(F[k]),np.ones((9,9),np.uint8)).astype(np.float32)
    m=cv2.GaussianBlur(m,(5,5),1.2)[...,None]
    return (F[0]*(1-m)+F[k]*m).astype(np.uint8)
B,G,O=only_arm(1),only_arm(3),only_arm(2)
O[138:160,180:222]=F[2][138:160,180:222]
ink=cv2.dilate((limb(O)>0).astype(np.uint8),np.ones((3,3),np.uint8));ink[:120]=0;ink[232:]=0;ink[:,:5]=0;ink[:,97:]=0
n,l,st,_=cv2.connectedComponentsWithStats(ink)
HM=cv2.dilate((l==1+np.argmax(st[1:,4])).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
def wave(a):
    M=cv2.getRotationMatrix2D((68,229),a,1)
    er=HM.copy();er[224:]=0
    out=np.where(er[...,None]>0,255,O).astype(np.float32)
    al=cv2.warpAffine(HM,M,(W,H))[...,None]
    h=cv2.warpAffine(O,M,(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    return (out*(1-al)+h*al).astype(np.uint8)
seq=[A]*18+[B]*4+[wave(a) for a in (-8,0,4)]
for i in range(48): seq.append(wave(9*np.sin(2*np.pi*i/18)*min(1,(48-i)/9)))
seq+=[O]*8+[G]*36+[B]*4+[A]*20
# blink drawn in code + one smeared frame per big pose change
def blink(f,half=False):
    EYES=[(179,107,19,15),(236,108,19,15)]
    m=np.zeros((H,W),np.uint8);al=np.zeros((H,W),np.float32)
    for x,y,ax,ay in EYES:
        cv2.ellipse(m,(x,y),(ax,ay),0,0,360,255,-1);cv2.ellipse(al,(x,y),(ax+2,ay+2),0,0,360,1,-1)
        if half: m[y+1:y+ay+2,x-ax-1:x+ax+2]=0
    skin=np.median(f[121:128,196:218].reshape(-1,3),0).astype(np.uint8)
    big=cv2.resize(np.where(m[...,None]>0,skin,f).astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
    for i,(x,y,ax,ay) in enumerate(EYES):
        yy=y+1 if half else y+5
        pts=np.array([[(x+u)*4,(yy+(0 if half else 4*(1-(u/(ax-3))**2)-2))*4] for u in np.linspace(-ax+3,ax-3,24)],np.int32)
        cv2.polylines(big,[pts],False,(22,24,45),10,cv2.LINE_AA)
        e=pts[0] if i==0 else pts[-1]
        cv2.line(big,(int(e[0]),int(e[1])),(int(e[0]+(-14 if i==0 else 14)),int(e[1]-9)),(22,24,45),7,cv2.LINE_AA)
    al=cv2.GaussianBlur(al,(9,9),2.2)[...,None]
    return (f*(1-al)+cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)*al).astype(np.uint8)
def smear(a,b):
    d=(np.abs(a.astype(int)-b.astype(int)).sum(2)>30).astype(np.uint8)
    m=cv2.GaussianBlur(cv2.dilate(d,np.ones((9,9),np.uint8)).astype(np.float32),(11,11),3)[...,None]
    m[:130]=0;m[:,135:]=0
    m=m*(~(plain(a)&plain(b)))[...,None]
    hz=cv2.dilate((F[0].max(2)<135).astype(np.uint8),np.ones((5,5),np.uint8));m=m*(1-hz[...,None])
    k=np.zeros((21,21),np.float32);k[:,10]=1/21
    x=cv2.filter2D(cv2.addWeighted(a,.35,b,.65,0),-1,k)
    return (b*(1-m)+x*m).astype(np.uint8)
for start in (8,len(seq)-48,len(seq)-13):
    for j,h in enumerate((True,False,False,False,True)): seq[start+j]=blink(seq[start+j],h)
def out(f,i):
    s=1+0.0025*np.sin(2*np.pi*i/75)
    f=cv2.warpAffine(f,np.float32([[1,0,0],[0,s,995*(1-s)]]),(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    return cv2.copyMakeBorder(f,0,0,160,160,cv2.BORDER_CONSTANT,value=(255,255,255))
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','720x1024','-r','30','-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','/mnt/user-data/outputs/pose-wave-test-4.mp4'],stdin=subprocess.PIPE)
for i,f in enumerate(seq): p.stdin.write(out(f,i).tobytes())
p.stdin.close();p.wait()
