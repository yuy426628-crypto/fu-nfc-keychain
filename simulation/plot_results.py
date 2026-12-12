"""Draw measured NGspice grid values, with no curve fitting. Requires Pillow."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
series = {8: [], 5: [], 2: []}
colors = {8:'#096F77', 5:'#BE361F', 2:'#4353A8'}
with (root/'sweep.csv').open(encoding='ascii',newline='') as f:
    for row in csv.DictReader(f):
        if float(row['chip_pF']) == 50:
            series[int(row['stray_pF'])].append((int(row['frequency_Hz'])/1e6,
                                                  float(row['abs_Z_ohm'])/1e3))

S=2
width,height=1680,1000
img=Image.new('RGB',(width*S,height*S),'#FCFAF7')
d=ImageDraw.Draw(img)
dark,soft='#202938','#495569'
def txt(x,y,text,size=25,fill=dark,bold=False,anc='lm'):
    font=ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size*S)
    d.text((x*S,y*S),text,font=font,fill=fill,anchor=anc)
def line(a,b,c='#DCE0E5',w=1):
    d.line([tuple(v*S for v in p) for p in [a,b]],fill=c,width=w*S)
def dot(x,y,c,r):
    d.ellipse(tuple(v*S for v in (x-r,y-r,x+r,y+r)),c)
txt(68,64,'藏芯版 NFC 天线端口阻抗',46,dark,True)
txt(1600,65,'NGspice 42    /    V6',27,soft,True,'rm')
txt(70,133,'芯片输入电容 50 pF     ·     C1 为 8.2 pF     ·     电感 2.107 µH     ·     串联电阻 0.907 Ω',26,soft)
txt(70,207,'|Z|   (kΩ)',25,dark,True)
txt(1580,207,'虚线为 13.56 MHz 载波',23,soft,False,'rm')
left,top,right,bottom=129,242,1576,780
def px(v):return left+(v-12.8)/2*(right-left)
def py(v):return bottom-v/47*(bottom-top)
for v in range(0,41,10):
    y=py(v)
    line((left,y),(right,y))
    txt(left-23,y,str(v),24,soft,False,'rm')
for k in range(11):
    v=12.8+k*.2
    x=px(v)
    line((x,top),(x,bottom),'#E4E6EA')
    txt(x,bottom+37,f'{v:.1f}',24,soft,False,'mm')
line((left,bottom),(right,bottom),'#A0AAB9',2)
for y in range(top,bottom,19):
    line((px(13.56),y),(px(13.56),min(y+10,bottom)),soft,2)
for stray, points in series.items():
    assert len(points)==8001
    c=colors[stray]
    d.line([(px(f)*S,py(z)*S) for f,z in points if 12.8<=f<=14.8],c,4*S,joint='curve')
    f,z=max(points,key=lambda p:p[1])
    x,y=px(f),py(z)
    dot(x,y,c,7)
    label_x = x - 43 if stray == 8 else x
    txt(label_x,y-76,f'寄生 {stray} pF',23,c,False,'mm')
    txt(label_x,y-37,f'{f:.3f} MHz',29,c,True,'mm')
    zrf=dict(points)[13.56]
    dot(px(13.56),py(zrf),'white',9)
    dot(px(13.56),py(zrf),c,6)
txt((left+right)/2,868,'频率  (MHz)',27,dark,True,'mm')
line((66,911),(1614,911),'#D6DCE2',2)
txt(68,951,'图中截取 12.8–14.8 MHz。全扫频范围 10–18 MHz，步进 1 kHz。装盖及挂环后的读写表现需实物验证。',24,soft)
img.resize((width,height),Image.Resampling.LANCZOS).save(root/'resonance.png')
