"""Opt-in Numba backend. No import cost in the default NumPy path."""
from functools import lru_cache
import numpy as np

def weighted4(palette,indices,weights):
    dst=np.empty((len(indices),4,4),np.float64)
    for i in range(len(indices)):
        for row in range(4):
            for col in range(4):
                x=0.
                for k in range(4):
                    x+=palette[indices[i,k],row,col]*weights[i,k]
                dst[i,row,col]=x
    return dst

@lru_cache(1)
def compiled():
    from numba import njit
    return njit(cache=True)(weighted4)

def skin_matrices(palette,indices,weights,jit):
    if jit:return compiled()(palette,indices,weights)
    return sum(palette[indices[:,k]]*weights[:,k,None,None] for k in range(4))