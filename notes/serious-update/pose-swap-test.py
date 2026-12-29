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
ink=(O.min(2)<238).astype(np.uint8);ink[:120]=0;ink[232:]=0;ink[:,:5]=0;ink[:,97:]=0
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
def out(f,i):
    s=1+0.0025*np.sin(2*np.pi*i/75)
    f=cv2.warpAffine(f,np.float32([[1,0,0],[0,s,995*(1-s)]]),(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    return cv2.copyMakeBorder(f,0,0,160,160,cv2.BORDER_CONSTANT,value=(255,255,255))
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','720x1024','-r','30','-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','/mnt/user-data/outputs/pose-wave-test.mp4'],stdin=subprocess.PIPE)
for i,f in enumerate(seq): p.stdin.write(out(f,i).tobytes())
p.stdin.close();p.wait()
