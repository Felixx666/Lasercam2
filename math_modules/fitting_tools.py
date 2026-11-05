"""
Contains Functions to be fit, including multipeak variants of those functions
and the implementation of method that does the fit using scipy.optimize

Finally some useful tools for binning, converting and statistic evaluation

Created on Tue Mar 24 12:49:08 2020

@author: Robin vdNeut
"""
import numpy as np
from scipy.optimize import curve_fit
from scipy.ndimage import gaussian_filter1d

from . import baslercam_basemath as mx

tp=2*np.pi
r2p=np.sqrt(2*np.pi)

#-----------------------------found parts of this online---------------------------------------------------
#https://scipython.com/blog/non-linear-least-squares-fitting-of-a-two-dimensional-data/

# Our function to fit is going to be a sum of two-dimensional Gaussians
def gaussian2d(x1, x2, amp, cen1, cen2, sig1, sig2, cor):
    #norming with  1/(tp*sig1*sig2*np.sqrt(1-cor)) is unneccessary. Then amp would be the integral, not the maximum
    return amp * np.exp( -(((x1-cen1)/sig1)**2 + ((x2-cen2)/sig2)**2 + (2*cor*(x1-cen1)*(x2-cen2)/(sig1*sig2)))/(2*(1-cor)))
def gaussian2d_uncor(x1, x2, amp, cen1, cen2, sig1, sig2):
    #to norm the integral could use 1/(tp*sig1*sig2)
    return amp * np.exp( -(((x1-cen1)/sig1)**2 +((x2-cen2)/sig2)**2)/2)
    #originally: return amp * np.exp( -((x1-cen1)/sig1)**2 -((x2-cen2)/sig2)**2)
def gaussian2d_circ(x1, x2, amp, cen1, cen2, sig):
    #to norm the integral could use 1/(tp*sig**2)
    return amp * np.exp( -((x1-cen1)**2 +(x2-cen2)**2)/(2*sig**2))
def gaussian(x, amp, cen, sig):
    """Compute Gaussian; if sig=0, returns amp at x==cen, else 0."""
    # ensure array for uniform handling
    x_arr = np.array(x, copy=False)
    if sig == 0:
        # scalar case
        if np.isscalar(x_arr):
            return amp if x_arr == cen else 0.0
        # array case: amp where x==cen, zero elsewhere
        out = np.zeros_like(x_arr, dtype=float)
        out[x_arr == cen] = amp
        return out
    # normal Gaussian
    return amp * np.exp(-0.5 * ((x_arr - cen) / sig) ** 2)

def kaustik(z, waist, zfocus, zlength):
    return waist*np.sqrt(1+((z-zfocus)/zlength)**2)


# This is the callable that is passed to curve_fit. M is a (2,N) array
# where N is the total number of data points in Z, which will be ravelled
# to one dimension.
def multiGaussian2d(x, *args):
    x1, x2 = x
    arr = np.zeros(x1.shape)
    if len(args)%6 == 1:
        arr += args[-1]
        args = args[:-1]
    elif len(args)%6 != 0:
        raise TypeError('Wrong number of arguments passed. Got %i, but expected multiple of 6 (or +1 for y-axis itercept)'%len(args))
    #print('multiGaussian build image where x1 =', x1[0:10],', x2 =',x2[195:205])
    for i in range(len(args)//6):
       arr += gaussian2d(x1, x2, *args[i*6:i*6+6])
    return arr
def multiGaussian2d_uncor(x, *args):
    x1, x2 = x
    arr = np.zeros(x1.shape)
    if len(args)%5 == 1:
        arr += args[-1]
        args = args[:-1]
    elif len(args)%5 != 0:
        raise TypeError('Wrong number of arguments passed. Got %i, but expected multiple of 5 (or +1 for y-axis itercept)'%len(args))
    #print('multiGaussian build image where x1 =', x1[0:10],', x2 =',x2[195:205])
    for i in range(len(args)//5):
       arr += gaussian2d_uncor(x1, x2, *args[i*5:i*5+5])
    return arr
def multiGaussian2d_circ(x, *args):
    x1, x2 = x
    arr = np.zeros(x1.shape)
    if len(args)%4 == 1:
        arr += args[-1]
        args = args[:-1]
    elif len(args)%4 != 0:
        raise TypeError('Wrong number of arguments passed. Got %i, but expected multiple of 4 (or +1 for y-axis itercept)'%len(args))
    #print('multiGaussian build image where x1 =', x1[0:10],', x2 =',x2[195:205])
    for i in range(len(args)//4):
       arr += gaussian2d_circ(x1, x2, *args[i*4:i*4+4])
    return arr
def multiGaussian(x, *args):
    arr = np.zeros(len(x))
    if len(args)%3 == 1:
        arr += args[-1]
        args = args[:-1]
    elif len(args)%3 != 0:
        raise TypeError('Wrong number of arguments passed. Got %i, but expected multiple of 3 (or +1 for y-axis itercept)'%len(args))
    #print('multiGaussian build image where x =', x[0:10])
    for i in range(len(args)//3):
        arr += gaussian(x, *args[i*3:i*3+3])
    return arr

def gaussFit2d(x1, x2, ydata, guess, freedom=5, maxDim=None, bounds=None, sigma=None):
    '''
    Fits a given number and type of gaussians to an image.

    Parameters
    ----------
    x1 : range
        indices along x-axis.
    x2 : range
        indices along y-axes.
    ydata : numpy.ndarray
        The image to fit. Must be 2-dimensional.
    guess : list of float
        the inicial guess for the parameters to fit. This also defines how many
        gaussians will be fit to the image. len(guess) must be a multiple of
        freedom, because ist will fit len(guess)/freedom gaussians.
        One additional parameter can be passed as y-axis intercept.
        Pass in order (amp, x0, y0, sx, [sy, [cor,]] [amp, x0, ...] ... [y-ai])
    freedom : int, optional
        Numbers of degrees of freedom for each gaussian. It can be 4, 5 or 6,
        the default is 5.
        4 : circular gaussians, equal standard deviations for both axes
        5 : uncorrallated fits, the ellipse has horizontal or vertical halfaxes
        6 : correllated fits, elliptic gaussians, with any orientation
    maxDim : (int,int), optional
        Maximum image size to fit. Fitting too large images with a lot degrees
        of freedom can quickly cause runtime problems. This option reduces the
        images size to a maximum by binning. As this means loss of accurracy,
        consider slicing the image to the most interesting part.
    bounds : 2-tuple of array_like, optional
        Lower and upper bounds on parameters. Defaults to no bounds. Each
        element of the tuple must be either an array with the length equal to
        the number of parameters, or a scalar (in which case the bound is taken
        to be the same for all parameters.) Use np.inf with an appropriate sign
        to disable bounds on all or some parameters.
    sigma : arraylike, optional
        relative uncertaincy of image value. This defines how accurate the fit
        must be to be acceptable. Defaults to an array 0.1 like [.1,.1,...]
        
    Raises
    ------
    ValueError
        When freedom has any other value than 4, 5 or 6.

    Returns
    -------
    list of float
        The best fitting parameters in the same order as passed.

    '''
    lx, ly = ydata.shape
    if maxDim is not None:
        binx, biny = 1, 1
        if type(maxDim) is tuple:
            xMax, yMax = maxDim
            if lx > xMax:
                binx = int(np.ceil(lx/xMax))
            if ly > yMax:
                biny = int(np.ceil(ly/yMax))
        elif type(maxDim) is int and lx*ly > maxDim:
            binx = int(np.ceil(np.sqrt(lx*ly/maxDim)))
            binx = biny
        if binx*biny!=1:
            ydata = binning(ydata, (biny, binx))
            x1 = x1[:(lx//binx) * binx].reshape(-1, binx).mean(axis=1)
            x2 = x2[:(ly//biny) * biny].reshape(-1, biny).mean(axis=1)
            #print('binned image by factors',binx,biny)
        
    X1, X2 = np.meshgrid(x2, x1)
    xdata = np.vstack((X1.ravel(), X2.ravel()))
    if sigma is None:
        sigma = np.zeros(ydata.size)+0.02
    elif type(sigma) is int:
        sigma = np.zeros(ydata.size)+sigma
    n = len(guess)//freedom
    min1 = 2*min(x1)-max(x1)
    min2 = 2*min(x2)-max(x2)
    max1 = 2*max(x1)-min(x1)
    max2 = 2*max(x2)-min(x2)
    #print('binned:', xdata)
    #print('foot shape:', xdata[0].shape,xdata[0].shape)
    #print('image shape:', ydata.shape)
    if freedom==4:
        if len(guess)%freedom==0:
            bounds = ([0,min1,min2,0]*n,
                      [np.inf,max1,max2,max(max(x1),max(x2))]*n)
        elif len(guess)%freedom==1:
            bounds = ([0,min1,min2,0]*n+[0],
                      [np.inf,max1,max2,max(max(x1),max(x2))]*n+[np.inf])
        fit, cov = curve_fit(multiGaussian2d_circ, xdata, ydata.ravel(), p0=guess, sigma=sigma, bounds=bounds)
    elif freedom==5:
        if len(guess)%freedom==0:
            bounds = ([0,min1,min2,0,0]*n,
                      [np.inf,max1,max2,max(x1),max(x2)]*n)
        elif len(guess)%freedom==1:
            bounds = ([0,min1,min2,0,0]*n+[0],
                      [np.inf,max1,max2,max(x1),max(x2)]*n+[np.inf])
        fit, cov = curve_fit(multiGaussian2d_uncor, xdata, ydata.ravel(), p0=guess, sigma=sigma, bounds=bounds)
    elif freedom==6:
        if len(guess)%freedom==0:
            bounds = ([0,min1,min2,0,0,-1]*n,
                      [np.inf,max1,max2,max(x1),max(x2),1]*n)
        elif len(guess)%freedom==1:
            bounds = ([0,min1,min2,0,0,-1]*n+[0],
                      [np.inf,max1,max2,max(x1),max(x2),1]*n+[np.inf])
        else:
            raise Exception('guess and degrees of freedon cause trouble: Got len(guess)=%i and freedom=%i'%(len(guess), freedom))
        fit, cov = curve_fit(multiGaussian2d, xdata, ydata.ravel(), p0=guess, sigma=sigma, bounds=bounds)
    else:
        raise ValueError('The gaussian to fit must have 4, 5 or 6 degrees of freedom each, instead got freedom='+str(freedom))
    #print('fitting to image of size', ydata.shape)
    #print('meshgrid size', len(x1), len(x2))
    #print('fitted %ix%i = %i Param. Took %i calls.'%(len(guess)//freedom,freedom,len(guess),i))
    return fit

def gaussFitAx(xdata, ydata, guess, bounds=None, sigma=None):
    '''
    Fits a given number and type of gaussians to data.

    Parameters
    ----------
    xdata : arraylike
        sampling base.
    ydata : arraylike
        Distribution to be fit, sampled at xdata.
    guess : list of float
        the inicial guess for the parameters to fit. This also defines how many
        gaussians will be fit to the image. len(guess) must be a multiple of 3,
        because ist will fit len(guess)/3 gaussians. One additional parameter 
        can be passed as y-axis intercept.
        Pass in order (amp, cen, sdev, [amp, cen, sdev,] ... [y-ai])
    bounds : 2-tuple of array_like, optional
        Lower and upper bounds on parameters. Defaults to no bounds. Each
        element of the tuple must be either an array with the length equal to
        the number of parameters, or a scalar (in which case the bound is taken
        to be the same for all parameters.) Use np.inf with an appropriate sign
        to disable bounds on all or some parameters.
    sigma : arraylike, optional
        relative uncertaincy of image value. This defines how accurate the fit
        must be to be acceptable. Defaults to an array 0.1 like [.1,.1,...]

    Returns
    -------
    list of float
        The best fitting parameters in the same order as passed.

    '''
    if sigma is None:
        sigma = np.zeros(ydata.size)+0.1
    n = len(guess)//3
    if len(guess)%3==0 and bounds is None:
        bounds = ([0,2*min(xdata)-max(xdata),0]*n,
                      [np.inf,2*max(xdata)-min(xdata),max(xdata)]*n)
    elif len(guess)%3==1 and bounds is None:
        bounds = ([0,2*min(xdata)-max(xdata),0]*n+[0],
                      [np.inf,2*max(xdata)-min(xdata),max(xdata)]*n+[np.inf])
    elif bounds is None:
        raise TypeError('Wrong number of arguments passed. Got %i, but expected multiple of 3 (or +1 for y-axis itercept)'%len(guess))
    
    #try:
    fit, cov = curve_fit(multiGaussian, xdata, ydata.ravel(), p0=guess, sigma=sigma, bounds=bounds)
    return fit
    #except ValueError as e:
    #    print(e)
    #    #print("ValueError: `x0` is infeasible.")
    #    print(guess, 'must be in', bounds)
    #    return guess

def brutalGaussian(xdata, ydata, xy=None, name=None):
    '''
    Creates a gaussian idealisation from statistic moments without fitting.

    Parameters
    ----------
    xdata :1dArray
        Sampling base.
    ydata : 1dArray
        Distribution sampled at xdata.
    xy : any type, optional
        Not used, just for compatibility. The default is None.
    name : any type, optional
        Not used, just for compatibility. The default is None.

    Returns
    -------
    TYPE
        DESCRIPTION.

    '''
    mean = arithmetic(xdata, ydata)
    return gaussian(xdata, max(ydata), mean, stdDev(xdata, mean, ydata))


def kaustikFit(zdata, xdata, ydata=None, focal=200, zOffset=0, guess=None, bounds=None, xsigma=None, ysigma=None):
    '''
    Fits the width of a caustic waist over propagation

    Parameters
    ----------
    zdata : 1dArray
        sampling base.
    xdata : 1dArray
        Beam Width sampled at zdata.
    ydata : 1dArray, optional
        Beam Width (second dimension) sampled at zdata. The default is None.
    focal : float, optional
        Focal length of the used lense. The default is 200.
    zOffset : float, optional
        The default is 0.
    guess : list, optional
        Initial guess for fitting parameters. [width, position, length] of the
        waist. The default is [1, zOffset, 0].
    bounds : (list, list), optional
        Bounds for fit Params. The default is None.
    xsigma : Type, optional
        DESCRIPTION. The default is None.
    ysigma : TYPE, optional
        DESCRIPTION. The default is None.

    Returns
    -------
    fit : list
        optimal Parameters.

    '''
    if ydata is not None:
        xdata = np.hstack((xdata, ydata))
        zdata = np.hstack((zdata, zdata))
    if xsigma is None:
        xsigma = np.zeros(xdata.size)+0.1
    if ysigma is not None:
        xsigma = np.hstack((xsigma, ysigma))
    if guess is None:
        guess = [1, zOffset, 0]
    if bounds is None:
        bounds = ([0, min(zdata)-focal/2, 0], [np.inf, max(zdata)+focal/2, 2*focal])
    fit, cov = curve_fit(kaustik, zdata, xdata, p0=guess, sigma=xsigma, bounds=bounds)
    return fit


def arithmetic(x, y):
    return mx.moment(x, y, 1)

def geometric(x, y):
    x.astype(np.float64)
    return np.prod((x**mx.divide0(1, sum(y)))**y)

def harmonic(x,y):
    return mx.divide0(sum(y), sum(mx.divide0(y, x)))

def stdDev(x, x0, y):
    #looking for the complex number
    #print(x-x0, y)
    #print((x-x0)**2, y)
    #stuff = mx.moment(x-x0, y, 2)
    #print(type(x-x0), type(y))
    #print(stuff.shape)
    #print(type(stuff), stuff)
    return mx.moment(np.asarray(x-x0,np.float32), y, 2)**0.5

def toFWHM(sigma):
    return 2.354820045030949382023138652919399275494771378771641077045*sigma
def toSigma(FWHM):
    return 0.424660900144009521360751417051444809857570546892176971430*FWHM

def covariance(image, cam_x, cam_y, mx, my):
    x = np.asarray(cam_x, dtype=float)-mx
    y = np.asarray(cam_y, dtype=float)-my
    y, x = np.meshgrid(y,x)
    #print(x,y)
    print(image.shape)
    print(x.shape)
    print(y.shape)
    return np.sum(x*y*image)/image.sum()

# correlation coefficient:
# np.corrcoef(image) doesnt work well for weighted stuff like image
# better use cov/(sigx*sigy)

def unbin(fitParam, freedom, binx, biny):
    '''might be useful to calculate some real values from fitParam
    '''
    if binx*biny==1:
        return fitParam
    n = len(fitParam)//freedom
    yAx = len(fitParam)%freedom
    if freedom==4:
        if yAx==0:
            return np.multiply(fitParam, [1,binx,binx,binx]*n)
        if yAx==1:
            return np.multiply(fitParam, [1,binx,binx,binx]*n+[1])
        else:
            raise TypeError('fitParam has invalid length: Got %i but expected n*%i(+1)'%(len(fitParam),freedom))
    if freedom==5:
        if yAx==0:
            return np.multiply(fitParam, [1,binx,biny,binx,biny]*n)
        if yAx==1:
            return np.multiply(fitParam, [1,binx,biny,binx,biny]*n+[1])
        else:
            raise TypeError('fitParam has invalid length: Got %i but expected n*%i(+1)'%(len(fitParam),freedom))
    if freedom==6:
        if yAx==0:
            return np.multiply(fitParam, [1,binx,biny,binx,biny,1]*n)
        if yAx==1:
            return np.multiply(fitParam, [1,binx,biny,binx,biny,1]*n+[1])
        else:
            raise TypeError('fitParam has invalid length: Got %i but expected n*%i(+1)'%(len(fitParam),freedom))
    else:
        raise ValueError('The gaussian to fit must have 4, 5 or 6 degrees of freedom each, instead got freedom='+str(freedom))

def binning(image, binsize, average=True, imageCo=True):
    '''
    Reduces the resolution of an image (or matrix) by averaging or summing over
    equal sets of pixels (or entries). The margins of the image might be cut
    off, when the number of bins is not a devider of the length along an axis.

    Parameters
    ----------
    image : numpy.ndarray
        Must be a 2D Array.
    binsize : int or (int,int)
        The size of the bins in each direction.
    average : boolean, optional
        if True, the bins will be found by averaging, else by summing over its
        content.
    imageCo : boolean, optional
        if True, the coordinates given in binsize will be interpreted as
        cartesian coordinates (x,y) , else as matrix indices (i,j). This
        changes the order, because (x,y) = (j,i)

    Returns
    -------
    binned : numpy.ndarray
        Binned Array. Will be 2D again, but with reduced resolution.
    '''
    if type(image) is list:
        image = np.asarray(list)
    if type(binsize) is tuple:
        if imageCo:
            by, bx = binsize
        else:
            bx, by = binsize
    else:
        bx = binsize
        by = binsize
    lx, ly = image.shape
    image = image[:(lx//bx) * bx, :(ly//by) * by].reshape(lx//bx, bx, ly//by, by).sum(axis=(1,3))
    if average:
        return image/(bx*by)
    return image

def lowPass(data, sigma):
    '''
    applies a gaussian low pass filter to given data

    Parameters
    ----------
    time : list of float
        the basis values. Has no impact at the moment, because it works over indices.
        Ideally weighting function shoud be over time.
    data : list of float
        data to be flattened by the low pass.
    sigma : int
        width of the gaussian impulse response in units of indices.

    Returns
    -------
    lp : list of float
        Flattened data.
    slp : list offloat
        Weighted standard deviation of single data point from flattened data.
    '''
    data = np.asarray(data)
    lp = np.asarray(gaussian_filter1d(data, sigma))
    slp = np.sqrt((8*sigma+1)/(8*sigma)*gaussian_filter1d((data-lp)**2, sigma))
    return lp, slp

testim = np.asarray([[11,12,13,14,15],[21,22,23,24,25],[31,32,33,34,35],[41,42,43,44,45],[51,52,53,54,55],[61,62,63,64,65]])
