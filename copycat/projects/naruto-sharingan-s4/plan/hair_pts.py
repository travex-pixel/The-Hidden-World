import sys,json,numpy as np
from PIL import Image
from scipy import ndimage as ndi
def pts(aid,minA=25,maxA=4000,dy=0.9,sat=True):
    im=np.asarray(Image.open(f'/home/user/The-Hidden-World/assets/cache/naruto/images/{aid}.jpg').convert('RGB')).astype(int)
    H,W,_=im.shape
    r,g,b=im[...,0],im[...,1],im[...,2]
    m=(r>190)&(g>160)&(b<120)&(r-b>110)&(g-b>80)   # yellow hair, not orange jacket (g lower)
    m=ndi.binary_opening(m,iterations=1)
    lab,n=ndi.label(m)
    out=[]
    for i,sl in enumerate(ndi.find_objects(lab),1):
        a=(lab[sl]==i).sum()
        if a<minA*(W/1440)**2 or a>maxA*(W/1440)**2: continue
        h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        cy,cx=ndi.center_of_mass(lab==i) if False else ((sl[0].start+sl[0].stop)/2,(sl[1].start+sl[1].stop)/2)
        out.append([round((cx)/W,4),round((sl[0].stop+h*dy*0.35)/H,4)])
    return out,(W,H)
if __name__=='__main__':
    p,wh=pts(sys.argv[1]); print(len(p),wh); json.dump(p,open(sys.argv[2],'w'))
