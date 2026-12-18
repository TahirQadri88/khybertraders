"""Main product photo for animalhealth.pk (owner-approved style, Dec 2026).

Clean pack on white, product name at the foot in the pack's own colour, and a
faint diagonal pattern of "KHYBER TRADERS" (bold) and "animalhealth.pk" (thin)
with a dot between, so the two read as separate names. Never put the KT logo
next to the web address (it read as "KTanimalhealth.pk").

Usage:
  python3 scripts/tools/product_photo.py PACK.jpg OUT.jpg "PRODUCT NAME" B0175F
PACK.jpg: the clean pack photo on white (cut out first if needed).
Accent: the label's main colour (e.g. B0175F Calsol-D magenta, 1B6B2F Growvite green).
Output: 1000x1000 JPG. Save it to images/packs/<slug>.jpg and add the slug to
PACK_PHOTOS in scripts/pagegen_helpers.py and index.html.
The 'seal' and 'sash' variants were shown to the owner and not chosen.
"""
import sys, math, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=str(Path(__file__).resolve().parents[2])+'/'
src,out,name,accent=sys.argv[1:5]; kind=sys.argv[5] if len(sys.argv)>5 else 'pattern'; accent=tuple(int(accent[i:i+2],16) for i in (0,2,4))
def arch(size,w=800):
    f=ImageFont.truetype(R+'assets/fonts/Archivo-Variable.ttf',size)
    f.set_variation_by_axes([78 if a['name'] in (b'Width','Width') else w for a in f.get_variation_axes()]); return f
def man(size,w=700):
    f=ImageFont.truetype(R+'assets/fonts/Manrope.ttf',size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
S=1000
im=Image.open(src).convert('RGB'); a=np.asarray(im).min(axis=2)<240; ys,xs=np.where(a)
im=im.crop((max(xs.min()-30,0),max(ys.min()-20,0),min(xs.max()+30,im.width),min(ys.max()+40,im.height)))
H=800; W=int(im.width*H/im.height)
if W>880: W=880; H=int(im.height*W/im.width)
p=im.resize((W,H),Image.LANCZOS); pa=np.asarray(p).astype(float)
lift=np.clip((pa.mean(axis=2)-232)/14,0,1)[...,None]; pa=pa*(1-lift)+255*lift
f=30; m=np.ones((H,W)); r=np.linspace(0,1,f); m[:,:f]*=r; m[:,-f:]*=r[::-1]; m[:f,:]*=r[:,None]; m[-f:,:]*=r[::-1][:,None]
cv=Image.new('RGB',(S,S),(255,255,255)); cv.paste(Image.fromarray(pa.astype('uint8')),((S-W)//2,30),Image.fromarray((m*255).astype('uint8')))
d=ImageDraw.Draw(cv); fn=arch(58); tw=d.textlength(name,font=fn); d.text(((S-tw)/2,S-100),name,font=fn,fill=accent)
def wash(cv,L,g=0.12,wd=0.16):
    grey=Image.new('RGB',cv.size,(60,60,60)); cv=Image.composite(grey,cv,L.point(lambda v:int(v*g)))
    lum=np.asarray(cv.convert('L')).astype(float); dark=np.clip((120-lum)/60,0,1)
    mk=Image.fromarray((np.asarray(L).astype(float)*wd*dark).astype('uint8'))
    return Image.composite(Image.new('RGB',cv.size,(255,255,255)),cv,mk)
if kind=='pattern':
    # two voices: KHYBER TRADERS (heavy) and animalhealth.pk (light), clearly separate words
    L=Image.new('L',(2000,2000),0); dl=ImageDraw.Draw(L); f1=arch(36); f2=man(30,400)
    a1='KHYBER TRADERS'; a2='animalhealth.pk'; w1=dl.textlength(a1,font=f1); w2=dl.textlength(a2,font=f2); gap=70
    unit=w1+gap+w2+gap
    for row,y in enumerate(range(0,2000,110)):
        x=-(row%2)*unit/2
        while x<2000:
            dl.text((x,y),a1,font=f1,fill=255); dl.ellipse((x+w1+gap/2-4,y+20,x+w1+gap/2+4,y+28),fill=255)
            dl.text((x+w1+gap,y+4),a2,font=f2,fill=255)
            dl.ellipse((x+w1+gap+w2+gap/2-4,y+20,x+w1+gap+w2+gap/2+4,y+28),fill=255); x+=unit
    L=L.rotate(30,resample=Image.BICUBIC).crop((500,500,1500,1500)); cv=wash(cv,L)
elif kind=='seal':
    # round seal like a pharmacy stamp, overlapping the pack's lower right
    Z=440; L=Image.new('L',(Z,Z),0); dl=ImageDraw.Draw(L); c=Z/2
    dl.ellipse((6,6,Z-6,Z-6),outline=255,width=8); dl.ellipse((44,44,Z-44,Z-44),outline=255,width=3)
    def arc_text(txt,font,rad,start,span,top=True):
        ws=[dl.textlength(ch,font=font) for ch in txt]; tot=sum(ws)
        ang=start+span/2 if top else start-span/2   # top: left to right = decreasing angle; bottom: increasing
        for ch,w in zip(txt,ws):
            da=span*w/tot; a=ang-da/2 if top else ang+da/2
            g=Image.new('L',(80,80),0); ImageDraw.Draw(g).text((40,40),ch,font=font,fill=255,anchor='mm')
            g=g.rotate(a-90 if top else a-270,resample=Image.BICUBIC)
            x=c+rad*math.cos(math.radians(a)); y=c-rad*math.sin(math.radians(a))
            L.paste(255,(int(x-40),int(y-40)),g)
            ang=ang-da if top else ang+da
    arc_text('KHYBER TRADERS',arch(40),c-25,90,150,True)
    arc_text('ANIMALHEALTH.PK',man(30,800),c-25,270,150,False)
    for ang in (0,180): x=c+(c-25)*math.cos(math.radians(ang)); dl.ellipse((x-6,c-6,x+6,c+6),fill=255)
    lg=Image.open(R+'images/KT_Logo_Icon_Black.png').convert('RGBA'); lg=lg.crop(lg.getbbox()); lh=150; lg=lg.resize((int(lg.width*lh/lg.height),lh),Image.LANCZOS)
    L.paste(255,(int(c-lg.width/2),int(c-lh/2)),lg.split()[3])
    L=L.rotate(-14,resample=Image.BICUBIC)
    big=Image.new('L',(S,S),0); big.paste(L,(S-Z-40,S-Z-120)); cv=wash(cv,big,0.30,0.30)
elif kind=='sash':
    # corner ribbon across the top-right corner, brand black with yellow web address
    band=Image.new('RGBA',(1100,110),(19,19,19,235)); db=ImageDraw.Draw(band)
    f1=arch(34); f2=man(22,700); t1='KHYBER TRADERS'; t2='animalhealth.pk'
    db.text(((1100-db.textlength(t1,font=f1))/2,14),t1,font=f1,fill=(255,255,255,255)); db.text(((1100-db.textlength(t2,font=f2))/2,66),t2,font=f2,fill=(255,242,0,255))
    band=band.rotate(-45,resample=Image.BICUBIC,expand=True)
    cvA=cv.convert('RGBA'); cvA.alpha_composite(band,(S-band.width//2-150,-band.height//2+150)); cv=cvA.convert('RGB')
cv.save(out,quality=90)
