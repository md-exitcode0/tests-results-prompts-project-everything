"""Extract unlettered shots and recover the two close-ups. Optional; restored plates ship with source."""
import cv2 as cv,numpy as np,subprocess as sp
from scipy.ndimage import median_filter
cv.setNumThreads(2)
H,W=1080,1920
Y,X=np.ogrid[:H,:W]
def subject(f):
 b,g,r=cv.split(f.astype('int16'));warm=((r>=g+5)&(r>b+5))|((g<36)&(r>g)&(b<38));warm[:34]=0
 warm=cv.morphologyEx(warm.astype('uint8'),cv.MORPH_OPEN,np.ones((4,5),'uint8'))
 # Separate the speaker's warm skin and coat against the green trees, row by row.
 l=median_filter(376+warm[:,376:930].argmax(1),19);r=median_filter(1599-warm[:,1599:951:-1].argmax(1),19)
 l[:40]=941;r[:40]=943
 return l,r

def clean(f,donor):
 l,r=subject(f);m=np.clip((X-l[:,None]+1)/3,0,1)*np.clip((r[:,None]-X+1)/3,0,1)
 # Restrict reconstruction to the title lanes; never key the top of the hair.
 if 839<=i<=856:m[703:,100:600]=1
 # Reject achromatic type even when the edge detector catches gold in the trees.
 top=125
 right=np.interp(Y,[0,340,540,600,652,705,780,1080],[1240,1250,1175,1260,1330,1440,1530,1600])
 left=np.interp(Y,[0,305,470,590,660,745,1080],[624,625,669,686,574,475,380])
 m[(X>right)|(X<left)]=0
 white=(np.min(f,axis=2)>215)&((X>1140)|(X<855))&(Y<880)
 remove=cv.dilate(white.astype('uint8'),np.ones((7,7),'uint8'))
 m[remove>0]=0
 if 839<=i<=856:m[703:,100:600]=1
 restore=1-m
 restore[:top]=0
 m[:top]=0
 if 875<=i<=881:
  restore[:top,1195:]=1
  # Only a hairline guide crosses the sky over the head; remove by row interpolation.
  band=f[:top+10,100:1195];avg=band[:,:400].astype('f').mean((1,2));peaks=np.where(avg[2:-2]-.5*(avg[:-4]+avg[4:])>6)[0]+2
  for p in peaks:
   y0=max(0,p-4);y1=p+4
   for y in range(y0,y1):band[y]=cv.addWeighted(band[y0],(y1-y)/(y1-y0),band[y1],(y-y0)/(y1-y0),0)
  restore[:top,:105]=1
 if 1496<=i<1502:restore[:]=0
 for x in (61,1826):restore[:,x-23:x+23]=1
 restore[:,:36]=0;restore[:,1852:]=0
 out=f.copy();z=np.s_[:,33:1855];out[z]=f[z]+(donor[z].astype('f')-f[z])*restore[z][:,:,None]
 return out,(255*m).astype('uint8')

def writer(name,gray=False):
 fmt='gray' if gray else 'bgr24';pix='gray' if gray else 'yuv420p'
 return sp.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt {fmt} -s 1920x1080 -r 24000/1001 -i - -an -c:v libx264 -crf {0 if gray else 13} -threads 3 -preset veryfast -pix_fmt {pix} plates/{name}.mp4'.split(),stdin=sp.PIPE)
def close(p):p.stdin.close();assert p.wait()==0
if __name__=='__main__':
 v=cv.VideoCapture('reference/post.mp4');v.set(1,350);d=v.read()[1];l,r=subject(d)
 for j in range(125,H):
  a=max(355,int(l[j])-22);b=min(1610,int(r[j])+24);d[j,a:a+200]=d[j,a-200:a][::-1];d[j,b-200:b]=d[j,b:b+200][::-1]
 v.release();v=cv.VideoCapture('reference/post.mp4')
 ranges={829:('theft',913),1267:('science',1496),1496:('hello',1539),1539:('hive',2007),2178:('members',2248),2712:('return',3403)};end=0
 for i in range(3403):
  assert v.grab()
  if i in ranges:
   name,end=ranges[i];print(i,name,flush=True);p=writer(name);h=writer(name+'-hold',True) if name in ('theft','hello') else None
  if i>=end:continue
  f=v.retrieve()[1]
  if h:
   f,m=clean(f,d);h.stdin.write(m.tobytes())
  if i==2712:first=f.copy()
  if 2712<=i<=2720:
   if i==2712:chunk=[]
   chunk.append(f)
   if i<2720:continue
   # Rebuild the descending frame from the clean exposure. The frame drops
   # faster than the trees and the beekeeper; anchor the background separately.
   y,x=np.mgrid[:H,:W].astype('f');clip=lambda a:np.clip(a,0,1)
   for j in range(9,0,-1):
    rise=np.interp(j,[0,1,2,3,4,5,6,7,8,9],[0,23,49,75,106,137,164,189,210,228])
    wt=clip((1080-y)/max(150,1.35*rise))*clip((1750-x)/220)*clip((x+y*1.24-220)/340)
    xx=x-(j*6+4*wt*j);yy=y+rise*(.10+.90*wt)
    a=cv.remap(first,xx.astype('f'),yy.astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    p.stdin.write(cv.GaussianBlur(a,(0,0),.52+j*.31).tobytes())
   for a in chunk[:-1]:p.stdin.write(a.tobytes())
  p.stdin.write(f.tobytes())
  if i==end-1:
   close(p)
   if h:close(h)
 v.release()
