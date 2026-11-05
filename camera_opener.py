from pypylon import pylon

from camera_driver import CameraDriver


class CameraOpener():
    def __init__(self, main_signals=None, gui_signals=None):
        self.main_signals = main_signals
        self.gui_signals = gui_signals

        self._camera_arrays_cache = []# keeps camera arrays save from garbage
                                       # collector
        self.available_cams = {}
        self.used_cams = {}



