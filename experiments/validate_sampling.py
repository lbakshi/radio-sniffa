"""Exploratory stationary-field simulation with scanner-inspired timing.
Only aggregate statistics from a short uncontrolled Seeed snapshot are used.
"""
import json
from pathlib import Path
import numpy as np
from validate_calibration import scene,signals,W,H
from validate_trail import route,starts,goal,similarity
from validate_descending import DescendingPathway
from validate_pathway import Pathway,norm

SNAPSHOT=json.loads((Path(__file__).resolve().parent/'live-sensor-summary.json').read_text())
P11=SNAPSHOT['BLE']['pooled_observed_to_observed'];P01=SNAPSHOT['BLE']['pooled_missing_to_observed']
BLE_SD=SNAPSHOT['BLE']['median_rssi_sd_db'];WIFI_SD=SNAPSHOT['WIFI']['median_rssi_sd_db'];PERIOD=SNAPSHOT['median_window_seconds']

class Scanner:
 def __init__(self,n,seed,sources,phase,ttl=12):
  self.rng=np.random.default_rng(seed);self.sources=sources;self.phase=phase;self.ttl=ttl;self.tick=0
  stationary=P01/(1-P11+P01);self.ble=self.rng.random((n,6))<stationary
  # Six APs are assigned channels; phase offsets approximate independent
  # capture times. BLE and Wi-Fi split and conditional detection are assumptions.
  self.wifi_channels=np.arange(6)%11;self.offset=self.rng.integers(0,11,size=(n,1));self.age=np.full((n,12),ttl+1,int);self.last=np.zeros((n,12))
 def sample(self,pos):
  n=len(pos);rng=self.rng;visible_ble=np.where(self.ble,rng.random((n,6))<P11,rng.random((n,6))<P01);self.ble=visible_ble
  on_channel=((self.tick+self.offset)%11)==self.wifi_channels[None,:]
  visible_wifi=on_channel&(rng.random((n,6))<.8)
  visible=np.concatenate((visible_ble,visible_wifi),axis=1)
  s=signals(pos,self.sources,self.phase)+rng.normal(0,np.array([BLE_SD]*6+[WIFI_SD]*6),size=(n,12))
  self.age+=1;self.age[visible]=0;self.last[visible]=s[visible];usable=self.age<self.ttl
  a=np.zeros((n,54));a[:,:12]=np.where(usable,np.clip((self.last+90)/35,0,1),0);a[:,27:39]=np.where(usable,np.clip((self.last+70)/20,0,1),0)
  self.tick+=1
  return a,usable

def run(seed,kind,ttl):
 src,phase=scene(seed);src[0]=goal # source 0 is a simulated stationary target, identity assumed
 trainer=Scanner(len(route),seed+63000,src,phase,ttl);f=None
 for _ in range(12):f,_=trainer.sample(route) # pause at teaching points
 if kind=='descending':net=DescendingPathway('flywire')
 elif kind=='shuffled':net=DescendingPathway('shuffled')
 elif kind=='cx':net=Pathway('flywire')
 else:net=Pathway('raw')
 X=norm(net.transform(f));direction=np.diff(route,axis=0);direction/=np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-9);direction=np.vstack((direction,[0.,0.]))
 coeff=None if kind=='raw_nearest' else np.linalg.solve(X@X.T+.05*np.eye(len(X)),direction)
 sensor=Scanner(len(starts),seed+64000,src,phase,ttl);pos=starts.copy()
 for _ in range(12):sensor.sample(pos) # initial stationary warmup
 reached=np.zeros(len(pos),bool);no_signal=np.zeros(len(pos),int);fresh=[]
 for t in range(180):
  obs,usable=sensor.sample(pos);enough=np.count_nonzero(obs[:,:12],axis=1)>=3;no_signal+=~enough
  fresh.append(float(usable.mean()))
  if kind=='raw_nearest':
   scores=similarity(obs,f,'raw');ix=np.argpartition(scores,-4,axis=1)[:,-4:];weight=np.take_along_axis(scores,ix,axis=1)**8;v=np.sum(direction[ix]*weight[:,:,None],axis=1)
  else:
   q=norm(net.transform(obs));v=(q@X.T)@coeff
  v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);v*=enough[:,None];pos=np.clip(pos+.14*v,[0,0],[W,H]);reached|=np.linalg.norm(pos-goal,axis=1)<.7
 return {'success':int(reached.sum()),'trials':len(pos),'no_signal_steps':int(no_signal.sum()),'total_steps':len(pos)*180,'mean_usable':float(np.mean(fresh))}
if __name__=='__main__':
 for ttl in (1,12):
  for kind in ('descending','shuffled','cx','raw','raw_nearest'):
   per=[run(seed,kind,ttl) for seed in range(1001,1011)];hits=sum(p['success'] for p in per);total=sum(p['trials'] for p in per);stopped=sum(p['no_signal_steps'] for p in per);steps=sum(p['total_steps'] for p in per)
   print(json.dumps({'controller':kind,'ttl_windows':ttl,'success':hits,'trials':total,'rate':round(hits/total,3),'no_signal_steps':stopped,'total_steps':steps,'mean_usable_fraction':round(float(np.mean([p['mean_usable'] for p in per])),3),'per_room_success':[p['success'] for p in per]}),flush=True)
