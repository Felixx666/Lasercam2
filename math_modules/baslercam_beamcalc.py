"""
"""
from dataclasses import dataclass, field
import numpy as np
from enum import Enum, auto
from typing import Callable

from .baslercam_math import fwhm as FWHM
from .baslercam_basemath import moment as Moment
from . import fitting_tools as ft


"""
direct measure settings
"""
class CenterMethod(Enum):
    """enum providing methods to calculate the beams center position

    maximum_marginal: get the position of the maximal value along the marginals
    maximum_image: get the position of the maximal value withing the image
    moment_1: get the marginals first arrithmetic moment
    """
    maximum_marginal = auto()
    maximum_image = auto()
    moment_1 = auto()


class WidthMethod(Enum):
    """enum providing methods to calculate beam width

    moment_2_4_sigma: use 4 times the second arrimetic moment (4 sigma)
    moment_2_1_sigma: use the second arrithmetic moment (sigma)
    FWHM: use the full width at half maximum method
    over_e_2: use the e^-1 method
    knive_edge_86: use the knive edge method to calculate 86% of beam intensity
    """
    moment_2_4_sigma = auto()
    moment_2_1_sigma = auto()
    FWHM = auto()
    over_e_2 = auto()
    knive_edge_86 = auto()


@dataclass
class DirectMeasureSettings:
    """settings to directly measure beam values

    global_values (bool): uses image values if `True`, marginals values if `False`
    center_method (CenterMethod): enum telling requested method to calculate beam center
    width_method (WidthMethod): enum telling requested method to calculate beam width
    """
    global_values: bool = True
    center_method: CenterMethod = CenterMethod.maximum_marginal
    width_method: WidthMethod = WidthMethod.over_e_2


"""
marginal fit settings
"""
@dataclass
class MarginalFitSettings:
    """settings for maginal (1D) fit process

    n_*_peaks (int>0): number of peaks along vertical (v) or horizontal (h) axis
    offset (bool): adds a y axis intercept value to be fitted if `True`
    fit_*_buffer (list[numbers]): buffer used to memorice last fit values to be used as a guess for next fit
    reset_fit (bool): resets `fit_*_buffer` if `True` in next run
    """
    n_v_peaks: int = 1
    n_h_peaks: int = 1
    offset: bool = True
    fit_x_buffer: list[float] = None
    fit_y_buffer: list[float] = None
    reset_fit: bool = True


"""
2D fit settings
"""
class Fit2DFreedoms(Enum):
    """enum providing different degrees of freedom for the 2D fit

    circular_4: fits circular gaussian (4 degrees of freedom)
    uncorr_5: fits uncorrelated gaussian (5 degrees of freedom) (gaussian aling along axis)
    corr_6: fits correlated gaussian (6 degrees of freedom) (gaussian in any orientation)
    """
    circular_4 = auto()
    uncorr_5 = auto()
    corr_6 = auto()


@dataclass
class Fit2DSettings:
    """ settings for the 2D fit process

    n (int>0): number of peaks to be fit
    freedoms (Fit2DFreedoms): enum telling number of degree of freedoms to use for the fit
    offset (bool): add a y axis intercept value to the fit
    fit_buffer (list[number]): buffer used to memorice last fit values to be used as a guess for next fit values
    reset_fit (bool): resets `fit_buffer` if `True` in next run
    """
    n_peaks: int = 1
    freedoms: Fit2DFreedoms = Fit2DFreedoms.corr_6
    offset: bool = True
    fit_buffer: list[float] = None
    reset_fit: bool = True


"""
beam calc settings
"""
class PeakDetectionMethod(Enum):
    """enum providing the different methods to parametrice a beam

    direct_measure: directly measure values
    marginal_fit: fit gaussian to marginals (1D)
    fit_2d: fit gaussian to image (2D)
    """
    direct_measure = auto()
    marginal_fit = auto()
    fit_2d = auto()


@dataclass
class PeakDetectionSettings:
    """settings for the whole beam calculaion process

    detection_method: enum telling which method to use to determine beam parameters
    detection_settings: union giving the settings corresponding to the desired method
    width_display_settings: format in which to display the calculated width values
    """
    detection_method: PeakDetectionMethod = PeakDetectionMethod.direct_measure
    detection_settings: ... = field(default_factory = lambda: DirectMeasureSettings())
    width_display_settings: WidthMethod = WidthMethod.over_e_2


@dataclass
class FitSignals:
    """storage for getter and setter of peakdetection setting, as well as storage to make enums available at other levels
    """
    get_settings : Callable[[], PeakDetectionSettings]
    set_settings : Callable[[PeakDetectionSettings], any]
    _detectionSettings : PeakDetectionSettings = PeakDetectionSettings
    _detectionMethods : PeakDetectionMethod = PeakDetectionMethod
    _centerMethods : CenterMethod = CenterMethod
    _widthMethods : WidthMethod = WidthMethod
    _directMeasureSetting : DirectMeasureSettings = DirectMeasureSettings
    _1DFitSettings : MarginalFitSettings = MarginalFitSettings
    _2DFitSettings : Fit2DSettings = Fit2DSettings
    _2DFitFreedoms : Fit2DFreedoms = Fit2DFreedoms


"""
beam geometry functions
"""
class BeamGeometry():
    """
    class providing several usefull functions and remebering settings for beam calculations

    main function to use: calc_beam
    rest are helper functions to structure the calculation depending on settings
    """

    def __init__(self, callback=None):
        """
        callback shall be a function to recive string messages for display, if None prints to terminal instead
        """
        self.callback = callback
        self.settings = PeakDetectionSettings()
        self._signals = FitSignals(
                get_settings = lambda: self.settings,
                set_settings = self._set_settings)

    def _set_settings(self, settings):
        """_set_settings.

        Parameters
        ----------
        settings :
            settings
        """
        self.settings = settings
        return settings

    def _get_signals(self):
        return self._signals

    def _reset_fit(self):
        #TODO
        pass

    def calc_beam(self, image, marg_x, marg_y, settings=None):
        """performs all beam calculations by calling corresponding functions.

        Parameters
        ----------
        image : 2D array
            image to perform calculation on
        marg_x :
            marginal along x axis to be used (for nonglobal values)
        marg_y :
            marginal along y axis to be used (for nonglobal values)
        settings : Optional, PeakDetectionSettings
            settings to be used during the calculation process, uses own internal settings if `None`

        Returns
        ------
        cen_x : number
            calculated beam center position along x axis
        cen_y : number
            calculated beam center position along y axis
        cen_meth : str
            method used to calculate beam center (for printout)
        width_x : number
            calculated beam width along x axis
        width_y : number
            calculated beam width along y axis
        width_method : str
            method used to calculate beam width (for printout)
        d_width_x : number
            beam width along x axis to display (calculated from `width_x` assuming perfect gaussian)
        d_width_y : number
            beam width along y axis to display (calculated from `width_y` assuming perfect gaussian)
        d_width_meth : str
            method for the displayed beam width (for printout)
        fit_x : array
            fitted marginal values along x axis (brutal gaussian unless 1D fit is performed)
        fit_y : array
            fitted marginal values along y axis (brutal gaussian unless 1D fit is performed)
        fit_img : Optional, 2D array
            fitted image values (2D fit only)
        """
        if settings is None:
            settings = self.settings
        if settings.detection_method is PeakDetectionMethod.direct_measure:
            cen_x, width_x, cen_y, width_y, cen_meth, width_meth =\
                  self.directly_measure_values(image, marg_x, marg_y,
                                                settings.detection_settings)
            fit_x = ft.brutalGaussian(np.arange(len(marg_x)), marg_x)
            fit_y = ft.brutalGaussian(np.arange(len(marg_y)), marg_y)
            fit_img = None
            (d_width_x, d_width_y), d_width_meth =\
                  self.convert_to_display_method(np.array((width_x, width_y)),
                            settings.detection_settings.width_method, 
                            settings.width_display_settings)
        elif settings.detection_method is PeakDetectionMethod.marginal_fit:
            cen_x, cen_y, width_x, width_y, fit_x, fit_y =\
                self.fit_marginals(marg_x, marg_y, settings.detection_settings)
            fit_img = None
            cen_meth = "1D fit"
            width_meth = "1D fit 1\u03c3"
            (d_width_x, d_width_y), d_width_meth =\
                self.convert_to_display_method(np.array((width_x, width_y)),
                                            WidthMethod.moment_2_1_sigma,
                                            settings.width_display_settings)
        elif settings.detection_method is PeakDetectionMethod.fit_2d:
            cen_x, cen_y, width_x, width_y, fit_img =\
                  self.fit_image(image, settings.detection_settings)
            fit_x = None#ft.brutalGaussian(np.arange(len(marg_x)), marg_x)
            fit_y = None#ft.brutalGaussian(np.arange(len(marg_y)), marg_y)
            cen_meth = "2D fit"
            width_meth = "2D fit 1\u03c3"
            (d_width_x, d_width_y), d_width_meth =\
                self.convert_to_display_method(np.array((width_x, width_y)),
                    WidthMethod.moment_2_1_sigma,
                    settings.width_display_settings)
        else:
            raise ValueError(
                f"Unknow peak detection method {settings.detection_method}")
            cen_x, cen_y, cen_meth, width_x, width_y, width_meth,\
                fit_x, fit_y, fit_img = 0, 0, "None", 0, 0, "None",\
                    np.zeros(len(marg_x)), np.zeros(len(marg_y)), None

        return cen_x, cen_y, cen_meth, width_x, width_y, width_meth,\
            d_width_x, d_width_y, d_width_meth, fit_x, fit_y, fit_img

    def get_beamcalc_settings(self):
        """gets the currently used beamcalc settings

        Returns
        -------
        settings : PeakDetectionSettings
            currently used detection and calculation settings
        """
        return self.settings

    def change_beamcalc_settings(self, method = None, method_settings = None, width_display = None):
        """change beamcalc settings, all parameters are otional and not chainged if `None`

        Parameters
        ----------
        method : optional, PeakDetectionMethod
            select method to calculate peak with
        method_settings : optional, [DirectMeasureSettings | MarginalFitSettings | Fit2DSettings]
            settings for the selected `method`, fails if wrong settings are passed
        width_display : optional, WidthMethod
            set method to display beam width as

        Returns
        -------
        settings : PeakDetectionSettings
            currently used detection and calculation settings
        """
        if method_settings is None:
            method_settings = self.settings.detection_settings
        if type(width_display) is WidthMethod:
            self.settings.width_display_settings = width_display
        if method is PeakDetectionMethod.direct_measure and type(method_settings) is type(DirectMeasureSettings):
            self.settings.detection_method = method
            self.settings.detection_settings = method_settings
        return self.settings

    def convert_to_display_method(self, values, calc_method, display_method):
        """converts calculated beam width values to requested display width values (assuming gaussian)

        Parameters
        ----------
        values : number or array
            values to be converted
        calc_method : WidthMethod
            method used to calculate
        display_method : WidthMethod
            requested method to display

        Returns
        -------
        dispay_values : type of `values`

            values to be displayed
        d_width_meth : str
            string of the used display method
        """
        if display_method is WidthMethod.moment_2_1_sigma:
            if calc_method is WidthMethod.moment_2_1_sigma:
                dispay_values = values
            elif calc_method is WidthMethod.FWHM:
                dispay_values = values / (2*np.sqrt(2*np.log(2)))
            elif calc_method is WidthMethod.moment_2_4_sigma or calc_method is WidthMethod.over_e_2 or calc_method is WidthMethod.knive_edge_86:
                dispay_values = values / 4
            else:
                raise ValueError(f"Unknown used calculation method {calc_method}")
            d_width_meth = "2. moment 1\u03c3"

        elif display_method is WidthMethod.moment_2_4_sigma:
            if calc_method is WidthMethod.moment_2_1_sigma:
                dispay_values = 4 * values
            elif calc_method is WidthMethod.FWHM:
                dispay_values = 4 * values / (2*np.sqrt(2*np.log(2)))
            elif calc_method is WidthMethod.moment_2_4_sigma or calc_method is WidthMethod.over_e_2 or calc_method is WidthMethod.knive_edge_86:
                dispay_values = values
            else:
                raise ValueError(f"Unknown used calculation method {calc_method}")
            d_width_meth = "2. moment 4\u03c3"

        elif display_method is WidthMethod.FWHM:
            if calc_method is WidthMethod.moment_2_1_sigma:
                dispay_values = (2*np.sqrt(2*np.log(2))) * values
            elif calc_method is WidthMethod.FWHM:
                dispay_values = values
            elif calc_method is WidthMethod.moment_2_4_sigma or calc_method is WidthMethod.over_e_2 or calc_method is WidthMethod.knive_edge_86:
                dispay_values = (2*np.sqrt(2*np.log(2))) * values / 4
            else:
                raise ValueError(f"Unknown used calculation method {calc_method}")
            d_width_meth = "FWHM"

        elif display_method is WidthMethod.over_e_2:
            if calc_method is WidthMethod.moment_2_1_sigma:
                dispay_values = 4 * values
            elif calc_method is WidthMethod.FWHM:
                dispay_values = 4 * values / (2*np.sqrt(2*np.log(2)))
            elif calc_method is WidthMethod.moment_2_4_sigma or calc_method is WidthMethod.over_e_2 or calc_method is WidthMethod.knive_edge_86:
                dispay_values = values
            else:
                raise ValueError(f"Unknown used calculation method {calc_method}")
            d_width_meth = "e^-2"

        elif display_method is WidthMethod.knive_edge_86:
            if calc_method is WidthMethod.moment_2_1_sigma:
                dispay_values = 4 * values
            elif calc_method is WidthMethod.FWHM:
                dispay_values = 4 * values / (2*np.sqrt(2*np.log(2)))
            elif calc_method is WidthMethod.moment_2_4_sigma or calc_method is WidthMethod.over_e_2 or calc_method is WidthMethod.knive_edge_86:
                dispay_values = values
            else:
                raise ValueError(f"Unknown used calculation method {calc_method}")
            d_width_meth = "knive edge 86%"
        else:
            raise ValueError(f"Unknown width display method request {display_method}")

        return dispay_values, d_width_meth

    def message(self, message):
        """
        callbacks (str) message to upper level or prints message if no callback
        """
        if self.callback is None:
            print(message)
        else:
            self.callback(message)

    def directly_measure_values(self, image, marg_x, marg_y, settings):
        """directly calculates beam values in image koordinates

        Parameters
        ----------
        image : 2-dim array
            image array
        marg_x : array
            calculated x axis marginal (for non full image)
        marg_y : array
            calculated y axis marginal (for non full image)
        settings : DirectMeasureSettings
            settings to be used

        Returns
        -------
        x_center : number
            x axis position of beam center
        x_width : number
            width of beam along x axis
        y_center : number
            y axis position of beam center
        y_height : number
            height of beam along y axis
        center_meth : str
            method used to calculate center (for printout)
        width_meth : str
            method used to calculate width (for printout)
        """
        #TODO: knives edge 86
        if settings.global_values:
            marg_x = np.sum(image, axis=0)
            marg_y = np.sum(image, axis=1)

        if settings.center_method is CenterMethod.maximum_marginal:
            x_center = np.argmax(marg_x)
            y_center = np.argmax(marg_y)
            center_meth = "marginal max"
        elif settings.center_method is CenterMethod.maximum_image:
            x_center = np.argmax(image) % len(marg_x)
            y_center = np.argmax(image) // len(marg_x)
            center_meth = "image max"
        elif settings.center_method is CenterMethod.moment_1:
            x_center = Moment(np.arange(len(marg_x)), marg_x, 1)
            y_center = Moment(np.arange(len(marg_y)), marg_y, 1)
            center_meth = "1. moment"
        else:
            raise ValueError(f"Unknown center calculation method: {settings.center_method} (direct measure)")
            x_center = 0
            y_center = 0
            center_meth = "None"

        if settings.width_method is WidthMethod.moment_2_4_sigma:
            x_width = 4 * Moment(np.arange(len(marg_x))-x_center, marg_x, 2)**0.5
            y_height = 4 * Moment(np.arange(len(marg_y))-y_center, marg_y, 2)**0.5
            width_meth = "2. moment 4\u03c3"
        elif settings.width_method is WidthMethod.moment_2_1_sigma:
            x_width = Moment(np.arange(len(marg_x))-x_center, marg_x, 2)**0.5
            y_height = Moment(np.arange(len(marg_y))-y_center, marg_y, 2)**0.5
            width_meth = "2. moment \u03c3"
        elif settings.width_method is WidthMethod.FWHM:
            x_width = FWHM(np.arange(len(marg_x)), marg_x, frac=0.5)
            y_height = FWHM(np.arange(len(marg_y)), marg_y, frac=0.5)
            width_meth = "FWHM"
        elif settings.width_method is WidthMethod.over_e_2:
            x_width = FWHM(np.arange(len(marg_x)), marg_x, frac=1/np.exp(1)**2)
            y_height = FWHM(np.arange(len(marg_y)), marg_y, frac=1/np.exp(1)**2)
            width_meth = "e^-2"
        elif settings.width_method is WidthMethod.knive_edge_86:
            raise ValueError("knives edge not implemented yet")
        else:
            raise ValueError(f"Unknown width calculation method: {settings.width_method} (direct measure)")
            x_width = 0
            y_height = 0
            width_meth = "None"

        return x_center, x_width, y_center, y_height, center_meth, width_meth

    def fit_image(self, image, settings):
        """
        fits 2D gaussian to image

        image: image to fit to
        settings (Fit2DSettings): settings to use
        returns: beam center on x,y axis (biggest peak), beam width on x,y axes (biggest peak), fitted image
        """
        if settings.reset_fit:
            guess_set = DirectMeasureSettings()
            guess_xc, guess_xw, guess_yc, guess_yh, _, _ = self.directly_measure_values(image, None, None, guess_set)
            amp = np.amax(image)
            if settings.freedoms is Fit2DFreedoms.circular_4:
                settings.fit_buffer = [amp, guess_xc, guess_yc, (guess_xw/4+guess_yh/4)/2] * settings.n_peaks
                f = 4
            elif settings.freedoms is Fit2DFreedoms.uncorr_5:
                settings.fit_buffer = [amp, guess_xc, guess_yc, guess_xw/4, guess_yh/4] * settings.n_peaks
                f = 5
            elif settings.freedoms is Fit2DFreedoms.corr_6:
                settings.fit_buffer = [amp, guess_xc, guess_yc, guess_xw/4, guess_yh/4, 0] * settings.n_peaks
                f = 6
            else:
                raise ValueError(f"Unknow 2D fit freedoms {settings.freedoms}")
            for i in range(settings.n_peaks-1):
                settings.fit_buffer[i*f+f] *= (n-i)/(n-i+1)
            if settings.offset:
                settings.fit_buffer += [0]
            settings.reset_fit = False

        if settings.freedoms is Fit2DFreedoms.circular_4:
            f = 4
        elif settings.freedoms is Fit2DFreedoms.uncorr_5:
            f = 5
        elif settings.freedoms is Fit2DFreedoms.corr_6:
            f = 6
        else:
            raise ValueError(f"Unknow 2D fit freedoms {settings.freedoms}")
        try:
            settings.fit_buffer = ft.gaussFit2d(np.arange(len(image)), np.arange(len(image[0])), image, settings.fit_buffer, f)
        except (RuntimeError, ValueError, TypeError) as err:
            settings.reset_fit = True
            self.message(f"Error {err}, in 2D fit, resetting guess")

        X1, X2 = np.meshgrid(np.arange(len(image[0])), np.arange(len(image)))
        xdata = np.vstack((X1.ravel(), X2.ravel()))
        if settings.freedoms is Fit2DFreedoms.circular_4:
            fit_im = np.asarray(ft.multiGaussian2d_circ(xdata, *settings.fit_buffer)).reshape(image.shape)
            width_x = settings.fit_buffer[3]
            width_y = settings.fit_buffer[3]
        elif settings.freedoms is Fit2DFreedoms.uncorr_5:
            fit_im = np.asarray(ft.multiGaussian2d_uncor(xdata, *settings.fit_buffer)).reshape(image.shape)
            width_x = settings.fit_buffer[3]
            width_y = settings.fit_buffer[4]
        elif settings.freedoms is Fit2DFreedoms.corr_6:
            fit_im = np.asarray(ft.multiGaussian2d(xdata, *settings.fit_buffer)).reshape(image.shape)
            width_x = settings.fit_buffer[3]
            width_y = settings.fit_buffer[4]
        else:
            raise ValueError(f"Unknow 2D fit freedoms {settings.freedoms}")
        cen_x = settings.fit_buffer[1]
        cen_y = settings.fit_buffer[2]
        return cen_x, cen_y, width_x, width_y, fit_im


    def fit_marginals(self, marg_x, marg_y, settings):
        """
        fits gaussians to marginals values

        marg_x: calculated x axis marginal (for non full image)
        marg_y: calculated y axis marginal (for non full image)
        settings (MarginalFitSettings): settings for marginal fit, buffer gets filled
        returns: beam center on x,y axis (biggest peak), beam width on x,y axes (biggest peak), fitted values on x,y axes
        """
        if settings.reset_fit:
            guess_set = DirectMeasureSettings(global_values=False)
            guess_xc, guess_xw, guess_yc, guess_yh, _, _ = self.directly_measure_values(None, marg_x, marg_y, guess_set)
            amp_x = np.amax(marg_x)
            amp_y = np.amax(marg_y)
            settings.fit_x_buffer = [amp_x, guess_xc, guess_xw/4] * settings.n_h_peaks
            settings.fit_y_buffer = [amp_y, guess_yc, guess_yh/4] * settings.n_v_peaks
            n = settings.n_h_peaks
            for i in range(settings.n_h_peaks-1):
                settings.fit_x_buffer[3*i+3] *= (n-i)/(n-i+1)
            n = settings.n_v_peaks
            for i in range(settings.n_v_peaks-1):
                settings.fit_y_buffer[3*i+3] *= (n-i)/(n-i+1)
            if settings.offset:
                settings.fit_x_buffer += [0]
                settings.fit_y_buffer += [0]
            settings.reset_fit = False

        try:
            settings.fit_x_buffer = ft.gaussFitAx(np.arange(len(marg_x)), marg_x, settings.fit_x_buffer)
            settings.fit_y_buffer = ft.gaussFitAx(np.arange(len(marg_y)), marg_y, settings.fit_y_buffer)
        except (ValueError, RuntimeError, TypeError) as error:
            self.message(f"Error ({error}), in 1D fit, resetting guess")
            settings.reset_fit = True

        try:
            fit_x = ft.multiGaussian(np.arange(len(marg_x)), *settings.fit_x_buffer)
            fit_y = ft.multiGaussian(np.arange(len(marg_y)), *settings.fit_y_buffer)
        except (ValueError, RuntimeError, TypeError) as error:
            self.message(f"Error ({error}), during creation of 1D fitted values, resetting guess")
            settings.reset_fit = True
            fit_x = np.zeros(len(marg_x))
            fit_y = np.zeros(len(marg_y))
        cen_x = settings.fit_x_buffer[1]
        width_x = settings.fit_x_buffer[2]
        cen_y = settings.fit_y_buffer[1]
        width_y = settings.fit_y_buffer[2]
        return cen_x, cen_y, width_x, width_y, fit_x, fit_y
