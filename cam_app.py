import numpy as np
import time
from dataclasses import dataclass
from typing import Optional, Tuple
from scipy.optimize import curve_fit
import threading
from pypylon import pylon, genicam


from camera_driver import CameraDriver
from simulated_camera_driver import SimulatedCameraDriver

from math_modules.baslercam_math import fwhm as FWHM
from math_modules import fitting_tools as ft

@dataclass
class AnalyzeSettings:
    marginals_mode: str = "integral"
    marginals_cut: tuple = (0, 0, 0, 0) #x0, y0, x_width, y_width
    detection_method: str = "no_fit" # "no_fit", "direct_measure", "marginal_fit"
    fit_offset: bool = True


@dataclass
class AnalyzedData:
    img: Optional[np.ndarray] = None
    marginals: Optional[Tuple[np.ndarray, np.ndarray]] = None
    marginals_ax: Optional[Tuple[np.ndarray, np.ndarray]] = None
    marginals_fit: Optional[Tuple[np.ndarray, np.ndarray]] = None
    x_center: Optional[int] = None
    y_center: Optional[int] = None
    x_width: Optional[float] = None
    y_width : Optional[float] = None
    timestamp: Optional[float] = None
    saturation: Optional[int] = None
    x_center_um: Optional[float] = None
    y_center_um: Optional[float] = None
    x_e_square_um: Optional[float] = None
    y_e_square_um: Optional[float] = None


class CamApp():
    def __init__(self, cam_instance, main_signals, gui_signals, 
                 main_to_cam_signals=None, cam_to_main_signals=None,
                 simulated=False):
        if simulated:
            self.driver = SimulatedCameraDriver()
        else:
            self.driver = CameraDriver(cam_instance)
        self.main_signals = main_signals
        self.gui_signals = gui_signals
        self.main_to_cam_signals = main_to_cam_signals
        self.cam_to_main_signals = cam_to_main_signals

        # connect main signals
        self.main_signals.start_grabbing.connect(self.start_grabbing)
        self.main_signals.stop_grabbing.connect(self.stop_grabbing)
        self.main_signals.grab_last_images.connect(self.grab_last_image)
        self.main_signals.updata_analyze_settings.connect(
            self.update_analyze_settings)
        self.main_signals.take_background.connect(self.take_background)
        self.main_signals.set_remove_background.connect(
            self.set_remove_background)
        self.main_signals.set_roi.connect(self.set_roi)
        self.main_signals.set_max_roi.connect(self.set_max_roi)
        self.main_signals.get_cam_info.connect(self.update_cam_info)
        self.main_signals.set_exposure_time.connect(self.set_exposure_time)
        self.main_signals.close_cam.connect(self.close_cam)

        self.main_to_cam_signals.acq_data.connect(self.record_next_data)

        self.name = ""
        self.connected = False

        # analyze settings
        self.analyze_settings = AnalyzeSettings()
        self.remove_background = False
        self.take_next_img_as_background = False
        self.background_img = None
        self.record = False
        
        self.pixel_size = 1

    def start_grabbing(self):
        self.driver.start_grabbing()

    def stop_grabbing(self):
        self.driver.stop_grabbing()

    def reconnect(self, cam_instance):
        self.driver = CameraDriver(cam_instance)
        self.driver.open()
        self.name = self.driver.get_name()
        self.pixel_size = self.driver.pixel_size()
        self.connected = True
        self.gui_signals.reconnection_success.emit()

    def set_exposure_time(self, val: float):
        self.exposure_time = val
        thread = threading.Thread(target=self._thread_set_exposure_time, 
                                  args=(val,))
        thread.start()

    def _thread_set_exposure_time(self, val):
        self.driver.set_exposure_time(val)

    def update_cam_info(self):
        info = self.get_info()
        self.gui_signals.send_cam_info.emit(info)

    def record_next_data(self):
        self.record = True

    def connect(self):
        self.driver.open()
        self.name = self.driver.get_name()
        self.pixel_size = self.driver.pixel_size()
        self.connected = True

    def set_max_roi(self):
        """
        Sets the ROI to the maximum possible size (entire sensor area).
        """
        max_width = self.driver.get_max_width()
        max_height = self.driver.get_max_height()
        self.driver.stop_grabbing()
        self.driver.set_roi(0, max_width, 0, max_height)
        self.driver.start_grabbing()

    def set_roi(self, x0: int, x_width: int, y0: int, y_width: int):
        x_limit = self.driver.get_max_width()
        y_limit = self.driver.get_max_height()

        # Adjust x0 and x_width to meet camera constraints
        x0 = max(0, x0)
        x0 = x0 // 4 * 4  # Round down to nearest multiple of 4
        x_width = max(4, x_width)
        x_width = x_width // 4 * 4  # Round down to nearest multiple of 4
        if x0 + x_width > x_limit:
            x_width = x_limit - x0

        # Adjust y0 and y_width to meet camera constraints
        y0 = max(0, y0)
        y0 = y0 // 2 * 2  # Round down to nearest multiple of 2
        y_width = max(4, y_width)
        y_width = y_width // 2 * 2  # Round down to nearest multiple of 2
        if y0 + y_width > y_limit:
            y_width = y_limit - y0

        self.driver.stop_grabbing()
        self.driver.set_roi(x0, x_width, y0, y_width)
        self.driver.start_grabbing()

    def get_info(self) -> dict:
        info = {}
        name = self.driver.get_name()
        info["name"] = name
        serial_number = self.driver.get_serialnumber()
        info["serial_number"] = serial_number
        model = self.driver.get_model()
        info["model"] = model
        exposure_time = self.driver.get_exposure_time()
        info["exposure_time"] = exposure_time
        exposure_limits = self.driver.get_exposure_limits()
        info["exposure_limits"] = exposure_limits
        pixel_format = self.driver.get_pixel_format()
        info["pixel_format"] = pixel_format
        max_pixel_value = self.driver.max_pixel_value()
        info["max_pix_value"] = max_pixel_value
        est_current_frame_rate = self.driver.estimate_current_framerate()
        info["est_current_frame_rate"] = est_current_frame_rate
        roi = self.driver.get_roi()
        info["roi"] = roi
        resolution = self.driver.get_resolution()
        info["resolution"] = resolution
        current_resolution = self.driver.get_current_resolution()
        info["current_resolution"] = current_resolution
        binning_mode = self.driver.get_binning_mode()
        info["binning_mode"] = binning_mode
        binning_factor = self.driver.get_binning_factor()
        info["binning_factor"] = binning_factor
        pixel_size = self.driver.get_pixel_format()
        info["pixel_size"] = pixel_size
        return info

    def set_remove_background(self, remove: bool):
        self.remove_background = remove

    def take_background(self):
        self.take_next_img_as_background = True

    def grab_last_image(self):
        thread = threading.Thread(target=self.thread_grab_last_image, 
                                  args=())
        thread.start()

    def thread_grab_last_image(self):
        img = None
        try:
            img = self.driver.retrive_image(timeout=80)
        except genicam.GenericException as e:
            print(f"Error grabbing image: {e}")
            # self.handle_grab_last_image_aborted()
        if img is not None:
            self.analyze_img(img)

    def handle_grab_last_image_aborted(self):
        self.gui_signals.change_grabbing_mode.emit(False)
        self.gui_signals.connection_lost.emit()
        self.connected = False
        while True:
            if not self.connected:
                self.try_reconnect()
                time.sleep(1)
            else:
                break

    def try_reconnect(self):
        self.driver = None
        self.cam_to_main_signals.reconnect_cam.emit(self.name)

    def update_analyze_settings(self, settings: AnalyzeSettings):
        self.analyze_settings = settings

    def analyze_img(self, img):
        data = AnalyzedData()

        timestamp = time.time()
        data.timestamp = timestamp

        self.estimate_saturation(img, data)

        if self.take_next_img_as_background:
            self.background_img = img
            self.take_next_img_as_background = False

        if self.remove_background and self.background_img is not None:
            img = img - self.background_img

        data.img = img
        self._calc_marginals(data)

        if self.analyze_settings.detection_method == "marginal_fit":
            self.fit_marginals(data)

        if self.record:
            self.cam_to_main_signals.send_data.emit(self.driver._name, data)
            self.record = False

        self.gui_signals.send_img.emit(data)

    def estimate_saturation(self, img, data):
        max_pixel_val = self.driver.max_pixel_value()
        filtered_arr = img[img < max_pixel_val]
        second_max = np.max(filtered_arr)
        saturation = second_max / max_pixel_val
        data.saturation = saturation
        data.max_pixel_val = max_pixel_val

    def _calc_marginals(self, data: AnalyzedData):
        mode = self.analyze_settings.marginals_mode
        x, y, x_width, y_width = self.analyze_settings.marginals_cut
        if mode == "integral":
            x = data.img.sum(axis=0)
            y = data.img.sum(axis=1)
        elif mode == "cut":
            x = data.img[x:(x + x_width)].sum(axis=0)
            y = data.img[:, y:(y + y_width)].sum(axis=1)
        else:
            print(f"marginals mode: {mode} does not exist.")
            x = np.arrray([])
            y = np.arrray([])
        x_ax = np.linspace(0, len(x), len(x))
        y_ax = np.linspace(0, len(y), len(y))

        data.marginals = (x, y)
        data.marginals_ax = (x_ax, y_ax)

    def fit_direct(self, data: AnalyzedData):
        x_center, y_center, x_width, y_width =\
            self.directly_measure_values(data)
        fit_x = ft.brutalGaussian(
            np.arange(len(data.marginals[0])), data.marginals[0])
        fit_y = ft.brutalGaussian(
            np.arange(len(data.marginals[1])), data.marginals[1])
        data.marginals_fit = (fit_x, fit_y)
        data.x_center = x_center
        data.y_center = y_center
        data.x_width = x_width
        data.y_width = y_width
        data.x_center_um = data.x_center * self.pixel_size
        data.y_center_um = data.y_center * self.pixel_size      
        data.x_e_square_um = x_width * np.sqrt(2/np.log(2)) * self.pixel_size
        data.y_e_square_um = y_width * np.sqrt(2/np.log(2)) * self.pixel_size

    def fit_marginals(self, data: AnalyzedData):
        x_center, y_center, x_width, y_width = self.directly_measure_values(data)
        amp_x = np.max(data.marginals[0])
        amp_y = np.max(data.marginals[1])

        guess_x = [amp_x, x_center, x_width, 0]
        guess_y = [amp_y, y_center, y_width, 0]
        try:
            fit_x_param = self.gaussFit(data.marginals_ax[0],
                                        data.marginals[0],
                                        guess_x)
            fit_y_param = self.gaussFit(data.marginals_ax[1],
                                        data.marginals[1],
                                        guess_y)
        except (ValueError, RuntimeError, TypeError) as error:
            print(f"Error ({error}), in 1D fit")
            return
        
        fit_x = self.gaussian(data.marginals_ax[0], * fit_x_param)
        fit_y = self.gaussian(data.marginals_ax[1], * fit_y_param)
        data.marginals_fit = (fit_x, fit_y)
        data.x_center = fit_x_param[1]
        data.y_center = fit_y_param[1]
        data.x_width = fit_x_param[2]
        data.y_width = fit_y_param[2]
        data.x_center_um = data.x_center * self.pixel_size
        data.y_center_um = data.y_center * self.pixel_size      
        data.x_e_square_um = data.x_width * 4 * self.pixel_size
        data.y_e_square_um = data.y_width * 4 * self.pixel_size

    def directly_measure_values(self, data: AnalyzedData):
        x_center = np.argmax(data.marginals[0])
        y_center = np.argmax(data.marginals[1])
        x_width = FWHM(np.arange(len(data.marginals[0])), data.marginals[0], frac=0.5)
        y_height = FWHM(np.arange(len(data.marginals[1])), data.marginals[1], frac=0.5)

        return x_center, y_center, x_width, y_height

    def gaussFit(self, xdata, ydata, guess, bounds=None, sigma=None):
        if sigma is None:
            sigma = np.zeros(ydata.size)+0.1
        if bounds is None:
            offset_limit = np.inf if self.analyze_settings.fit_offset else 0.001
            bounds = ([0, 2*min(xdata)-max(xdata), 0, 0],
                      [np.inf, 2 * max(xdata) - min(xdata), max(xdata), offset_limit])
        
        fit, cov = curve_fit(self.gaussian, xdata, ydata.ravel(), p0=guess, 
                             sigma=sigma, bounds=bounds, max_nfev=100)
        return fit

    def gaussian(self, x, amp, cen, sig, offset=0):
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
        return amp * np.exp(-0.5 * ((x_arr - cen) / sig) ** 2) + offset

    def close_cam(self, name):
        self.driver.close()
        self.cam_to_main_signals.remove_cam.emit(name)