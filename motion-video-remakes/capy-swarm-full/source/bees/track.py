import cv2 as c,numpy as np,json
c.setNumThreads(1)
v=c.VideoCapture('../reference/post.mp4');v.set(1,441);T={};imgs={}
for f in range(441,625):
 a=v.read()[1];b=a[:,:,0].copy();imgs[f]=c.subtract(b,c.morphologyEx(b,c.MORPH_OPEN,np.ones((13,13),'uint8')));t=T[f]={'tags':[]}
 if 497<=f<569:
  t['tags']=[p[:4] for p in c.connectedComponentsWithStats((b>196).astype('uint8'))[2].tolist() if 6<p[2]<230 and 58<p[3]<85 and p[1]<450]
  if f%10==0 or 535<=f<=543:print(f,t['tags'])
 if f>=569:
  y,x=np.where(b[475:605,812:1108]>180);t['word']=[int(x.min()+812),int(y.min()+475),int(np.ptp(x)+1),int(np.ptp(y)+1)]
  if f%4==1:print(f,t['word'])
def template(r):
 b=np.zeros((91,91),'uint8');ang=np.arange(6)*np.pi/3-np.pi/2;c.polylines(b,[np.rint(45+np.stack([np.cos(ang),np.sin(ang)],1)*r).astype('int32')],True,255,2,c.LINE_AA);return b
M={r:template(r) for r in range(14,45)}
def run(frames,points):
 for f in frames:
  p=T[f]['p']={};a=imgs[f]
  for i,(x,y,r) in list(points.items()):
   d=70;roi=a[y-d:y+d+1,x-d:x+d+1];R=range(max(14,r-7),min(45,r+3)) if f<497 else range(max(24,r-2),min(45,r+3))
   score,u,v,r=max((s,x+X-d+45,y+Y-d+45,k) for k in R for _,s,_,(X,Y) in [c.minMaxLoc(c.matchTemplate(roi,M[k],c.TM_CCORR_NORMED))]);
   if f<497 and score<.37:del points[i];continue
   if score<.3:print('weak',f,i,round(score,2),u,v,r)
   p[i]=points[i]=(u,v,r)
  if f in [496,477,460,497,542,568,569,624]:print(f,p)
run(range(496,440,-1),dict(enumerate([(1616,249,32),(1152,284,32),(1024,479,32),(860,438,32),(1233,534,32),(1321,605,32),(708,642,32),(927,670,32),(1086,675,32),(1048,849,32),(1568,944,32),(858,963,32)])))
run(range(497,569),dict(enumerate([(718,498,32),(893,496,40),(1094,612,40),(1263,651,42),(1144,365,40)])))
for frames in [range(610,568,-1),range(611,625)]:run(frames,dict(enumerate([(350,313,32),(303,575,32),(669,837,32),(775,205,32),(1227,225,32),(1576,149,32),(1659,301,32),(1710,481,32),(1717,669,32),(1351,835,32)])))
json.dump(T,open('tracks.json','w'))