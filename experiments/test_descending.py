"""Structural and no-signal checks, not a test of actual flight."""
import numpy as np
from scipy import sparse
import validate_descending as m
assert m.D.shape==(2878,30) and m.D.nnz==239
inputs=np.random.default_rng(8).uniform(0,1,(3,54));actual=m.DescendingPathway('flywire').transform(inputs)
assert actual.shape==(3,30) and np.isfinite(actual).all() and np.any(actual!=0)
old=m.D_ORIG;m.D_ORIG=sparse.csr_matrix(old.shape);ablated=m.DescendingPathway('flywire').transform(inputs);m.D_ORIG=old
assert np.all(ablated==0),'descending output must depend on CX→descending edges'
m.inputs=lambda positions,*a,**kw:np.zeros((len(positions),54))
for kind in ('flywire','shuffled','cx','raw'):
 hits,n=m.run(901,kind,0,0);assert hits==0,(kind,hits,n)
print('PASS: graph dimensions, finite activity, CX→descending ablation and no-signal motion guard')
