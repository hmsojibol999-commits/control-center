# Static assembly v4: proportions matched to the reference sheet 1000173497.png (front view). Not an animation rig.
import sys
# Needs four sheets re-uploaded: 1000173499.png, 1000173500.png, 1000173502.png (face), 1000173503.png (hands, extras)
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage
U='/mnt/user-data/uploads/'
def load(n):
    a=np.array(Image.open(U+n).convert('RGBA'))
    l,_=ndimage.label(a[...,3]>40); return a,l
A=load('1000173499.png'); B=load('1000173500.png'); C=load('1000173502.png'); D=load('1000173503.png')
E=sys.argv[1] if len(sys.argv)>1 else 'happy'
def tint(p,rgb):
    im,o=p; t=Image.new('RGBA',im.size,rgb+(0,)); t.putalpha(im.getchannel('A')); return t,o
def fade(p,f):
    im,o=p; im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*f))); return im,o
def part(S,box,main=True):
    a,l=S; x0,y0,x1,y1=box; c=a[y0:y1,x0:x1].copy(); ll=l[y0:y1,x0:x1]
    if main:
        k=np.bincount(ll.ravel())[1:].argmax()+1
        keep=ndimage.binary_dilation(ll==k,iterations=2); c[...,3]=np.where(keep,c[...,3],0)
    return Image.fromarray(c),(x0,y0)
W,H=900,1460; O=(290,30); can=Image.new('RGBA',(W,H),(253,236,226,255))
def put(p,src,dst,s=1.0,rot=0):
    im,(ox,oy)=p; ax,ay=(src[0]-ox)*s,(src[1]-oy)*s
    im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    layer=Image.new('RGBA',(W,H)); layer.paste(im,(round(O[0]+dst[0]-ax),round(O[1]+dst[1]-ay)))
    if rot: layer=layer.rotate(rot,center=(O[0]+dst[0],O[1]+dst[1]),resample=Image.BICUBIC)
    can.alpha_composite(layer)
K=0.73                      # head size against body (reference is about 1/7.5)
def layer(): return Image.new('RGBA',(W,H))
def H_(p,src,dst,s=1.0):    # head item: same head coordinates as v3, shrunk toward the chin
    put(p,src,(159+K*(dst[0]-159),298+K*(dst[1]-282)),s*K)
def widen(p,fx,fy=1.0):
    im,(ox,oy)=p; return im.resize((round(im.width*fx),round(im.height*fy)),Image.LANCZOS),(ox,oy)
H_(part(B,(655,8,1000,550)),(825,16),(159,16),1.05)                      # back hair
# legs
put(part(B,(665,935,835,1530)),(750,1525),(116,1370))
put(part(B,(850,935,1015,1530)),(925,1525),(204,1370))
# neck: its own layer, kept thick
neck=part(B,(95,300,225,392),False); im=neck[0]
im=im.resize((round(im.width*0.84),round(im.height*0.80)),Image.LANCZOS)
put((im,(0,0)),(im.width/2,0),(159,300))
# dress, a little slimmer than the sheet
d0=part(B,(5,445,415,1190)); im=d0[0].resize((round(d0[0].width*0.90),d0[0].height),Image.LANCZOS)
put((im,(0,0)),(185*0.90,25),(159,352))
# dupatta: drawn as a smooth cloth layer (the sheet pieces did not bend into a diagonal)
def cloth(edgeL,edgeR,folds=(0.3,0.55,0.78)):   # edges: (x,y) lists in character coordinates, top to bottom
    S=3; im=Image.new('RGBA',(W*S,H*S)); d=ImageDraw.Draw(im)
    def curve(p):
        t=np.linspace(0,1,80); k=np.linspace(0,1,len(p)); x=np.array([q[0] for q in p]); y=np.array([q[1] for q in p])
        def smooth(v):
            f=np.interp(t,k,v)
            for _ in range(12): f[1:-1]=(f[:-2]+2*f[1:-1]+f[2:])/4
            return f
        return np.stack([(O[0]+smooth(x))*S,(O[1]+smooth(y))*S],1)
    L,R=curve(edgeL),curve(edgeR); poly=[tuple(q) for q in L]+[tuple(q) for q in R[::-1]]
    d.polygon(poly,fill=(248,240,247,255))
    for f in folds:
        line=L+(R-L)*f
        d.line([tuple(q) for q in line[18:-20]],fill=(215,197,218,255),width=3*S,joint='curve')
    d.line(poly+[poly[0]],fill=(120,85,105,255),width=2*S,joint='curve')
    can.alpha_composite(im.resize((W,H),Image.LANCZOS))
cloth([(192,348),(208,420),(240,640),(246,860),(240,920)],[(236,358),(258,470),(276,650),(282,860),(286,910)],(0.55,))            # tail from the right shoulder
cloth([(86,372),(100,450),(146,560),(198,655),(248,738)],[(122,350),(160,420),(226,520),(262,630),(270,728)],(0.3,0.68))            # front diagonal
# one arm (sleeve lengthened to 3/4) drawn once, then mirrored, over the dupatta
fa=part(A,(570,680,678,1056))[0]; top=fa.crop((0,0,108,120)).resize((108,252),Image.LANCZOS)
long=Image.new('RGBA',(108,376+132)); long.paste(top,(0,0)); long.paste(fa.crop((0,120,108,376)),(0,252))
base=can; can=layer()
put((long,(0,0)),(34,28),(73,378),rot=-8)
arm=can; can=base
can.alpha_composite(arm); can.alpha_composite(arm.transpose(Image.FLIP_LEFT_RIGHT),(2*(O[0]+159)-(W-1),0))
# head and face
hd=part(B,(20,30,295,395)); jaw=Image.new('L',hd[0].size,0)
ImageDraw.Draw(jaw).polygon([(x-20,y-30) for x,y in ((20,30),(295,30),(295,255),(242,258),(222,287),(200,301),(159,319),(118,301),(96,287),(76,258),(20,255))],fill=255)
him=hd[0].copy(); him.putalpha(Image.fromarray(np.minimum(np.array(him.getchannel('A')),np.array(jaw))))
H_((him,hd[1]),(159,42),(159,42))
for dx,src in ((115,455),(205,818)):
    box=(315,80,565,262) if src<600 else (710,80,962,262)
    H_(part(C,box),(src,185),(dx,210),0.255)
    H_(part(B,(722,775,784,843)),(752,809),(dx,213),0.53)
bl,br={'happy':((1044,56,1232,112),(1335,54,1522,108)),'sad':((1065,238,1244,286),(1345,238,1515,290)),'angry':((1075,345,1262,412),(1326,348,1500,412))}[E]
for box,dx in ((bl,113),(br,207)):
    H_(part(C,box),((box[0]+box[2])/2,(box[1]+box[3])/2),(dx,{'happy':176,'sad':178,'angry':182}[E]),0.27)
H_(part(C,(105,145,198,262)),(151,205),(159,235),0.19)
mb={'happy':(36,740,220,802),'sad':(700,622,825,672),'angry':(522,755,632,795)}[E]
H_(part(C,mb),((mb[0]+mb[2])/2,(mb[1]+mb[3])/2),(159,264),0.27)
if E=='happy':
    for dx in (103,217):
        H_(fade(tint(part(C,(660,795,845,918),False),(255,112,125)),0.32),(752,857),(dx,244),0.22)
H_(part(B,(280,15,655,500)),(495,97),(166,104),1.05)                    # front hair
H_(part(D,(1325,108,1398,180)),(1361,144),(68,254),0.22)
can.convert('RGB').save('/mnt/user-data/outputs/v4-%s.png'%E)
