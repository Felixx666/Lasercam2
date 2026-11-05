from pypylon import pylon
import time

from camera_models import camera_models


class CameraDriver():
    """
    driver for USB baslercams, providing basic functions

    trigger to be implemented
    exposure auto to be implemented
    """

    def __init__(self, camera):
        """
        camera should be an element of the cameras array returned by scan_for_cameras
        """
        self._cam = camera
        self._model = self._cam.GetDeviceInfo().GetModelName()
        self._name = self._cam.GetDeviceInfo().GetFriendlyName()
        self._serialnumber = self._cam.GetDeviceInfo().GetSerialNumber()

        self._features = camera_models[self._model]
        self._pixelformats = self._features.pixelformats
        self._binningfactors = self._features.binningfactors
        self._binningmodes = self._features.binningmodes
        self._pixelsize = self._features.pixelsize

    def open(self):
        """
        opens and sets up the camera
        """
        self._cam.Open()
        # self.enable_exposure_auto()
        self._resolution = (self.get_max_width(), self.get_max_height())
        self._exposure_limits = (self._cam.ExposureTime.GetMin(),
                                 self._cam.ExposureTime.GetMax())
        self._roi_width_min = self._cam.Width.GetMin()
        self._roi_width_inc = self._cam.Width.GetInc()
        self._roi_height_min = self._cam.Height.GetMin()
        self._roi_height_inc = self._cam.Height.GetInc()
        self._roi_offsetx_min = self._cam.OffsetX.GetMin()
        self._roi_offsetx_inc = self._cam.OffsetX.GetInc()
        self._roi_offsety_min = self._cam.OffsetY.GetMin()
        self._roi_offsety_inc = self._cam.OffsetY.GetInc()

    def close(self):
        """
        close camera

        use when done using the camera
        """
        self._cam.Close()

    def get_name(self):
        """
        returns cameras friendly name
        """
        return self._name

    def get_serialnumber(self):
        """
        returns cameras serial number
        """
        return self._serialnumber

    def get_model(self):
        """
        returns cameras model name
        """
        return self._model

    def pixel_size(self):
        return self._pixelsize

    def start_grabbing(self, strategy="LatestImageOnly", number=5):
        """Start camera recording images according to startegy

        Parameters
        ----------
        strategy : str, optional
            'OneByOne': images are processed in order of arrival.
            'LatestImageOnly': images are processed in order of arrival but
                only last recived image is kept in queue.
            'LatestImages': images are proccesed in order of arrival but only
                [number] images recived are kept in queue.
            The default is "LatestImageOnly".
        number : int, optional
            Number of images for strategy LatestImages. The default is 5.

        Raises
        ------
        ValueError
            If requested strategy is not implemented.

        Returns
        -------
        None.

        """
        if strategy == "OneByOne":
            self._cam.StartGrabbing(pylon.GrabStrategy_OneByOne)
        elif strategy == "LatestImageOnly":
            self._cam.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
        elif strategy == "LatestImages":
            self._cam.OutputQueueSize = number
            self._cam.StartGrabbing(pylon.GrabStrategy_LatestImages)
        else:
            raise ValueError(
                "unknown strategy, known strategys are: OneByOne, LatestImageOnly and LatestImages")

    def stop_grabbing(self):
        """
        stops the camera from recording images
        """
        self._cam.StopGrabbing()

    def is_grabbing(self):
        """
        returns wether camera is recording image
        """
        return self._cam.IsGrabbing()

    def retrive_image(self, timeout=5000):  # grabbing
        """
        returns next image (according to grab strategy) as array

        timout: time in ms after which grab is aborted if not succesfull
        """
        result = self._cam.RetrieveResult(timeout, pylon.TimeoutHandling_Return)
        if result.IsValid():
            return result.GetArray()
        else:
            return None

    def get_exposure_time(self):  # open
        """
        returns cameras current exposure time in micro seconds
        """
        return self._cam.ExposureTime.GetValue()

    def enable_exposure_auto(self):
        """
        enables the automatic exposure time control
        """
        self._cam.ExposureAuto.SetValue("Continuous")

    def set_exposure_time(self, value):  # open,not grabbing
        """
        set cameras exosure time to new fixed value, dissabeling automatic control

        value: new exposure time in mico seconds
        """
        if self._cam.ExposureTime.GetMin() <= value <= self._cam.ExposureTime.GetMax():
            self._cam.ExposureMode.SetValue("Timed")
            self._cam.ExposureAuto.SetValue("Off")
            self._cam.ExposureTime.SetValue(value)
        else:
            raise ValueError(
                f"value of {value} is out of range, limits are {self._cam.ExposureTime.GetMin()} and {self._cam.ExposureTime.GetMax()}")

    def get_exposure_limits(self):
        """
        returns a touple of min and max exposure time in mico seconds
        """
        return self._exposure_limits

    def get_pixel_format(self):
        """
        returns currently used pixel format
        """
        return self._cam.PixelFormat.GetValue()

    def max_pixel_value(self):
        """
        returns current maximal value per pixel (based on pixel format)
        """
        return 2**int("".join(m for m in self.get_pixel_format() if m.isdigit()))-1

    def set_pixel_format(self, pixel_format):
        """
        sets the pixel format to the one specified (if available)

        pixel_format: a formatstring suported by the camera, check get_pixel_formats
        """
        if pixel_format in self._pixelformats:
            self._cam.PixelFormat.SetValue(pixel_format)
        else:
            raise ValueError(
                f"choosen format not available for this camera, available formats:\n {self._pixelformats}")

    def get_pixel_formats(self):
        """
        returns the list of available pixel formats
        """
        return self._pixelformats

    def estimate_current_framerate(self):
        """
        returns an estimation of framrate with current settings in frames per second
        """
        return self._cam.ResultingFrameRate.GetValue()

    def set_max_framerate(self, framerate):
        """
        limits the cameras maximal framerate to [framerate] in frames per second
        """
        if self.get_max_framerate_limits()[0] <= framerate <= self.get_max_framerate_limits()[1]:
            self._cam.AcquisitionFrameRateEnable.SetValue(True)
            self._cam.AcquisitionFrameRate.SetValue(framerate)
        else:
            raise ValueError(
                f"trying to set max framerate to {framerate}, limits are {self.get_max_framerate_limits()}")

    def get_max_framerate_limits(self):
        """
        returns max framerate limits as tuple
        """
        return self._cam.AcquisitionFrameRate.GetMin(), self._cam.AcquisitionFrameRate.GetMax()

    def get_max_framerate(self):
        """
        returns current framerate limit in frames per second
        """
        return self._cam.AcquisitionFrameRate.GetValue()

    def disable_max_framerate(self):
        """
        dissables cameras framerate limit
        """
        self._cam.AcquisitionFrameRateEnable.SetValue(False)

    def max_framerate_enabled(self):
        """
        returns wether framerate limit is currently enabled
        """
        return self._cam.AcquisitionFrameRateEnable.GetValue()

    def set_roi(self, offsetx, width, offsety, height):
        """
        set image region of intrest to specified values

        offsetx: starting pixel along x axis
        width: number of pixels to record along x axis
        offsety: starting pixel along y axis
        height: number of pixels to record along y axis

        pixel numbers along both axis accounting for binning, changing binning might automatically change roi
        make sure to check limit (min) and increment (inc) for each value, as well as limit (max) for sum of same axis values
        """
        self.set_roi_x(offsetx, width)
        self.set_roi_y(offsety, height)

    def set_roi_x(self, offsetx, width):
        """
        set image x-axis intrest to specified values

        offsetx: starting pixel along x axis
        width: number of pixels to record along x axis

        pixel number accounting for binning, changing binning might automatically change roi
        make sure to check limit (min) and increment (inc) for each value, as well as limit (max) for sum of values
        """
        if offsetx+width > self.get_max_width():
            raise ValueError(
                f"trying to set total width to {offsetx+width}, max total width is {self.get_max_width()}")
        if offsetx < self._roi_offsetx_min or (offsetx - self._roi_offsetx_min) % self._roi_offsetx_inc != 0:
            raise ValueError(
                f"trying to set x offset to {offsetx}, minimum is {self._roi_offsetx_min}, increment is {self._roi_offsetx_inc}.")
        if width < self._roi_width_min or (width - self._roi_width_min) % self._roi_width_inc != 0:
            raise ValueError(
                f"trying to set width to {width}, minimum is {self._roi_width_min}, increment is {self._roi_width_inc}.")

        if width < self.get_roi()[1]:
            self._cam.Width.SetValue(width)
            self._cam.OffsetX.SetValue(offsetx)
        else:
            self._cam.OffsetX.SetValue(offsetx)
            self._cam.Width.SetValue(width)

    def set_roi_y(self, offsety, height):
        """
        set image y-axis intrest to specified values

        offsety: starting pixel along y axis
        height: number of pixels to record along y axis

        pixel number accounting for binning, changing binning might automatically change roi
        make sure to check limit (min) and increment (inc) for each value, as well as limit (max) for sum of values
        """
        if offsety+height > self.get_max_height():
            raise ValueError(
                f"trying to set total height to {offsety+height}, max total height is {self.get_max_height()}")
        if offsety < self._roi_offsety_min or (offsety - self._roi_offsety_min) % self._roi_offsety_inc != 0:
            raise ValueError(
                f"trying to set y offset to {offsety}, minimum is {self._roi_offsety_min}, increment is {self._roi_offsety_inc}.")
        if height < self._roi_height_min or (height - self._roi_height_min) % self._roi_height_inc != 0:
            raise ValueError(
                f"trying to set height to {height}, minimum is {self._roi_height_min}, increment is {self._roi_height_inc}.")

        if height < self.get_roi()[3]:
            self._cam.Height.SetValue(height)
            self._cam.OffsetY.SetValue(offsety)
        else:
            self._cam.OffsetY.SetValue(offsety)
            self._cam.Height.SetValue(height)

    def get_roi_limits(self):
        """
        returns limits for roi settings in the form offsetx, width, offsety height min and inc
        """
        return self._roi_offsetx_min, self._roi_offsetx_inc, self._roi_width_min, self._roi_width_inc, self._roi_offsety_min, self._roi_offsety_inc, self._roi_height_min, self._roi_height_inc

    def get_roi(self):
        """
        returns currently set roi in the form (offsetx, width, offsety, height)
        """
        return (self._cam.OffsetX.GetValue(), self._cam.Width.GetValue(), self._cam.OffsetY.GetValue(), self._cam.Height.GetValue())

    def get_max_width(self):  # open
        """
        returns current number of pixels along x axis (accounting for binning)
        """
        return self._cam.WidthMax.GetValue()

    def get_max_height(self):  # open
        """
        returns current number of pixels along y axis (accounting for binning)
        """
        return self._cam.HeightMax.GetValue()

    def get_resolution(self):
        """
        returns max resolution as touple (width,height)
        """
        return self._resolution

    def get_current_resolution(self):
        """
        returns current resolution as touple (width,height) accounting for binning
        """
        return (self.get_max_width(), self.get_max_height())

    def set_binning_mode(self, hmode, vmode):
        """
        sets cameras binning mode to hmode in x direction and vmode in y direction

        potential values are:
        'Average': values of binned pixels get averaged
        'Sum': values of binned pixels get sumed

        check self.get_binning_modes() for legal combination of camera model
        """
        if (hmode, vmode) in self.get_binning_modes():
            self._cam.BinningHorizontalMode.SetValue(hmode)
            self._cam.BinningVerticalMode.SetValue(vmode)
        else:
            raise ValueError(
                f"({hmode},{vmode}) not available for this model, available modes are: {self.get_binning_modes()}")

    def get_binning_mode(self):
        """
        returns tuple (horizontal mode, vertical mode) of binning mode currently used
        """
        if len(self._binningmodes) < 2:
            return self._binningmodes[0]
        return (self._cam.BinningHorizontalMode.GetValue(), self._cam.BinningVerticalMode.GetValue())

    def get_binning_modes(self):
        """
        returns set of supported bining modes (horizontal,vertical)
        """
        return self._binningmodes

    def set_binning_factor(self, hfact, vfact):
        """
        sets cameras binning factors (number of combined pixels)
        hfact along x-axis, vfact along y-axis

        changing binning might change roi aswell, make sure to check
        """
        if (hfact, vfact) in self.get_binning_factors():
            self._cam.BinningHorizontal.SetValue(hfact)
            self._cam.BinningVertical.SetValue(vfact)
        else:
            raise ValueError(
                f"({hfact},{vfact}) not available for this model, available factors are: {self.get_binning_factors()}")

    def get_binning_factor(self):
        """
        returns tuple (horizontal factor, vertical factor) of currently used binning factor
        """
        return (self._cam.BinningHorizontal.GetValue(), self._cam.BinningVertical.GetValue())

    def get_binning_factors(self):
        """
        returns set of supported bining factors (horizontal,vertical)
        """
        return self._binningfactors
