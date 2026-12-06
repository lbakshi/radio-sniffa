"""Paired tests with a known, stationary simulated target and real stop decisions."""
import json
from validate_beacon import run
if __name__=='__main__':
 for noise,missing in ((0.,0.),(2.,.25)):
  for kind in ('descending','shuffled_descending','flywire','shuffled','raw'):
   per=[run(seed,kind,noise,missing,3) for seed in range(1101,1111)];out={'mode':kind,'noise_db':noise,'missing_probability':missing,'confirmations':3}
   for k in ('success','false_stop','timeout','passed_near_without_stop','trials'):out[k]=sum(x[k] for x in per)
   out['calibrated_rooms']=sum(x['calibration_ok'] for x in per);out['per_room']=[[x['success'],x['false_stop'],x['timeout']] for x in per]
   print(json.dumps(out),flush=True)
