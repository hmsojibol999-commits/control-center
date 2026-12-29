# More acting on top of face_hair.py: fear, shy, think, cry, eye look, head nod/shake/tilt. No new images.
from face_hair import *
import subprocess
SWEAT=part(1233,786,49,105)
def look(img,dx,dy):   # slide the irises smoothly inside the eyes
    w=sum(np.exp(-((((xx-x*Z)/(10*Z))**4)+(((yy-(y-CY[0])*Z)/(10*Z))**4))) for x,y in ((180,108),(235,109)))
    return cv2.remap(img,(xx-dx*Z*w).astype(np.float32),(yy-dy*Z*w).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def head(img,tilt=0,nod=0,turn=0):   # soft warp, fades out at the neck: nothing is cut
    X,Y=xx/Z,yy/Z+CY[0]
    t=np.clip((235-Y)/75,0,1);u=np.clip((X-100)/45,0,1)*np.clip((315-X)/45,0,1)
    w=(t*t*(3-2*t)*u).astype(np.float32)
    a=np.radians(tilt)*w;c,s=np.cos(a),np.sin(a);px,py=207*Z,(172-CY[0])*Z
    mx=px+c*(xx-px)+s*(yy-py)-turn*Z*w; my=py-s*(xx-px)+c*(yy-py)-nod*Z*w
    return cv2.remap(img,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def act(name,t):   # t = 0..1 inside the shot
    e=min(1,t*8); wave_=np.sin(2*np.pi*t*3)
    if name=='Scared':
        img=face(A,'sad',mouth='o'); img=look(img,2*np.sign(np.sin(2*np.pi*t*4))*e,0)
        paste(img,SWEAT,250,82+10*t,7); return head(img,turn=.7*np.sin(2*np.pi*t*14),nod=2*e)
    if name=='Shy':
        img=face(A,mouth='smile'); img=look(img,-2.5*e,2.5*e)
        for p,x in zip(BLUSH,(174,241)): paste(img,p,x,128,32,.7*e)
        return head(img,tilt=4*e,nod=2.5*e)
    if name=='Thinking':
        img=look(face(A),2.5*e,-3*e)
        m=np.exp(-(((xx-233*Z)/(16*Z))**2+((yy-(83-CY[0])*Z)/(6*Z))**2))
        img=cv2.remap(img,xx,(yy+4*Z*e*m).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        return head(img,tilt=-4.5*e)
    if name=='Crying':
        img=face(A,'sad',k=.8,mouth='frown',blink=1)
        for x,ph in ((168,0),(247,.5)):
            q=(t*3+ph)%1; paste(img,TEAR,x,118+28*q,6,1-q*q)
        return head(img,nod=3*e+.8*wave_)
    if name=='Yes': return head(face(A,'happy'),nod=4.5*max(0,np.sin(2*np.pi*t*3)))
    if name=='No': return head(face(A,mouth='frown'),turn=3.5*wave_,tilt=1.5*wave_)
    if name=='Look around':
        g=np.sin(2*np.pi*t); return head(look(face(A),3.5*g,0),turn=2*g,tilt=1.5*g)
SHOTS=['Scared','Shy','Thinking','Crying','Yes','No','Look around']
def run():
    FPS=24;N=56
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1350','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','/mnt/user-data/outputs/acting-test-2.mp4'],stdin=subprocess.PIPE)
    for name in SHOTS:
        for i in range(N):
            f=cv2.resize(act(name,i/N),(1080,1350),interpolation=cv2.INTER_AREA)
            (tw,_),_=cv2.getTextSize(name,cv2.FONT_HERSHEY_DUPLEX,1.8,3)
            cv2.putText(f,name,((1080-tw)//2,1290),cv2.FONT_HERSHEY_DUPLEX,1.8,(90,40,30),3,cv2.LINE_AA)
            p.stdin.write(f.tobytes())
    p.stdin.close();p.wait()
if __name__=='__main__': run()
