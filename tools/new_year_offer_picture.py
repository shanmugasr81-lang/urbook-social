import numpy as np, cv2, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(5); np.random.seed(5)
W,H=1800,1240
y=np.linspace(0,1,H)[:,None]
top=np.array([7,18,42.]);mid=np.array([24,42,92.]);bot=np.array([150,86,84.])
g=np.where(y<.5,top+(mid-top)*(y/.5),mid+(bot-mid)*np.clip((y-.5)/.3,0,1))
base=np.repeat(g[:,None,:],W,1).astype('uint8')
glow=np.zeros((H,W,3),np.uint8)
def burst(cx,cy,R,c,n=30):
    for ring,w in ((1,2),(.6,1)):
        for k in range(int(n*ring)):
            a=2*np.pi*(k+random.random()*.5)/(n*ring); r=R*ring*(.85+random.random()*.2)
            pts=[(cx+np.cos(a)*r*t,cy+np.sin(a)*r*t+.13*R*t*t) for t in np.linspace(.3,1,16)]
            for i in range(15):
                s=.15+.85*(i/14)**1.5
                cv2.line(glow,tuple(int(v*8) for v in pts[i]),tuple(int(v*8) for v in pts[i+1]),tuple(int(v*s) for v in c),w+1,cv2.LINE_AA,3)
            if ring==1 or k%2: cv2.circle(glow,tuple(int(v*8) for v in pts[-1]),28,tuple(min(255,int(v*.5+128)) for v in c),-1,cv2.LINE_AA,3)
G=(255,176,50);O=(245,120,35);B=(90,160,240);P=(235,95,130)
for b in [(1180,330,120,G),(1690,200,110,B),(1400,150,100,P),(620,330,125,O),(270,300,150,G),(70,520,75,P),(890,240,110,B),(880,560,75,P)]: burst(*b)
t=Image.new('L',(W,H),0); d=ImageDraw.Draw(t); f=ImageFont.truetype('/home/claude/mascot/f/package/800ExtraBold/Manrope_800ExtraBold.ttf',150)
d.text((285,560),'2027',font=f,fill=255,anchor='mm'); m=np.asarray(t)
num=np.zeros_like(glow); num[m>0]=(255,176,32)
s=cv2.resize(cv2.add(glow,num),(W//4,H//4),interpolation=cv2.INTER_AREA)
bl=cv2.resize(cv2.GaussianBlur(s,(0,0),8),(W,H))
im=cv2.add(cv2.addWeighted(base,1,bl,.75,0),glow)
C=Image.fromarray(im).convert('RGBA'); d=ImageDraw.Draw(C); gy=760
x=-20; 
while x<W:
    w=random.randint(55,115); h=random.randint(70,190); 
    if 60<x+w/2<520: h=min(h,110)
    d.rectangle([x,gy-h,x+w,H],fill=(10,24,48,255))
    for wx in range(x+12,x+w-12,17):
        for wy in range(gy-h+14,gy-12,22):
            if random.random()<.3: d.rectangle([wx,wy,wx+5,wy+8],fill=(236,176,96,255))
    x+=w
d.rectangle([0,gy,W,H],fill=(12,30,58,255))
face=Image.new('RGBA',(W,H),(255,214,120,255)); C.paste(face,(0,0),t.filter(ImageFilter.MaxFilter(9))); face2=Image.new('RGBA',(W,H),(245,130,31,255)); C.paste(face2,(0,0),t)
hl=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(hl).ellipse([1270,360,1770,820],fill=(255,176,32,110)); C.alpha_composite(hl.filter(ImageFilter.GaussianBlur(80)))
fam=Image.open('/home/claude/urbook-social/brand/mascots/urbook-family.png').convert('RGBA'); fh=455; f2=fam.resize((int(fh*fam.width/fam.height),fh),Image.LANCZOS)
sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).ellipse([1310,735,1740,785],fill=(0,0,0,130)); C.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
C.alpha_composite(f2,(1525-f2.width//2,762-fh))

C=C.convert('RGB'); a=np.asarray(C).copy(); gy=762; h=H-gy
r=a[gy-h:gy][::-1].copy(); r=cv2.GaussianBlur(cv2.resize(cv2.resize(r,(W,h//6)),(W,h)),(0,0),4)
fade=np.linspace(.55,.12,h)[:,None,None]; sea=np.array([12,30,58.]); a[gy:]=(r*fade+sea*(1-fade)).astype('uint8')
M=np.zeros((H+70,W,3),np.uint8); M[70:]=a; M[:70]=a[:1]; o=Image.fromarray(M[:H])
o.save('urbook-new-year-2027-home.jpg',quality=90)
S=Image.new('RGB',(1800,1000),(230,236,244)); S.paste(o.crop((0,310,1800,930)),(0,0)); S.paste(o.resize((480,330)),(20,650)); S.paste(o.resize((160,110)),(560,650)); S.save('sheet.png')
