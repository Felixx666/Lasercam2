"""
copied actually utelized functions from modules/generaltools.py
"""
import numpy as np

from .vectorize import eval_iterated
from .baslercam_basemath import divide0

def fwhm(x, y, frac=0.5):
    """Calculate FWHM or FW at given fraction."""
    l,r = peak_crossings(x, y, frac=frac)
    fw = np.abs(r-l)
    try:
        l,r = peak_crossings(x, y, frac=frac)
        # l, r = peak_crossings_1D(x, y, frac=frac)
        fw = np.abs(r-l)
    except:
        fw = np.nan
        
    return fw

def peak_crossings(x,y,frac=0.5,axis=None,ym=None):
    if axis is None:
        axis=last_axis(x)
    if ym is None:
        return eval_iterated(lambda x,y:peak_crossings_1D(x,y,frac),(x,y),vec_dims=[axis])
    else:
        return eval_iterated(lambda x,y,ym:peak_crossings_1D(x,y,frac,ym),(x,y,ym),vec_dims=[axis])

def last_axis(a):
    """Negative index of last nonsingleton axis of an array
        e.g. if a has shape (1,3,4,1) then last_axis(a) returns -2"""
    return np.nonzero(np.array(a.shape)!=1)[0][-1]-a.ndim

def line_two_points(x1, y1, x2, y2, x):
    # In case of x is uint:
    x = float(x)
    x1 = float(x1)
    x2 = float(x2)
    y1 = float(y1)
    y2 = float(y2)
    return divide0(y1 * (x2 - x)+ y2 *(x - x1), x2 - x1, float('nan'))

def peak_crossings_1D(x, y, frac=0.5, ym=None):
    """
    Args:
        x: increasing array
        y: function sampled at x
        ym: if supplied, use as maximum instead
    """
    x=np.asarray(x)
    y=np.asarray(y)
    im=y.argmax()
    if ym is None:
        ym=y[im]
    yc=ym*frac
    # after
    ais=im+(y[im:]<yc).nonzero()[0]
    if len(ais)==0:
        ai=len(x)-1#x[-1]
    else:
        ai=ais[0]
        #a=x[ai]-x[ai-1]
    a=line_two_points(y[ai-1],x[ai-1],y[ai],x[ai],yc)
    # before
    bis=im-(y[im::-1]<yc).nonzero()[0]
    if len(bis)==0:
        bi=0
    else:
        bi=min(bis[0],len(x)-2)
    b=line_two_points(y[bi],x[bi],y[bi+1],x[bi+1],yc)
    return b,a

