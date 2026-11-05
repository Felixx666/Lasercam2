import numpy as np
import time
class SimulatedCameraDriver():
    def __init__(self, camera=None):
        self._name = "simulatedCam"
        self._grabbing = False
        self._exposure_time = 666

    def open(self):
        pass

    def close(self):
        pass
    
    def get_name(self):
        return self._name
    
    def get_serialnumber(self):
        return "666"

    def get_model(self):
        return "simulated"

    def start_grabbing(self, strategy="LatestImageOnly", number=5):
        self._grabbing = True

    def stop_grabbing(self):
        self._grabbing = False

    def is_grabbing(self):
        return self._grabbing
    
    def retrive_image(self, timeout=5000):
        shape = (300, 300)
        center = (150, 150)
        sigma = (50.0, 20.0)
        amp = 5.0
        theta = np.deg2rad(25.0)
        offset = 0.2
        noise_std = 0.05

        return self.gauss2d(
            shape=shape,
            center=center,
            sigma=sigma,
            amp=amp,
            theta=theta,
            offset=offset,
            noise_std=noise_std,
            rng=None,
        )

    def pixel_size(self):
        return 1

    def get_exposure_time(self):
        return self._exposure_time
    
    def enable_exposure_auto(self):
        pass

    def set_exposure_time(self, value):
        self._exposure_time = value
        time.sleep(1)

    def get_exposure_limits(self):
        return (0, 10000000)

    def get_pixel_format(self):
        pass

    def max_pixel_value(self):
        return 10

    def set_pixel_format(self, pixel_format):
        pass

    def get_pixel_format(self):
        return ""
    
    def estimate_current_framerate(self):
        return ""
    
    def set_max_framerate(self, framerate):
        pass

    def get_max_framerate_limits(self):
        return ()

    def get_max_framerate(self):
        return ""

    def disable_max_framerate(self):
        pass

    def max_framerate_enabled(self):
        return ""

    def set_roi(self, offsetx, width, offsety, height):
        pass

    def set_roi_x(self, offsetx, width):
        pass

    def set_roi_y(self, offsety, height):
        pass

    def get_roi_limits(self):
        return ()

    def get_roi(self):
        return ()

    def get_max_width(self):  # open
        return ()

    def get_max_height(self):  # open
        return ()

    def get_resolution(self):
        return ()

    def get_current_resolution(self):
        return ()

    def set_binning_mode(self, hmode, vmode):
        pass

    def get_binning_mode(self):
        return ()

    def get_binning_modes(self):
        return ()

    def set_binning_factor(self, hfact, vfact):
        pass

    def get_binning_factor(self):
        return ()

    def get_binning_factors(self):
        return ()

    def gauss2d(self, shape, center, sigma, amp=1.0, theta=0.0, offset=0.0,
            noise_std=0.0, rng=None):
        """
        Create a 2D Gaussian peak on a regular pixel grid.

        Parameters
        ----------
        shape : (h, w)
            Output array shape.
        center : (cy, cx)
            Peak center in pixel coordinates.
        sigma : float or (sy, sx)
            Standard deviation(s). If float, isotropic.
        amp : float
            Amplitude (peak height above offset).
        theta : float
            Rotation angle in radians (counter-clockwise).
        offset : float
            Constant baseline added everywhere.
        noise_std : float
            Additive Gaussian noise standard deviation.
        rng : np.random.Generator or None
            Random generator for noise.

        Returns
        -------
        z : ndarray, shape (h, w)
            Simulated image.
        """
        h, w = shape
        cy, cx = center

        if np.isscalar(sigma):
            sy = sx = float(sigma)
        else:
            sy, sx = map(float, sigma)

        y = np.arange(h, dtype=float)[:, None]
        x = np.arange(w, dtype=float)[None, :]

        y0 = y - cy
        x0 = x - cx

        c = np.cos(theta)
        s = np.sin(theta)

        xr = c * x0 + s * y0
        yr = -s * x0 + c * y0

        z = offset + amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))

        if noise_std and noise_std > 0.0:
            if rng is None:
                rng = np.random.default_rng()
            z = z + rng.normal(0.0, noise_std, size=shape)

        return z