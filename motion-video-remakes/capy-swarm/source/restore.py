"""Pull silent camera plates and separate foreground holdouts for titles.
Run in project root. The renderer doesn't need the study movie afterwards.
"""
from pathlib import Path
import numpy as np,cv2 as cv,subprocess as sp
from scipy.ndimage import median_filter
cv.setNumThreads(2)
v=cv.VideoCapture('reference/post.mp4')
def get(i):
 v.set(1,i);return v.read()[1]
def blur(a,s):return cv.GaussianBlur(a,(0,0),s)
def clip(a):return np.clip(a,0,1)
def mix(a,b,w):return (a+(b.astype('f')-a)*w[:,:,None]).clip(0,255).astype('uint8')
y,x=np.ogrid[:1080,:1920]
# The first exposure has no title. Reconstruct the defocused patch behind the moving bee.
hive=get(270);patch=hive[285:710,400:1000];p=cv.resize(patch,(60,43),interpolation=cv.INTER_AREA);m=np.zeros(p.shape[:2],'uint8');cv.ellipse(m,(29,27),(23,18),0,0,360,255,-1)
p=blur(cv.inpaint(p,m,3,cv.INPAINT_NS),2);patch[:]=mix(patch,cv.resize(p,(600,425)),blur(cv.resize(m,(600,425)).astype('f')/255,12))
wide=get(341);t=wide[480:660,350:510];ring=np.zeros(t.shape[:2],'uint8');cv.polylines(ring,[np.int32([(40,68),(89,37),(138,68),(138,123),(89,153),(40,123)])],True,255,16);cv.fillConvexPoly(ring,np.int32([(40,68),(89,37),(138,68),(138,123),(89,153),(40,123)]),255);t[:]=mix(t,wide[480:660,213:373],blur(ring.astype('f')/255,4))
wide[490:660,479:649]=wide[490:660,309:479][:,::-1]
face=get(439);garden=get(700)
def edge(ok,lo,hi,right=False):
 a=ok[:,lo:hi];a=cv.morphologyEx(a.astype('uint8'),cv.MORPH_OPEN,np.ones((3,5),'uint8'))
 idx=hi-1-np.argmax(a[:,::-1],1) if right else lo+np.argmax(a,1)
 return median_filter(idx,7)[:,None]
b0,g0,r0=cv.split(face.astype('int16'));z=((r0-g0>=5)&(r0-b0>=5))|((g0<36)&(r0>g0)&(b0<38))
L=median_filter(edge(z,382,922).ravel(),19)-15;R=median_filter(edge(z,953,1600,True).ravel(),19)+15
def restore(i,f):
 matte=np.zeros((1080,1920),'uint8')
 if 270<=i<341:
  # Key the yellow, moving bee; reject achromatic highlights of the super.
  box=np.s_[305:690,0:1280];b,g,r=cv.split(f[box].astype('f'));X=x[:,:1280];Y=y[305:690];h=hive[box];bg=h.astype('f');warm=(r-b>26)&(g-b>11)&(g>b*1.17)&(g>34)&(X>378)&(X<1050)&(Y>326)
  warm &= ((g-bg[:,:,1]>10)|(r-bg[:,:,2]>17))
  q=cv.morphologyEx(warm.astype('uint8'),cv.MORPH_OPEN,np.ones((4,4),'uint8'));q=cv.morphologyEx(q,cv.MORPH_CLOSE,np.ones((7,7),'uint8'))
  mask=blur(cv.erode(q,np.ones((5,5),'uint8')).astype('f'),2.1);matte[box]=np.uint8(mask*255)
  # Keep the live wax ridge below the supers and the bee's amber silhouette.
  mask*=clip(((r-b)/np.maximum(1,r)-.24)/.14)
  a=clip((Y-667)/21)
  w=clip((Y-305)/15)*clip((1280-X)/20)*(1-a)*(1-mask)
  f[box]=mix(f[box],h,w)
 elif 341<=i<392:
  b,g,r=cv.split(f.astype('int16'));arm=edge((r-g>8)&(r-b>21),434,647)
  sleeve=edge(((b>=g-3)&(r>=g-4)&(b<139))|((r-g>10)&(b<101)),1310,1395,True)
  sleeve=np.clip(sleeve,1362,1390);w=clip((arm-x-1)/3)*clip((x-265)/14)+clip((x-sleeve-1)/3)*clip((1655-x)/14)
  w=clip(w)*clip((y-499)/14)*clip((652-y)/14);f=mix(f,wide,w);matte=np.uint8(255*(1-w))
 elif 440<=i<488:
  b,g,r=cv.split(f.astype('int16'));warm=((r-g>=5)&(r-b>=5))|((g<36)&(r>g)&(b<38));warm[:34]=0
  left=edge(warm,382,922);right=edge(warm,953,1600,True)
  # Only the guide lines intersect the sky, and no coat is present above the hairline.
  left=median_filter(left,(21,1));right=median_filter(right,(21,1))
  left=np.where(y<39,940,left);right=np.where(y<39,947,right)
  fg=clip((x-left+1)/3)*clip((right-x+1)/3);matte=np.uint8(fg*255)
  # Use a donor without the other pose's silhouette. Extend the defocused tree across the moving edge.
  if i>=452:
   donor=face.copy()
   for j in range(115,1080):
    l,r=int(L[j]),int(R[j]);donor[j,l:l+165]=face[j,l-165:l][::-1];donor[j,r-165:r]=face[j,r:r+165][::-1]
   w=(x>36)&(x<1848)&(y>124)&(y<1049)
   f=mix(f,donor,(1-fg)*w)
  for a in (61,1826):f[:,a-19:a+19]=face[:,a-19:a+19]
 elif 700<=i<765:
  b,g,r=cv.split(f.astype('int16'));hair=edge((r>g+3)&(g<138),1170,1310,True);hair=np.clip(hair,1226,1300)
  # The collar is backlit nearly white. Find the edge by walking out from the blue shirt.
  shoulder=edge((b>r+5)&(b>g+3)&(b>93),1180,1440,True)
  base=np.interp(y[:,0],[420,440,470,492,508,530,553,580,607,628,650],[1248,1240,1255,1259,1297,1331,1358,1387,1408,1422,1435])[:,None]
  shoulder=np.clip(shoulder+6,base-14,base+11);end=np.where(y<445,hair,shoulder)
  w=clip((x-end)/3)*clip((1877-x)/20)*clip((y-230)/18)*clip((651-y)/20);f=mix(f,garden,w);matte=np.uint8(255*(1-w))
 return f,matte

def render(a,b,name):
 v.set(1,a);ps=[]
 for dst,fmt in [(name,'bgr24'),(name+'-hold','gray')]:
  ps.append(sp.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt {fmt} -s 1920x1080 -r 30 -i - -an -c:v libx264 -threads 2 -preset veryfast -crf {13 if fmt=="bgr24" else 0} -pix_fmt {"yuv420p" if fmt=="bgr24" else fmt} plates/{dst}.mp4'.split(),stdin=sp.PIPE))
 for i in range(a,b):
  ok,f=v.read();assert ok
  img,matte=restore(i,f)
  for p,im in zip(ps,[img,matte]):p.stdin.write(im.tobytes())
 for p in ps:p.stdin.close();assert p.wait()==0
if __name__=='__main__':
 import sys
 if '--test' in sys.argv:
  samples=[]
  for i in [275,289,300,310,320,335,341,351,373,391,453,454,459,463,487,705,722,758]:
   m=get(i);a,b=restore(i,m.copy());box=np.s_[300:700,:1290] if i<341 else np.s_[450:700,220:1690] if i<392 else np.s_[:,:] if i<488 else np.s_[220:660,1150:1880]
   for im in [m,a]:samples.append(cv.resize(im[box],(592,round(592/im[box].shape[1]*im[box].shape[0]))))
  for j,(l,h) in enumerate([(0,12),(12,20),(20,30),(30,36)]):cv.imwrite(f'review/clean{j}.jpg',np.vstack([np.hstack(samples[k:k+2]) for k in range(l,h,2)]))
 else:
  render(158,488,'field');render(700,829,'question')
