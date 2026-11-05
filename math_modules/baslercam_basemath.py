"""
copied over actually utelized functions from mathx/mathx.py
"""
import numpy as np

def divide0(a, b, result=0):
    """Division with quotient=result when divisor is zero.
    http://stackoverflow.com/questions/26248654/numpy-return-0-with-divide-by-zero
    """
    with np.errstate(divide='ignore', invalid='ignore'):
        c = np.asarray(np.true_divide( a, b ))
        c[ ~ np.isfinite( c )] = result  # -inf inf NaN
    return c

def moment(x,f,n,nrm_fac=None,axis=None):
    """sum[x^n*f]/nrm_fac
    nrm_fac defaults to sum(f)."""
    if nrm_fac is None:
        nrm_fac=f.sum(axis,keepdims=True)
    return squeeze_leading(divide0((x**n*f).sum(axis,keepdims=True),nrm_fac))

def squeeze_leading(x):
    """Squeeze leading singleton dimensions."""
    x=np.asarray(x)
    n=next((n for n in range(x.ndim) if x.shape[n]>1),x.ndim)
    x=np.squeeze(x,tuple(range(n)))
    if x.ndim==0:
        x=x.item()
    return x


if __name__ == '__main__':
    x = np.float64(0.1353352832366127)
    x1 = np.int64(1)
    x2 = np.int64(0)
    y1 = np.int64(450)
    y2 = np.int64(451)
    print("x: ", type(x))
    print("x1: ", type(x1))
    print("x2: ", type(x2))
    print("y1: ", type(y1))
    print("y2: ", type(y2))
    print(divide0(y1 * (x2 - x)+ y2 *(x - x1), x2 - x1, float('nan')))