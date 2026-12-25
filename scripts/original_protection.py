"""Check independently selected source protection controls before raster writes."""
from PIL import Image
import numpy as np

def require(config):
 controls=config.get('protectedOriginalControls',[])
 if config.get('nativeObservationV2'):assert controls,'Independent nose/rim/jaw protection controls required'
 if not controls:return None
 from fixed_source_mask import load
 im=Image.open(config['scene']);mask=np.asarray(load(config,im.size));checked=[]
 for c in controls:
  x,y=c['point'];r=c.get('radiusPixels',0);assert all(isinstance(v,int) for v in [x,y,r]) and r>=0
  assert 0<=x-r<=x+r<im.width and 0<=y-r<=y+r<im.height,'Protection control outside native scene'
  assert np.all(mask[y-r:y+r+1,x-r:x+r+1]==255),'Independent original protection lost: '+c['name']
  checked.append(c)
 return {'passed':True,'controls':checked,'limits':'Protects independently observed original regions; not semantic accuracy or visual-fit approval.'}
