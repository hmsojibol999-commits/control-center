# Static assembly test. Needs the user's two sheets re-uploaded: 1000173499.png, 1000173500.png
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage
U='/mnt/user-data/uploads/'
def load(n):
    a=np.array(Image.open(U+n).convert('RGBA'))
    l,_=ndimage.label(a[...,3]>40); return a,l
A=load('1000173499.png'); B=load('1000173500.png')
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
    layer=Image.new('RGBA',(W,H)); layer.paste(im,(round(O[0]+dst[0]-ax),round(O[1]+dst[1]-ay)),im)
    if rot: layer=layer.rotate(rot,center=(O[0]+dst[0],O[1]+dst[1]),resample=Image.BICUBIC)
    can.alpha_composite(layer)
put(part(B,(655,8,1000,550)),(825,16),(159,16),1.1)
put(part(B,(665,935,835,1530)),(750,1525),(112,1370))
put(part(B,(850,935,1015,1530)),(925,1525),(208,1370))
put(part(B,(20,30,295,395)),(159,42),(159,42))
put(part(B,(5,445,415,1190)),(190,470),(159,352))
for up,ua,ud,fa,fa_s,fd in (((555,445,670,668),(636,475),(62,385),(570,680,678,1056),(616,712),(24,525)),((718,445,835,668),(756,475),(256,385),(712,680,820,1050),(777,712),(294,525))):
    put(part(A,fa),fa_s,fd)
    put(part(A,up),ua,ud)
put(part(B,(375,505,700,645),False),(535,595),(159,226),0.62)
put(part(B,(415,915,525,978)),(470,948),(159,300),0.75)
d=ImageDraw.Draw(can)
d.arc([O[0]+151,O[1]+248,O[0]+167,O[1]+268],340,110,fill=(190,110,90,255),width=3)
put(part(B,(280,15,655,500)),(495,97),(159,104),1.1)
can.convert('RGB').save('/mnt/user-data/outputs/assembled.png')
