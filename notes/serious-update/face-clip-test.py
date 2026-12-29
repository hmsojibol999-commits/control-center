# 14 s silent test clip: emotions, blink, talking mouths, wave. Run next to face_hair.py.
from face_hair import *
import subprocess
FPS=24
def frame(body,label,**kw):
    out=cv2.resize(face(body,**kw),(1080,1350),interpolation=cv2.INTER_AREA)
    (tw,_),_=cv2.getTextSize(label,cv2.FONT_HERSHEY_DUPLEX,1.8,3)
    cv2.putText(out,label,((1080-tw)//2,1290),cv2.FONT_HERSHEY_DUPLEX,1.8,(90,40,30),3,cv2.LINE_AA)
    return out
seq=[]
def add(n,body,label,**kw):
    for i in range(n): seq.append(frame(body,label,**kw))
def emotion(e,label,body,n=40):
    for i,k in enumerate((.3,.65)): seq.append(frame(body,label,emo=e,k=k,blink=1 if i==0 else 0))
    add(n,body,label,emo=e)
add(20,A,'Neutral'); add(3,A,'Neutral',blink=1); add(12,A,'Neutral')
emotion('happy','Happy',A,24); add(16,A,'Happy',emo='happy_closed',mouth='open')
emotion('sad','Sad',A); emotion('surprised','Surprised',B); emotion('angry','Angry',A)
talk=[None,'mid','open','mid',None,'o','mid','open','smile',None,'mid','o','open','mid',None,None]
add(3,B,'Talking')
for i in range(72):
    body=wave(9*np.sin(2*np.pi*i/15)*min(1,(72-i)/8))
    seq.append(frame(body,'Talking',mouth=talk[(i//2)%len(talk)],blink=1 if i in (34,35,36) else 0))
add(3,B,'Talking')
for i in range(36): seq.append(frame(G,'Talking',mouth=talk[(i//2+3)%len(talk)]))
add(4,B,'Neutral'); add(16,A,'Neutral')
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1350','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','/mnt/user-data/outputs/face-hair-test-1.mp4'],stdin=subprocess.PIPE)
for f in seq: p.stdin.write(f.tobytes())
p.stdin.close();p.wait();print(len(seq)/FPS,'s')
