"""Focused integrity checks for the model's behavior, not validation of flight."""
import numpy as np
import validate_pathway as pathway

expected=[((54,4296),10537),((4296,96),18124),((96,2878),246),((2878,2878),71468)]
for matrix,(shape,edges) in zip(pathway.original,expected):
 assert matrix.shape==shape and matrix.nnz==edges
rng=np.random.default_rng(8);inputs=rng.uniform(0,1,(2,54))
a=pathway.Pathway('flywire').transform(inputs);b=pathway.Pathway('shuffled').transform(inputs)
assert a.shape==(2,2878) and np.isfinite(a).all() and np.any(a!=b)
assert np.all(pathway.Pathway('flywire').transform(np.zeros((1,54)))==0),'no-input graph must not generate artificial activity'
pathway.inputs=lambda positions,*args,**kwargs:np.zeros((len(positions),54))
for kind in ('flywire','shuffled','raw'):
 success,total=pathway.run(601,kind,0,0)
 assert success==0,(kind,success,total)
print('PASS: graph dimensions, finite activity, shuffled distinction, and no-signal motion guard')
