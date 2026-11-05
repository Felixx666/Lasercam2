import h5py
import numpy as np

from PyQt5.QtCore import pyqtSignal, QObject, QTimer
from pypylon import pylon

from cam_app import CamApp
from cam_app_window import CamAppSignals, GuiCamAppSignals
from gui_manager import start_gui


class MainToCamSignals(QObject):
    acq_data = pyqtSignal()
    def __init__(self):
        super().__init__()


class CamToMainSignals(QObject):
    send_data = pyqtSignal(str, object)
    remove_cam = pyqtSignal(str)
    reconnect_cam = pyqtSignal(str)

    def __init__(self):
        super().__init__()


class MainSignals(QObject):
    scan_for_cameras = pyqtSignal()
    connect_cam = pyqtSignal(str) # argument: cam name
    update_path = pyqtSignal(str)
    update_sampling_interval = pyqtSignal(float)
    start_record = pyqtSignal()
    stop_record = pyqtSignal()

    def __init__(self):
        super().__init__()


class GuiSignals(QObject):
    update_available_cams = pyqtSignal(list) # argument: cam names
    cam_connection_success = pyqtSignal(str, CamAppSignals, GuiCamAppSignals) # argument: cam name

    def __init__(self):
        super().__init__()


class LaserCam2():
    def __init__(self):
        self.main_signals = MainSignals()
        self.gui_signals = GuiSignals()

        self.main_to_cam_signals = MainToCamSignals()
        self.cam_to_main_signals = CamToMainSignals()

        self.main_signals.scan_for_cameras.connect(
            self.scan_for_cameras)
        self.main_signals.connect_cam.connect(self.connect_cam)
        self.main_signals.update_path.connect(self.update_path)
        self.main_signals.update_sampling_interval.connect(
            self.update_sampling_interval)
        self.main_signals.start_record.connect(self.start_record)
        self.main_signals.stop_record.connect(self.stop_record)
        self.cam_to_main_signals.send_data.connect(self.receive_record_data)
        self.cam_to_main_signals.remove_cam.connect(self.remove_cam)
        self.cam_to_main_signals.reconnect_cam.connect(self.reconnect_cam)

        self._camera_arrays_cache = [] # keeps camera arrays save from garbage
                                       # collector
        self.available_cams = {}
        self.used_cams = {}
        self.used_cams_main_signals = {}
        self.used_cams_gui_signals = {}

        self.sampling_interval = 1
        self.path = r""

        self.record_timer = QTimer()
        self.record_timer.setInterval(1000) # in ms
        self.record_timer.timeout.connect(self.acq_data)

        start_gui(main_signals=self.main_signals,
                  gui_signals=self.gui_signals)

    def start_record(self):
        self.record_timer.start()

        for name in self.used_cams.keys():
            with h5py.File(self.path + r"/" + name + r".h5", 'w') as f:
                # Create a dataset with unlimited size in the first dimension
                f.create_dataset("x_center_um", (0,), maxshape=(None,),
                                 dtype='int64')
                f.create_dataset("y_center_um", (0,), maxshape=(None,),
                                 dtype='int64')
                f.create_dataset("x_e_square_um", (0,), maxshape=(None,),
                                 dtype='float64')
                f.create_dataset("y_e_square_um", (0,), maxshape=(None,),
                                 dtype='float64')
                f.create_dataset("timestamp", (0,), maxshape=(None,), 
                                 dtype='int64')

    def stop_record(self):
        self.record_timer.stop()

    def receive_record_data(self, name: str, data: object):
        with h5py.File(self.path + r"/" + name + r".h5", 'a') as f:
            data_points = ['x_center_um', 'y_center_um', 'x_e_square_um', 
                           'y_e_square_um', 'timestamp']
            for data_point in data_points:
                dset = f[data_point]
                new_data = getattr(data, data_point)
                dset.resize((dset.shape[0] + 1,))
                if new_data is None:
                    continue
                dset[-1] = new_data

    def acq_data(self):
        self.main_to_cam_signals.acq_data.emit()

    def update_sampling_interval(self, val: float):
        self.sampling_interval = val
        self.record_timer.setInterval(int(val * 1000))

    def update_path(self, path=""):
        self.path = path

    def scan_for_cameras(self, max_cameras=None, reconnect: str=None):
        """        
        scans the system for available cameras and create an InstantCameraArray

        max_cameras: if given sets maximum number of allowed cameras, exeeding devices are cut off

        optionally returns an InstantCameraArray and list containing cameras easy names
        """
        tlFactory = pylon.TlFactory.GetInstance()  # transport layer factory
        devices = tlFactory.EnumerateDevices()  # all attached devices

        add_simulated_cam = True
        if add_simulated_cam:
            self.available_cams["simulatedCam"] = None

        if len(devices) == 0:
            if self.gui_signals is not None:
                self.gui_signals.update_available_cams.emit(
                    list(self.available_cams.keys()))
            return

        if max_cameras and len(devices) > max_cameras:
            cameras = pylon.InstantCameraArray(max_cameras)
            print("max camera number exeeded, cutting devices off")
        else:
            cameras = pylon.InstantCameraArray(len(devices))

        self._camera_arrays_cache += [cameras]
        for i, cam in enumerate(cameras):
            cam.Attach(tlFactory.CreateDevice(devices[i]))
            name = cam.GetDeviceInfo().GetFriendlyName()
            if name not in self.available_cams and name not in self.used_cams:
                self.available_cams[name] = cam
            if name == reconnect:
                self.used_cams[name].reconnect(cam)

        if self.gui_signals is not None:
            self.gui_signals.update_available_cams.emit(
                list(self.available_cams.keys()))

    def reconnect_cam(self, name):
        self.scan_for_cameras(reconnect=name)

    def remove_cam(self, name):
        if name in self.used_cams:
            del self.used_cams[name]

    def connect_cam(self, name):
        # checks
        if name not in self.available_cams:
            print(f"Could not connect cam: {name}, cam not found.")
            return
        if name in self.used_cams:
            print(f"Could not connect cam: {name}, cam with this name already connected.")

        # connect
        try:
            self.used_cams_main_signals[name] = CamAppSignals()
            self.used_cams_gui_signals[name] = GuiCamAppSignals()
            simulated = False
            if name == "simulatedCam":
                simulated = True
            self.used_cams[name] = CamApp(self.available_cams[name],
                                          self.used_cams_main_signals[name],
                                          self.used_cams_gui_signals[name],
                                          simulated=simulated,
                                          main_to_cam_signals=self.main_to_cam_signals,
                                          cam_to_main_signals=self.cam_to_main_signals
                                          )
            self.used_cams[name].connect()
            del self.available_cams[name]
            self.gui_signals.cam_connection_success.emit(name,
                self.used_cams_main_signals[name],
                self.used_cams_gui_signals[name])
        except Exception as e:
            print(f"Could not connect cam {name}: {e}")
            del self.used_cams[name]

def launch():
    lc = LaserCam2()

if '__main__' == __name__:
    launch()
