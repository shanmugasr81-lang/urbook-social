import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R='/home/claude/urbook-social'; W,H=1080,1920
F=lambda s,w='800ExtraBold':ImageFont.truetype(f"/home/claude/mascot/f/package/{w}/Manrope_{w}.ttf",s)
NAVY=(14,42,71);SUN=(255,176,32);ORANGE=(245,130,31);CREAM=(255,247,232)
# logo cut-out
a=np.asarray(Image.open(R+'/tools/urbook-logo.png').convert('RGB')).astype(float)
bg=np.array([34,60,96.])
al=np.clip((a[...,0]-48)/(222-48),0,1)
c=np.clip((a-(1-al[...,None])*bg)/np.maximum(al[...,None],.05),0,255)
logo=Image.fromarray(np.dstack([c,al*255]).astype('uint8'),'RGBA')
full=logo.crop((160,270,930,805)); word=logo.crop((170,625,925,800))
out=R+'/brand/reels'; os.makedirs(out,exist_ok=True)
# badge
s=3; b=Image.new('RGBA',(360*s,96*s),(0,0,0,0)); d=ImageDraw.Draw(b)
d.rounded_rectangle([0,0,360*s-1,96*s-1],28*s,fill=NAVY+(225,))
w=word.resize((280*s,int(280*s*word.height/word.width)),Image.LANCZOS); b.alpha_composite(w,((360*s-w.width)//2,(96*s-w.height)//2))
b.resize((720,192),Image.LANCZOS).save(out+'/logo-badge.png')
fam=Image.open(R+'/brand/mascots/urbook-family.png').convert('RGBA')
def card(name,head,link,other,offers):
    y=np.linspace(0,1,H)[:,None]; g=np.array([22,58,98])*(1-y)+np.array([9,28,50])*y
    im=Image.fromarray(np.repeat(g[:,None,:],W,1).astype('uint8')).convert('RGBA')
    glow=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(glow).ellipse([140,1130,940,1930],fill=SUN+(95,)); im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    f=fam.resize((690,int(690*fam.height/fam.width)),Image.LANCZOS); im.alpha_composite(f,((W-690)//2,H-f.height-10))
    d=ImageDraw.Draw(im); L=full.resize((470,int(470*full.height/full.width)),Image.LANCZOS); im.alpha_composite(L,((W-470)//2,150))
    Y=520
    for l in head: d.text((W/2,Y),l,font=F(66),fill='white',anchor='ma'); Y+=80
    Y+=40; f1=F(62); tw=f1.getlength(link)
    d.rounded_rectangle([W/2-tw/2-52,Y,W/2+tw/2+52,Y+116],58,fill=ORANGE); d.text((W/2,Y+58),link,font=f1,fill=NAVY,anchor='mm'); Y+=146
    d.text((W/2,Y),other,font=F(32,'600SemiBold'),fill=(200,214,230),anchor='ma'); Y+=66
    h=34+len(offers)*58+10; d.rounded_rectangle([130,Y,950,Y+h],30,fill=CREAM); yy=Y+22
    for i,(code,txt) in enumerate(offers):
        fc=F(40); ft=F(36,'600SemiBold'); t=code+'  '; tw=fc.getlength(t)+ft.getlength(txt); x=(W-tw)/2
        d.text((x,yy+26),t,font=fc,fill=(196,84,0),anchor='lm'); d.text((x+fc.getlength(t),yy+26),txt,font=ft,fill=NAVY,anchor='lm'); yy+=58
    d.text((W/2,Y+h+16),'One code per booking',font=F(28,'600SemiBold'),fill=(200,214,230),anchor='ma')
    print(name,'offer bottom',Y+h,'mascot top',H-f.height-10)
    im.convert('RGB').save(f'{out}/{name}.png')

def why(name,head,link,ticks,offers,foot='One code per booking'):
    y=np.linspace(0,1,H)[:,None]; g=np.array([22,58,98])*(1-y)+np.array([9,28,50])*y
    im=Image.fromarray(np.repeat(g[:,None,:],W,1).astype('uint8')).convert('RGBA')
    glow=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(glow).ellipse([200,1330,880,1990],fill=SUN+(95,)); im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(110)))
    fw=590; f=fam.resize((fw,int(fw*fam.height/fam.width)),Image.LANCZOS); im.alpha_composite(f,((W-fw)//2,H-f.height-8))
    d=ImageDraw.Draw(im); L=full.resize((380,int(380*full.height/full.width)),Image.LANCZOS); im.alpha_composite(L,((W-380)//2,150))
    Y=455; d.text((W/2,Y),head,font=F(60),fill='white',anchor='ma'); Y+=104
    f1=F(60); tw=f1.getlength(link)
    d.rounded_rectangle([W/2-tw/2-50,Y,W/2+tw/2+50,Y+110],55,fill=ORANGE); d.text((W/2,Y+55),link,font=f1,fill=NAVY,anchor='mm'); Y+=150
    ft=F(42,'700Bold'); x0=(W-max(ft.getlength(t) for t in ticks)-70)/2
    for t in ticks:
        d.ellipse([x0,Y+4,x0+46,Y+50],fill=SUN); d.line([(x0+12,Y+28),(x0+20,Y+37),(x0+35,Y+18)],fill=NAVY,width=7,joint='curve')
        d.text((x0+70,Y+27),t,font=ft,fill='white',anchor='lm'); Y+=70
    Y+=18; h=34+len(offers)*58+10; d.rounded_rectangle([130,Y,950,Y+h],30,fill=CREAM); yy=Y+22
    for code,txt in offers:
        fc=F(40); f2=F(36,'600SemiBold'); t=code+'  '; x=(W-fc.getlength(t)-f2.getlength(txt))/2
        d.text((x,yy+26),t,font=fc,fill=(196,84,0),anchor='lm'); d.text((x+fc.getlength(t),yy+26),txt,font=f2,fill=NAVY,anchor='lm'); yy+=58
    d.text((W/2,Y+h+14),foot,font=F(28,'600SemiBold'),fill=(200,214,230),anchor='ma')
    print(name,Y+h+50,H-f.height-8); im.convert('RGB').save(f'{out}/{name}.png')
# URBACK5 is a private code (Shan, 21 Oct 2026): never on a public card
N=[('URFIRST10','£10 off first booking over £100')]
card('end-parking',['Book your','Heathrow parking'],'urbook.co.uk','Holidays: urbooktravel.com',N)
card('end-holiday',['Book your next','family holiday'],'urbooktravel.com','Heathrow parking: urbook.co.uk',N)
why('why-parking','Heathrow parking','urbook.co.uk',['No booking fee','All parking types in one place','Earn UrMoney rewards'],N)
why('why-holiday','Your next holiday','urbooktravel.com',['No booking fee','Holiday, parking and taxi together','Trips tailored your way'],N)
why('why-taxi','Airport taxis','urbooktravel.com',['Price shown before you pay','Private car, door to door','Licensed operator'],N)
why('why-flights','Flights and holidays','urbooktravel.com',['Compare flights in one search','You choose who to book with','Add your holiday and parking'],[N[0]],'For urbook bookings, not flights. One code per booking')
s=Image.new('RGB',(1680,740),(90,130,90))
for i,n in enumerate(['why-parking','why-holiday','why-taxi','why-flights']): s.paste(Image.open(f'{out}/{n}.png').resize((405,720)),(10+i*415,10))
s.save('sheet2.png')
