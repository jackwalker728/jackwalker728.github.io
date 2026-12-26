"""One look for all pictures: calmer greens, a little more contrast, a deeper top of the sky, no steps in the sky colours.
python3 grade.py <name> <file stem> [--w=1920,1280] [--q=80] [--dw=1280] [--sky=.12] [--exp=1] [--depth=other name] [--nodepth] [--flip]
Reads out/<name>.jpg and out/<name>_g.png, writes <stem>-<width>.webp and <stem>-d.webp (white = near, black = sky). assets/js/living.js uses both."""
import sys, os, numpy as np, cv2
from PIL import Image
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),"out")
a=[x for x in sys.argv[1:] if not x.startswith("--")]; o=dict((x[2:].split("=")+["1"])[:2] for x in sys.argv[1:] if x.startswith("--")); n,out=a[:2]
W=[int(x) for x in o.get("w","1920,1280").split(",")]; Q=int(o.get("q","80")); DW=int(o.get("dw","1280")); SKY=float(o.get("sky",".12")); SAT=float(o.get("sat","1")); EXP=float(o.get("exp","1")); GR=float(o.get("green",".80"))
FL="flip" in o; im=cv2.imread(f"{D}/{n}.jpg"); im=cv2.flip(im,1) if FL else im; H0,W0=im.shape[:2]; c=[float(x) for x in o.get("crop","0,0,1,1").split(",")]; X0,Y0,X1,Y1=round(c[0]*W0),round(c[1]*H0),round(c[2]*W0),round(c[3]*H0); im=im[Y0:Y1,X0:X1]
h,s,v=cv2.split(cv2.cvtColor(im,cv2.COLOR_BGR2HSV)); hh=np.arange(256,dtype=np.float32); g=np.clip(1-np.abs(hh-55)/30,0,1)**.7      # 0..1: how green a hue is (55 = 110 degrees)
hs=np.clip(hh+g*4.5,0,179).astype(np.uint8); ks=(1-g*(1-GR))*SAT; kv=1-g*.10
s2=np.clip(s.astype(np.float32)*ks[h],0,255).astype(np.uint8); v2=np.clip(v.astype(np.float32)*kv[h],0,255).astype(np.uint8); im=cv2.cvtColor(cv2.merge([hs[h],s2,v2]),cv2.COLOR_HSV2BGR)
x=np.linspace(0,1,256)*EXP; x=np.clip(x,0,1); cur=x+(.5-.5*np.cos(np.pi*x)-x)*.30; r=cur; lut=np.stack([np.clip(cur+.012*(1-x)**2,0,1),cur,np.clip(cur-.004*(1-x)**2,0,1)],1); im=cv2.LUT(im,(lut*255+.5).astype(np.uint8).reshape(1,256,3))
if SKY>0:                                                        # the top of the picture gets deeper, so white letters stand out
    H,Wd=im.shape[:2]; y=np.linspace(0,1,H,dtype=np.float32)[:,None]; m=1-SKY*np.clip(1-y/.62,0,1)**.8; im=np.clip(im.astype(np.float32)*m[...,None],0,255).astype(np.uint8)
DE=None
if os.path.exists(f"{D}/{o.get('depth',n)}_g.png"):
    DE=cv2.imread(f"{D}/{o.get('depth',n)}_g.png"); DE=cv2.flip(DE,1) if FL else DE; DE=((DE[...,2].astype(np.float32)*256+DE[...,1])/65535)[Y0:Y1,X0:X1]
tot=[]
for w in W:
    hgt=round(w*im.shape[0]/im.shape[1]); r=cv2.resize(im,(w,hgt),interpolation=cv2.INTER_AREA) if w<im.shape[1] else im; b=cv2.GaussianBlur(r,(0,0),1.1); z=r; r=cv2.addWeighted(r,1.28,b,-.28,0)
    if DE is not None:                                           # smooth sky: no sharpening and no steps in the colours, with a breath of grain
        m=cv2.resize((DE<.004).astype(np.uint8)*255,(w,hgt),interpolation=cv2.INTER_AREA); m=cv2.GaussianBlur(cv2.erode(m,np.ones((9,9),np.uint8)),(0,0),4).astype(np.float32)[...,None]/255; e=cv2.GaussianBlur(z,(0,0),2.2).astype(np.float32)+np.random.default_rng(4).normal(0,.9,(hgt,w,1)).astype(np.float32); r=np.clip(r*(1-m)+e*m+.5,0,255).astype(np.uint8)
    f=f"{out}-{w}.webp"; Image.fromarray(cv2.cvtColor(r,cv2.COLOR_BGR2RGB)).save(f,quality=Q,method=6,use_sharp_yuv=True); tot.append((os.path.basename(f),r.shape[1],r.shape[0],os.path.getsize(f)//1024))
if "nodepth" not in o and os.path.exists(f"{D}/{n}_g.png"):
    d=cv2.imread(f"{D}/{n}_g.png"); d=cv2.flip(d,1) if FL else d; d=(d[...,2].astype(np.float32)*256+d[...,1])/65535; d=d[Y0:Y1,X0:X1]; f=d.shape[1]/DW; k=max(1,int(np.ceil(f))); d=cv2.dilate(d,np.ones((k,k),np.uint8)); dh=round(DW*d.shape[0]/d.shape[1]); d=cv2.resize(d,(DW,dh),interpolation=cv2.INTER_NEAREST); r=int(o.get("grow","2")); d=cv2.dilate(d,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))) if r else d      # edges reach a little over the object, so its soft border moves along with it
    q=np.round(np.clip(d,0,1)*255).astype(np.uint8); f=f"{out}-d.webp"; Image.fromarray(q).convert("RGB").save(f,lossless=True,quality=90,method=6); tot.append((os.path.basename(f),DW,dh,os.path.getsize(f)//1024))
print(*tot)
