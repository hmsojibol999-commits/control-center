# v7 STILL (shorter legs, face placed by reference measurements): base body first (plain full-coverage bodysuit), in the proportions of reference 1000173497.png.
# Every body part is its own layer and is saved to out/parts-v7/. Head, hands, feet come from the sheets.
# Run next to rig-girl-v5.py, with in/ holding the sheets.   usage: python3 body-girl-v6.py
import os, numpy as np
from PIL import Image, ImageDraw
exec(open('rig-girl-v5.py').read().split('def frame(')[0])

def U(u,v):
    if v>580: v=580+(v-580)*0.88
    return ((u-188)*1.91+CX, (v-197)*1.91+30)          # reference pixels -> character coords
SUIT=(222,214,232,255); SKIN=(250,200,170,255); LINE=(110,70,90,255)
def smooth(pts,n=14):                                           # closed Catmull-Rom curve
    P=[np.array(p,float) for p in pts]; m=len(P); out=[]
    for i in range(m):
        a,b,c,d=P[i-1],P[i],P[(i+1)%m],P[(i+2)%m]
        for t in np.linspace(0,1,n,endpoint=False):
            out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out
def shape(pts,fill=SUIT):
    S=3; im=Image.new('RGBA',(W*S,H*S)); d=ImageDraw.Draw(im)
    poly=[((x-X0)*S,(y-Y0)*S) for x,y in smooth([U(*p) for p in pts])]
    d.polygon(poly,fill=fill); d.line(poly+poly[:2],fill=LINE,width=4*S,joint='curve')
    return im.resize((W,H),Image.LANCZOS)
def mir(pts): return [(376-u,v) for u,v in pts]

parts={}                                                        # drawing order = back to front
parts['neck']=shape([(172,180),(204,180),(206,224),(220,240),(188,252),(156,240),(170,224)],SKIN)
thigh=[(130,560),(160,535),(190,562),(187,700),(179,845),(164,872),(148,845),(137,720)]
shin =[(147,842),(164,826),(180,842),(182,905),(173,1000),(171,1095),(160,1118),(147,1095),(145,990),(141,900)]
for n,p in (('thigh',thigh),('shin',shin)):
    parts[n+'_L']=shape(p); parts[n+'_R']=shape(mir(p))
parts['hips']=shape([(140,448),(188,440),(236,448),(252,515),(250,575),(218,603),(188,607),(158,603),(126,575),(124,515)])
parts['torso']=shape([(166,230),(188,238),(210,230),(250,242),(264,268),(246,305),(242,350),(234,405),(238,470),(188,484),(138,470),(142,405),(134,350),(130,305),(112,268),(126,242)])
upper=[(124,244),(148,250),(147,290),(131,355),(113,425),(98,440),(81,426),(89,350),(102,268)]
fore =[(83,412),(99,398),(115,416),(105,480),(90,558),(78,566),(66,554),(72,480)]
for n,p in (('upperarm',upper),('forearm',fore)):
    parts[n+'_L']=shape(p); parts[n+'_R']=shape(mir(p))
os.makedirs('out/parts-v7',exist_ok=True)
for n,l in parts.items(): l.crop(l.getbbox()).save('out/parts-v7/%s.png'%n)

can=Image.new('RGBA',(W,H),(253,236,226,255))
def H_(part,src,x,y,s): put(can,part,src,hp(x,y),s*HS)
b=hair[0]; H_(b,(b[1][0]+212,b[1][1]+20),162,14,0.92)
for n,l in parts.items():
    if n.startswith('shin'):                                    # foot goes under the ankle end
        left=n.endswith('L'); f=body[11 if left else 12]; a=U(158,1096) if left else U(218,1096)
        put(can,f,(808 if left else 958,1362),a)
    can.alpha_composite(l)
hand=body[7]; lay=Image.new('RGBA',(W,H)); put(lay,hand,(60,748),U(74,553),ang=-6)
can.alpha_composite(lay); can.alpha_composite(mirror(lay))
wide=(head[0].resize((round(head[0].width*1.10),head[0].height),Image.LANCZOS),(0,0))
H_(wide,(wide[0].width/2,319-head[1][1]),159,319,1.0)
for i,(x,sx) in enumerate(((116,455),(204,818))):
    H_(eyeW[i],(sx,185),x,219,0.217); dk=iris[0].copy(); dk.putdata([(int(r*.6),int(g*.6),int(b*.65),al) if r<200 else (r,g,b,al) for r,g,b,al in dk.getdata()]); H_((dk,iris[1]),(752,809),x,222,0.53)
for br,x in zip(brows,(113,207)): H_(br,mid(br),x,181,0.25)
H_(nose,(151,205),159,247,0.17); H_(mouths[0],mid(mouths[0]),159,277,0.23)
for x in (103,217): H_(blush,(752,857),x,251,0.22)
H_(crop(B,(280,15,655,500)),(495,97),166,104,1.05)      # one-piece front hair: no strands over the face
H_(earring,(1361,144),68,254,0.22)
out=can.convert('RGB'); out.resize((602,1150),Image.LANCZOS).save('out/v7-body.png')
# side by side with the reference, same landmarks
ref=Image.open('in/ref.png').convert('RGB').crop((405,525,525,930)).resize((356,1200),Image.LANCZOS)
k=1/1.91
body_img=out.resize((round(W*k),round(H*k)),Image.LANCZOS)
ox,oy=round((CX-X0)*k-188),round((30-Y0)*k-197)
body_img=body_img.crop((ox,oy,ox+376,oy+1200))
bg=Image.new('RGB',body_img.size,(253,236,226)); bg.paste(body_img.crop((0,0,376,min(1200,out.height*k-oy).__int__())),(0,0)); body_img=bg
s=Image.new('RGB',(356+30+376,1200),'white'); s.paste(ref,(0,0)); s.paste(body_img,(386,0)); s.save('out/v7-compare.png')
# face close-up next to the reference face
a_=ref.crop((88,25,288,245)).resize((600,660),Image.LANCZOS)
b_=s.crop((386+88,25,386+288,245)).resize((600,660),Image.LANCZOS)
f=Image.new('RGB',(1230,660),'white'); f.paste(a_,(0,0)); f.paste(b_,(630,0)); f.save('out/v7-face.png')
