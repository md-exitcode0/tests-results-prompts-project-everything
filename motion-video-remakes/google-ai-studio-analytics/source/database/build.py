from PIL import Image,ImageDraw,ImageFont
import cv2 as cv,numpy as np,subprocess as sp
from scipy.interpolate import PchipInterpolator
cv.setNumThreads(2)
rows=['Send revised deck to Sam','Water the monstera and desk pothos','Draft release notes for v2.4','Clear inbox to zero by 3pm','Book dentist appointment','Renew gym membership','Buy groceries for the week','Renew car insurance','Fix the kitchen sink','Plan the team offsite before Friday','Fix the kitchen sink','Call Grandma today']
times=['7:45','7:46','7:47','7:48','7:49','7:50','8:00','11:17','2:34','5:51','9:08','12:25']
scroll=PchipInterpolator([186,189,192,195,198,201,204,207,210,213,216,239,243,246,249,252,255,258,261,264,267,270,273,276,279,282,285,288,291,294,297,300,303,304,305,306,307,308],[1200,1115,891,765,693,648,618,600,590,583,581,581,577,570,558,538,509,466,402,301,149,-17,-139,-222,-280,-322,-353,-376,-397,-434,-491,-577,-704,-761,-827,-907,-1030,-1200])
def tile(w,h):
 global im,d
 im=Image.new('RGB',(w*3,h*3));d=ImageDraw.Draw(im)
def col(v):return (v,v,v) if type(v)==int else v
def box(x,y,w,h,r,v,edge=None):d.rounded_rectangle((3*x,3*y,3*(x+w)-1,3*(y+h)-1),r*3,col(v),col(edge),4)
def text(x,y,s,size,v=228,weight=400):d.text((x*3,y*3),s,font=ImageFont.truetype('../type/GS%d.ttf'%weight,round(size*3)),fill=col(v),anchor='lm')
def line(p,w=2.5,v=225):d.line([(3*x,3*y) for x,y in p],col(v),round(3*w),joint='curve')
def done():return cv.resize(np.asarray(im),(im.width//3,im.height//3),interpolation=cv.INTER_AREA)
def card(i,loading):
 tile(838,160);box(0,0,838,160,21,(28,29,29),48);box(36,45,70,70,16,49 if loading else (34,35,35))
 if loading:box(130,43,[344,496,364,358,350,390][i],29,10,49);box(130,92,260,26,10,49)
 else:
  line([(82,91),(80,93),(63,93),(61,91),(61,69),(63,67),(74,67),(82,75),(82,91)]);line([(74,67),(74,75),(82,75)]);line([(66,81),(78,81)]);line([(66,86),(75,86)])
  text(128,58,rows[i],29.5,227,500);text(129,103,'%d fields · Oct %d, %s %s'%([6,5,7,4,5,6,3,3,3,4,4,3][i],5 if i<8 else 6,times[i],'AM' if 8<=i<=10 else 'PM'),26,153)
 return done()
cards=[card(i,False) for i in range(12)];sk=[card(i,True) for i in range(6)]
tile(440,54);text(124,26,'Database',44,255,600);title=done()
tile(440,138);box(91,4,260,26,10,42);box(27,70,188,57,21,19);box(233,70,181,57,21,19);loading=done()
tile(440,138);text(77,15,'Powered by',26,152);text(263,17,'Firebase',26,152);d.polygon([(690,40),(714,64),(717,15),(732,27),(744,63),(733,84),(710,88),(688,72)],(231,43,13));d.polygon([(690,40),(709,55),(727,87),(700,84),(688,70)],(255,179,19))
for x,w,s in [(26,192,'Optimize'),(232,183,'Settings')]:box(x,70,w,56,20,0,82);text(x+65,98,s,26,220,500)
line([(53,109),(68,94)],3);line([(65,86),(68,90),(74,89),(72,95),(76,99),(70,99),(67,104),(65,98),(59,96),(64,93),(65,86)],2);line([(52,89),(56,93)]);line([(70,106),(74,110)])
line([(270+(15 if i%4 in (0,1) else 12)*np.cos(i*np.pi/16),98+(15 if i%4 in (0,1) else 12)*np.sin(i*np.pi/16)) for i in range(33)],2);box(264,92,12,12,6,0,224);buttons=done()
tile(250,64);box(27,17,195,29,10,49);bar=done();tile(250,64);box(0,0,250,64,21,0,85);text(23,31,'To-dos',29,235,500);text(133,31,'248',29,151);line([(208,27),(215,34),(222,27)],2);menu=done()
def ramp(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def blend(a,b,t):return np.uint8(a*(1-t)+b*t)
def shine(a,x):
 k=np.exp(-((np.arange(a.shape[1])-x)/117)**2)[None,:,None];return np.uint8(a+np.where(a==49,68, np.where(a==42,62,np.where(a==19,37,0)))*k)
def render(f):
 canvas=np.zeros((1080,1920,3),'uint8');y=float(scroll(f))
 def put(a,x,t,l=1,blur=0):
  h,w=a.shape[:2];u=int(np.floor(t));p=max(0,u);q=min(1080,u+h)
  if q<=p:return
  if blur>.2:a=cv.GaussianBlur(a,(0,0),blur)
  a=cv.warpAffine(a,np.float32([[1,0,0],[0,1,t-u]]),(w,h));canvas[p:q,x:x+w]=cv.convertScaleAbs(a[p-u:q-u],alpha=l)
 top=np.interp(f,range(186,217),[1040,945,850,752,670,595,533,483,444,412,385,362,343,327,313,300,290,280,272,265,259,254,250,246,243,240,238,236,235,234,234])+min(y-581,0)
 put(title,740,top-10,np.interp(f,[186,189,192,197,204,216],[0,.24,.58,.9,.74,.64]))
 put(blend(shine(loading,(f-199)*40),buttons,ramp((f-221)/15)),740,top+66,ramp((f-188)/10));put(blend(shine(bar,(f-206)*31),menu,ramp((f-216)/17)),104,y-84,ramp((f-192)/9))
 for i,a in enumerate(cards):
  j=i//2;right=i%2;age=f-[197,199,205,207,214,216,254,255,260,261,268,269][i];t=y+j*194.55
  if age<0 or t<-162 or t>1080:continue
  w=round(np.interp(age,[0,2,4,7,10,13,16,19],[505,607,663,752,796,821,833,838]));t+=(838-w)*.21
  if i<6 and f<265:
   value=ramp((f-[225,236,231,240,239,244][i]-np.arange(838)[None,:,None]*(.024 if right else .009))/16)
   base=shine(sk[i],(f-205-10*j-1.6*right)*47);blank=sk[i].copy();blank[40:125,30:650]=(28,29,29)
   a=blend(blend(base,blank,ramp((f-[218,229,224,233,232,237][i]-np.arange(838)[None,:,None]*.008)/10)),a,value)
  put(cv.resize(a,(w,160)),round(523+right*874-w/2),t,ramp((age+1)/8),max(0,3-age*.56))
 # Lens falloff on the far edges of the viewport
 for p,q,k in [(0,370,ramp((188-np.arange(370))/173)),(820,1080,ramp((np.arange(820,1080)-840)/235))]:
  r=canvas[p:q];r[:]=blend(r,cv.GaussianBlur(r,(17,17),3),k[:,None,None])
 canvas[:370]=np.uint8(canvas[:370]*(1-ramp((f-243)/14)*(1-np.clip((np.arange(370)[:,None,None]-18)/350,0,1)**.83)))
 return cv.GaussianBlur(canvas,(5,5),.62)
if __name__=='__main__':
 proc=sp.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -an -vf scale=out_color_matrix=bt709:out_range=tv -pix_fmt yuv420p -c:v libx264 -crf 13 -threads 3 -colorspace bt709 -color_trc bt709 -color_primaries bt709 database.mp4'.split(),stdin=sp.PIPE)
 for f in range(186,309):proc.stdin.write(render(f))
 proc.stdin.close();assert proc.wait()==0
