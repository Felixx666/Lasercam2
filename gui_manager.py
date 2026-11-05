import sys
import numpy as np
import h5py
import os
from datetime import datetime
from PyQt5.QtWidgets import QMainWindow, QApplication, QMessageBox, QDialog
from PyQt5 import QtWidgets
from PyQt5.QtCore import QObject, QThread, QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QFont, QFontMetrics, QMovie

from qt_designer_files.main_window import Ui_MainWindow
from cam_app_window import CamAppWindow
from qt_designer_files.save_image_dialog import Ui_Dialog as UI_SaveImageDialog




class SaveImageDialog(QDialog, UI_SaveImageDialog):
    def __init__(self, parent=None, filepath: str=""):
        super(SaveImageDialog, self).__init__(parent)
        self.setupUi(self)
        self.lineEdit_filepath.setText(filepath)


class WarningQuestionDialog(QMessageBox):
    """Generic warning dialog with yes/no buttons for question."""

    def __init__(self, text, title='Warning', buttons="yes/no", parent=None):
        """Initialize.

        Parameters
        ----------
        text : str
            Displayed message.
        title : str, optional
            Window title. The default is 'Warning'.
        parent : object, optional
            Parent object to be passed to QMessageBox constructor.
            The default is None.
        buttons : str
            Add buttons to the dialog: "yes/no" add a yes and a no-button
            "ok" add an ok-button
        Returns
        -------
        None.

        """
        super(WarningQuestionDialog, self).__init__(parent)
        self.setIcon(QMessageBox.Warning)
        self.setText(text)
        self.setWindowTitle(title)
        if buttons == "yes/no":
            self.setStandardButtons(QMessageBox.Yes
                                | QMessageBox.No)
        elif buttons == "ok":
            self.setStandardButtons(QMessageBox.Ok)

    def show(self):
        """Show the dialog window.

        Returns
        -------
        bool
            True if yes is clicked, False otherwise.

        """
        clicked = self.exec()
        return bool(clicked == QMessageBox.Yes)

class Worker(QObject):
    data = pyqtSignal(int)

    def __init__(self, func, interval_time:int=100):
        super().__init__()
        self.func = func
        self._timer = QTimer(self)
        self._timer.setInterval(interval_time) # in ms
        self._timer.timeout.connect(self.func)

    @pyqtSlot()
    def start(self):
        self._timer.start()

    @pyqtSlot()
    def stop(self):
        self._timer.stop()



class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self, parent=None, main_signals=None, gui_signals=None):
        super().__init__(parent)
        self.setupUi(self)
        self.setWindowTitle("Lasercam 2.0")

        self.main_signals = main_signals
        self.gui_signals = gui_signals

        self._children = []

        # connect widgets
        self.pushButton_scan_cams.clicked.connect(self.scan_for_cameras)
        self.pushButton_connect_cam.clicked.connect(self.connect_cam)
        self.lineEdit_path.textChanged.connect(self.update_path)
        self.doubleSpinBox_sampling_interval.valueChanged.connect(
            self.update_sampling_interval)
        self.pushButton_start_record.clicked.connect(self.start_record)

        # connect gui signals
        self.gui_signals.update_available_cams.connect(
            self.update_available_cams)
        self.gui_signals.cam_connection_success.connect(
            self.cam_connection_success)

        # attributes
        self.recording = False

    def start_record(self):
        if self.recording:
            self.main_signals.stop_record.emit()
            self.pushButton_start_record.setText("Start Record")
        else:
            if os.path.exists(self.path):
                dialog = WarningQuestionDialog(f"The file already {self.path} exists. Do you want to overwrite it")
                app = dialog.show()
                if not app:
                    return
            else:
                os.mkdir(self.path)
            self.main_signals.start_record.emit()
            self.pushButton_start_record.setText("Stop Record")
        self.recording = not self.recording

    def update_sampling_interval(self, val: float):
        self.main_signals.update_sampling_interval.emit(val)

    def update_path(self):
        self.path = self.lineEdit_path.text()
        self.main_signals.update_path.emit(self.path)

    def cam_connection_success(self, name: str, cam_app_main_signals, 
                               cam_app_gui_signals):
        # delete camera from available camera comboBox
        index = self.comboBox_available_cams.findText(name)
        if index != -1:
            self.comboBox_available_cams.removeItem(index)

        # Open new camera window
        self.open_new_cam_app_window(name, cam_app_main_signals, 
                                     cam_app_gui_signals)

    def open_new_cam_app_window(self, name: str, main_signals, gui_signals):
        w = CamAppWindow(cam_name=name, main_signals=main_signals,
                          gui_signals=gui_signals)        
        self._children.append(w)  # keep reference
        w.show()

    def update_available_cams(self, names: list):
        self.comboBox_available_cams.clear()
        self.comboBox_available_cams.addItems(names)

    def scan_for_cameras(self):
        self.main_signals.scan_for_cameras.emit()

    def connect_cam(self):
        name = self.comboBox_available_cams.currentText()        
        self.main_signals.connect_cam.emit(name)


def start_gui(gui_signals=None, main_signals=None):
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    win = MainWindow(gui_signals=gui_signals, main_signals=main_signals)
    win.show()

    sys.exit(app.exec())
    return win

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = CamAppWindow(gui_signals=GuiCamAppSignals(), 
                       main_signals=CamAppSignals())
    win.show()

    sys.exit(app.exec())
