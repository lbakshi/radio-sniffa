"""Offline-trained nonlinear readouts tested in closed-loop simulated flight."""
import json
import numpy as np
import tensorflow as tf
from direct_motor_feasibility import collect
from direct_motor_rollout import run
from validate_descending import DescendingPathway

def train(x,y):
 # No examples from >=0.6 s are used for training or model selection.
 mu=x[:500].mean(axis=0);sd=np.maximum(x[:500].std(axis=0),1e-5)
 X=((x-mu)/sd).astype(np.float32);Y=y.astype(np.float32)
 tf.keras.utils.set_random_seed(42)
 model=tf.keras.Sequential([tf.keras.layers.Input(shape=(x.shape[1],)),tf.keras.layers.Dense(64,activation='tanh'),tf.keras.layers.Dense(64,activation='tanh'),tf.keras.layers.Dense(12)])
 optimizer=tf.keras.optimizers.Adam(learning_rate=.001);best=float('inf');best_weights=None;best_epoch=0;stale=0
 train_x=tf.constant(X[:500]);train_y=tf.constant(Y[:500]);val_x=tf.constant(X[500:600]);val_y=tf.constant(Y[500:600])
 for epoch in range(500):
  with tf.GradientTape() as tape:
   pred=model(train_x,training=True);loss=tf.reduce_mean(tf.square(pred-train_y))
  gradients=tape.gradient(loss,model.trainable_variables);optimizer.apply_gradients(zip(gradients,model.trainable_variables))
  val=float(tf.reduce_mean(tf.square(model(val_x,training=False)-val_y)).numpy())
  if val < best-1e-8:best=val;best_weights=model.get_weights();best_epoch=epoch;stale=0
  else:stale+=1
  if stale>=40:break
 model.set_weights(best_weights)
 pred=model(tf.constant(X[600:]),training=False).numpy()
 metrics={'best_epoch':best_epoch,'validation_rmse':float(np.sqrt(best)),'test_rmse':float(np.sqrt(np.mean((pred-Y[600:])**2)))}
 def predict(a):
  z=((a-mu)/sd).astype(np.float32)[None,:]
  return model(tf.convert_to_tensor(z),training=False).numpy()[0]
 return predict,metrics

if __name__=='__main__':
 x,y,_=collect('wing');assert len(x)>=1000;net=DescendingPathway('flywire');z=net.transform(x);out={'results':[]}
 for kind,features in [('raw',x),('fly',z)]:
  model,offline=train(features,y);print(json.dumps({'controller':kind,'offline':offline}),flush=True)
  result=run(kind,model,net,'wing');out['results'].append({'controller':kind,'offline':offline,'flight':result})
  print(json.dumps({'flight':result}),flush=True)
  with open('outputs/pherom-prototype/direct-motor-nonlinear.json','w') as f:json.dump(out,f,indent=2)
