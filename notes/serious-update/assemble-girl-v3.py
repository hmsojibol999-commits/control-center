# Static assembly v3 + 3 expression test. Every face item is its own layer. Not an animation rig.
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
put(part(B,(655,8,1000,550)),(825,16),(159,16),1.1)          # back hair
put(part(B,(665,935,835,1530)),(750,1525),(112,1370))        # leg L
put(part(B,(850,935,1015,1530)),(925,1525),(208,1370))       # leg R
put(part(B,(20,30,295,395)),(159,42),(159,42))               # head
put(part(B,(5,445,415,1190)),(190,470),(159,352))            # dress
for up,ua,ud,fa,fa_s,fd in (((555,445,670,622),(636,475),(68,378),(570,680,678,1056),(616,712),(34,512)),((718,445,835,622),(756,475),(250,378),(712,680,820,1050),(777,712),(284,512))):
    put(part(A,up),ua,ud)                                    # upper arm (cuff cropped)
    put(part(A,fa),fa_s,fd)                                  # forearm on top
put(part(D,(750,450,1000,640)),(874,462),(159,312),0.30)        # necklace
put(part(D,(25,615,935,1024)),(478,690),(159,368),0.27)          # dupatta
for dx,src in ((113,455),(207,818)):                             # eye whites, then irises
    box=(315,80,565,262) if src<600 else (710,80,962,262)
    put(part(C,box),(src,185),(dx,208),0.29)
    put(part(B,(722,775,784,843)),(752,809),(dx,211),0.60)
bl,br={'happy':((1044,56,1232,112),(1335,54,1522,108)),'sad':((1065,238,1244,286),(1345,238,1515,290)),'angry':((1075,345,1262,412),(1326,348,1500,412))}[E]
by={'happy':170,'sad':172,'angry':178}[E]
for box,dx in ((bl,112),(br,208)):                               # eyebrows
    put(part(C,box),((box[0]+box[2])/2,(box[1]+box[3])/2),(dx,by),0.30)
put(part(C,(105,145,198,262)),(151,205),(159,235),0.22)          # nose
mb={'happy':(36,585,214,700),'sad':(700,622,825,672),'angry':(522,755,632,795)}[E]
put(part(C,mb),((mb[0]+mb[2])/2,(mb[1]+mb[3])/2),(159,268),0.30)  # mouth
if E=='happy':
    for dx in (103,217):
        put(fade(tint(part(C,(660,795,845,918),False),(255,112,125)),0.45),(752,857),(dx,244),0.24)  # blush
put(part(B,(280,15,655,500)),(495,97),(166,104),1.1)          # front hair
put(part(D,(1325,108,1398,180)),(1361,144),(68,254),0.24)        # flower earring
put(part(D,(128,490,322,585)),(225,535),(232,120),0.30)          # hair clip
can.convert('RGB').save('/mnt/user-data/outputs/v3-%s.png'%E)
