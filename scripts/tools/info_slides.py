"""Info slides (2nd and 3rd product photos) for animalhealth.pk, owner-approved Dec 2026.

Slide 2 BENEFITS: header (KT lockup left, product name in pack colour right),
five rows each with an icon, the Urdu line and the English line under it (never
mixed on one line), the pack beside them, two content chips, dark footer with
AnimalHealth.PK and both phones.
Slide 3 DOSE: one card per animal (English + Urdu name, dose in big numbers),
then how to give and storage, English left / Urdu right.
Every line must come from the label or the owner. Add a product to P below.
A product with no 'doses' gets no dose slide (no dose until it is read off the label).

Usage:
  python3 scripts/tools/info_slides.py OUTDIR     # writes HTML + assets
  then screenshot each OUTDIR/<key>-benefits.html and -dose.html at 1000x1000
  with Playwright (Chromium), and save as JPG.
Pack images: OUTDIR/<key>-pack.jpg, cropped tight to the pack on white.
"""
import json, html, sys, shutil, os
from pathlib import Path
REPO=Path(__file__).resolve().parents[2]
D=sys.argv[1] if len(sys.argv)>1 else 'info_slides_out'
os.makedirs(D,exist_ok=True)
for f in ['Archivo-Variable.ttf','Manrope.ttf','mehr-nastaliq-web-urdu.woff2','FontAwesomeSolid.ttf']: shutil.copy(REPO/'assets/fonts'/f, D)
shutil.copy(REPO/'images/KT_Logo_Icon_Black.png', Path(D)/'logo.png')
P={
 'calsol':dict(name='CALSOL-D',sub='Calcium + Vitamins · 1 Litre',accent='#B0175F',deep='#4A0D2A',tint='#FBEFF4',pack='calsol-pack.jpg',
  chips=['Contains tricalcium phosphate','Vitamins A · D3 · E · B1 · B3'],
  benefits=[('f3ed','Helps prevent milk fever','ملک فیور سے بچاؤ میں مددگار'),('f058','Helps the afterbirth drop after calving','بیانے کے بعد جیر گرانے میں مددگار'),('f043','Helps milk yield','دودھ بڑھانے میں مددگار'),('f4d8','Helps conception','گابھن ہونے میں مددگار'),('e4c4','Instant calcium and strength','فوری کیلشیم اور طاقت')],
  dose_note=('By mouth, morning and evening','صبح شام، منہ کے ذریعے پلائیں'),
  doses=[('Cow · Buffalo','گائے، بھینس','200','ml','From 4 days before to 4 days after calving','بیانے سے 4 دن پہلے سے بیانے کے 4 دن بعد تک'),
         ('Goat','بکری','60–70','ml','From 3 days before to 3 days after calving','بیانے سے 3 دن پہلے سے بیانے کے 3 دن بعد تک')],
  band=('Before getting a cow pregnant','گائے کو گابھن کرانے سے پہلے','4–5 doses of 200 ml','200 ملی لیٹر کی 4 سے 5 ڈوز'),
  store=('Store in a cool, dry place, away from sunlight.','ٹھنڈی سوکھی جگہ پر، دھوپ سے بچا کر رکھیں۔')),
 'growvite':dict(name='GROWVITE PLUS',sub='Multivitamin · Univet, Ireland',accent='#1B6B2F',deep='#0F3A1A',tint='#F1F7EC',pack='growvite-pack.jpg',
  chips=['Vitamins A · D3 · E · B-complex','Amino acids · Trace elements'],
  benefits=[('f496','Weight gain in livestock','جانوروں کا وزن بڑھانے کے لیے'),('e06c','Immunity after vaccination and disease','ویکسینیشن اور بیماری کے بعد قوتِ مدافعت'),('f043','More milk in dairy animals','دودھ کی پیداوار بڑھانے کے لیے'),('f4d8','Better reproduction','عملِ تولید کو بہتر کرنے کے لیے'),('f7fb','Weight and egg production in poultry','مرغیوں میں وزن اور انڈوں کی پیداوار')],
  dose_note=('Shake well before use','استعمال سے پہلے اچھی طرح ہلائیں'),
  doses=[('Large animals','بڑے جانور','40–60','ml'),('Small animals','چھوٹے جانور','15–30','ml'),('Ruminants','جگالی کرنے والے جانور','1 ml','per 6–8 kg body weight'),('Poultry','مرغیاں','1 ml','per 4 litres of drinking water')],
  store=('Store below 25 °C, away from light. For veterinary use only.','خشک اور ٹھنڈی جگہ پر رکھیں، دھوپ سے بچائیں۔')),
 # Benefits from the owner's two posters (Dec 2026). Label dose not readable yet, so no dose slide.
 'utrosan':dict(name='UTROSAN',sub='Liquid · U.M. Enterprises',accent='#C9651B',deep='#4A2410',tint='#FDF4E6',pack='utrosan-pack.jpg',
  chips=['1 Litre','Complementary feed'],
  benefits=[('f058','Helps expel the afterbirth (jer) on time after calving','بچے کی پیدائش کے بعد جیر بروقت نکالنے میں مددگار'),('f21e','Uterine tonic','بچہ دانی کا ٹانک'),('f043','Helps maintain milk yield','دودھ کی پیداوار برقرار رکھنے میں مددگار'),('f3ed','Helps maintain immunity and resistance','قوتِ مدافعت برقرار رکھنے میں مددگار'),('f4d8','Helps maintain reproductive performance','گابھن ہونے کی صلاحیت برقرار رکھنے میں مددگار')],
  # Dose from the back label (owner's photo, Dec 2026). The label names no species for the
  # first two lines; "Small animal" is the third. Given with feed, by mouth.
  dose_note=('With feed, by mouth. Shake well.','چارے کے ساتھ منہ سے دیں، پہلے خوب ہلائیں'),
  doses=[('Afterbirth (jer)','جیر نکالنے کے لیے','450','ml','Then 450 ml after 6 hours','پھر 6 گھنٹے بعد دوبارہ 450 ملی لیٹر'),
         ('Bring into heat early','جلد ہیٹ میں لانے کے لیے','150','ml','Daily, 6–12 days, from day 54 after calving','بیانے کے 54 دن بعد، روزانہ 6 سے 12 دن'),
         ('Small animals','چھوٹے جانور','75','ml','Daily, 6 days','روزانہ 6 دن')],
  store=('Keep tightly closed in a cool, dry place. Or as directed by your vet.','ٹھنڈی سوکھی جگہ پر بند کر کے رکھیں۔')),
 # Alphacal-D (U.M. Enterprises), from the 5 Ltr label photo (Dec 2026).
 'alphacal':dict(name='ALPHACAL-D',sub='Milk Booster · U.M. Enterprises',accent='#C2185B',deep='#4A0A24',tint='#FCEEF4',pack='alphacal-pack.jpg',
  chips=['1 Litre · 5 Litre','Tricalcium phosphate + Vitamins A, D, B1, E'],
  benefits=[('f3ed','Prevents milk fever','ملک فیور سے بچاؤ'),('e4c4','Rapidly available calcium and energy','فوری کیلشیم اور طاقت'),('f043','Increases milk yield and quality','دودھ کی پیداوار اور معیار میں اضافہ'),('f201','Supports growth and productivity','بہتر بڑھوتری اور پیداوار'),('f6c8','Supports muscle and bone development','ہڈیوں اور پٹھوں کی مضبوطی')],
  dose_note=('By mouth, once a day. Shake well.','روزانہ ایک بار منہ سے دیں، پہلے خوب ہلائیں'),
  doses=[('Cow · Buffalo · Horse','گائے، بھینس، گھوڑا','100','ml'),('Calf · Heifer · Foal','بچھڑا، بچھیا، بچھیرا','20','ml'),('Sheep · Goat','بھیڑ، بکری','10','ml')],
  store=('Keep in a cool, dry place, away from sunlight. Do not exceed the dose without a vet.','ٹھنڈی سوکھی جگہ پر، دھوپ سے بچا کر رکھیں۔'))
}
CSS='''
@font-face{font-family:Arch;src:url(Archivo-Variable.ttf);font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:Man;src:url(Manrope.ttf);font-weight:200 800}
@font-face{font-family:Mehr;src:url(mehr-nastaliq-web-urdu.woff2)}
@font-face{font-family:FA;src:url(FontAwesomeSolid.ttf)}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1000px;height:1000px;background:#fff;font-family:Man;color:#131313;position:relative;overflow:hidden}
.hd{position:absolute;left:40px;right:40px;top:36px;display:flex;justify-content:space-between;align-items:flex-start}
.lk{display:flex;align-items:center;gap:14px}.lk img{height:86px}
.lk b{font:800 42px/0.95 Arch;font-stretch:78%;display:block}
.tag{font:700 15px Man;color:#4B5563;letter-spacing:.06em;margin-top:8px}
.pn{text-align:right}.pn h1{font:800 80px/0.95 Arch;font-stretch:78%;color:var(--a);white-space:nowrap}
.pn p{font:700 24px Man;margin-top:10px}
.ttl{position:absolute;left:40px;right:40px;top:196px;display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid var(--a);padding-bottom:10px}
.ttl h2{font:800 46px Arch;font-stretch:78%;letter-spacing:.02em}
.ur{font-family:Mehr;direction:rtl;letter-spacing:0}
.ttl .ur{font-size:40px;line-height:1.6;color:var(--d)}
.wm{position:absolute;z-index:5;pointer-events:none;font:700 18px Man;color:rgba(110,110,110,.13);letter-spacing:.04em;white-space:nowrap}
.foot{position:absolute;left:0;right:0;bottom:0;height:64px;background:var(--d);color:#fff;display:flex;justify-content:space-between;align-items:center;padding:0 40px;font:700 22px Man}
.foot span{font-weight:600;opacity:.92}
.ic{width:64px;height:64px;border-radius:50%;background:var(--a);color:#fff;font:400 28px FA;display:flex;align-items:center;justify-content:center;flex:none}
'''
def head(p):
    return f'''<div class="hd"><div><div class="lk"><img src="logo.png"><div><b>KHYBER</b><b>TRADERS</b></div></div><div class="tag">WHOLESALE VETERINARY PHARMACY</div></div>
<div class="pn"><h1 id="pn">{p["name"]}</h1><p>{p["sub"]}</p></div></div>'''
def wm():
    return ''.join(f'<div class="wm" style="left:{x}px;top:{y}px">ANIMALHEALTH.PK</div>' for x,y in [(90,330),(600,300),(380,520),(80,700),(640,640),(330,840)])
FOOT='<div class="foot"><div>AnimalHealth.PK</div><span>0335 2999006 · 0310-2999262</span></div>'
def page(p,body,extra=''):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{extra}</style></head><body style="--a:{p["accent"]};--d:{p["deep"]};--t:{p["tint"]}">{head(p)}{body}{FOOT}
<script>const h=document.getElementById('pn');let s=80;while(h.getBoundingClientRect().left<430&&s>40){{s-=2;h.style.fontSize=s+'px'}}</script></body></html>'''
# Faint diagonal mark over the pack picture (owner, Dec 2026): a cropped-out bottle still
# carries KHYBER TRADERS · animalhealth.pk, as on the main photo.
WM_UNIT='KHYBER TRADERS<i>·</i>animalhealth.pk<i>·</i>'
WM_LINES=''.join(f'<p style="margin-left:{(n%2)*-120}px">{WM_UNIT*4}</p>' for n in range(16))

def benefits(p):
    rows=''.join(f'''<div class="row"><div class="ic">&#x{c};</div><div class="tx"><div class="ur">{u}</div><div class="en">{html.escape(e)}</div></div></div>''' for c,e,u in p['benefits'])
    chips=''.join(f'<div class="chip">{html.escape(c)}</div>' for c in p['chips'])
    extra='''.list{position:absolute;left:40px;top:290px;width:600px;display:flex;flex-direction:column;gap:14px}
.row{display:flex;align-items:center;gap:18px;background:var(--t);border-radius:14px;padding:10px 18px}
.tx{flex:1;text-align:right}.tx .ur{font-size:30px;line-height:1.75;color:#131313}.tx .en{font:600 18px Man;color:#4B5563;margin-top:-4px}
.pk{position:absolute;right:28px;top:300px;width:330px;height:540px;object-fit:contain}
.pkwm{position:absolute;right:28px;top:300px;width:330px;height:540px;overflow:hidden;pointer-events:none}
.pkwm>div{position:absolute;left:-60%;top:-40%;width:220%;height:180%;transform:rotate(-30deg);display:flex;flex-direction:column;justify-content:space-between}
.pkwm p{white-space:nowrap;color:rgba(90,90,90,.20);font:800 17px Arch;font-stretch:78%;letter-spacing:.02em}
.pkwm p i{font:400 15px Man;font-style:normal;margin:0 6px}
.chips{position:absolute;right:40px;top:840px;width:300px;display:none}
.chip{font:700 17px Man;background:#fff;border:2px solid var(--a);color:var(--a);border-radius:999px;padding:6px 12px;margin-top:8px;text-align:center}
.cbar{position:absolute;left:40px;right:40px;top:852px;display:flex;gap:12px}
.cbar .chip{flex:1;margin:0}'''
    body=f'<div class="ttl"><h2>BENEFITS</h2><div class="ur">اہم فوائد</div></div><div class="list">{rows}</div><img class="pk" src="{p["pack"]}"><div class="pkwm" aria-hidden="true"><div>{WM_LINES}</div></div><div class="cbar">{chips}</div>'
    return page(p,body,extra)
def dose(p):
    n=len(p['doses']); cols=2 if n in (2,4) else 3
    def card(t):
        en,ur,v,u=t[:4]; ne,nu=(t[4],t[5]) if len(t)>5 else ('','')
        notes=(f'<div class="per">{html.escape(ne)}</div><div class="ur nu">{nu}</div>' if ne else '')
        return f'''<div class="card"><div class="tab"><div>{html.escape(en)}</div><div class="ur">{ur}</div></div><div class="v"><b>{v}</b> <i>{html.escape(u) if u=="ml" else ""}</i></div>{"" if u=="ml" else f'<div class="per">{html.escape(u)}</div>'}{notes}</div>'''
    cards=''.join(card(t) for t in p['doses'])
    b=p.get('band')
    band=(f'<div class="band"><div><div class="be">{html.escape(b[0])}</div><div class="bv">{html.escape(b[2])}</div></div><div class="ur bu">{b[1]}<br>{b[3]}</div></div>' if b else '')
    extra=f'''.col{{position:absolute;left:40px;right:40px;top:290px;bottom:84px;display:flex;flex-direction:column;justify-content:space-evenly}}
.grid{{display:grid;grid-template-columns:repeat({cols},1fr);gap:18px}}
.card{{background:var(--t);border-radius:16px;overflow:hidden;text-align:center;padding-bottom:{26 if cols==3 else 16}px}}
.tab{{background:var(--a);color:#fff;font:800 26px Arch;font-stretch:85%;padding:10px 8px 2px}}.tab .ur{{font-size:31px;line-height:1.75;font-weight:400}}
.v{{margin-top:12px}}.v b{{font:800 {84 if cols==3 else 66}px Arch;font-stretch:78%;color:var(--d)}}.v i{{font:700 28px Man;font-style:normal;color:var(--d)}}
.per{{font:600 19px Man;color:#4B5563;padding:2px 12px 0}}
.nu{{font-size:22px;line-height:1.8;color:#302E29;padding:0 12px}}
.band{{display:flex;justify-content:space-between;align-items:center;background:var(--a);color:#fff;border-radius:16px;padding:12px 24px}}
.be{{font:700 22px Man}}.bv{{font:800 40px Arch;font-stretch:78%}}.bu{{font-size:26px;line-height:1.8;text-align:right}}
.note{{display:flex;justify-content:space-between;align-items:center;border-top:2px dashed #BDB8A9;padding-top:14px}}
.note .en{{font:700 24px Man}}.note .ur{{font-size:30px;line-height:1.7}}
.st{{display:flex;justify-content:space-between;align-items:center;gap:20px}}
.st .en{{font:600 18px Man;color:#4B5563;max-width:440px}}.st .ur{{font-size:24px;line-height:1.7;color:#302E29}}'''
    body=f'''<div class="ttl"><h2>DOSE</h2><div class="ur">خوراک</div></div><div class="col"><div class="grid">{cards}</div>{band}
<div class="note"><div class="en">{html.escape(p["dose_note"][0])}</div><div class="ur">{p["dose_note"][1]}</div></div>
<div class="st"><div class="en">{html.escape(p["store"][0])}</div><div class="ur">{p["store"][1]}</div></div></div>'''
    return page(p,body,extra)
for k,p in P.items():
    open(f'{D}/{k}-benefits.html','w').write(benefits(p))
    if p.get('doses'): open(f'{D}/{k}-dose.html','w').write(dose(p))
