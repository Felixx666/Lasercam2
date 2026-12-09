import sys
import os
import numpy as np
import h5py
from PyQt5 import QtWidgets, QtCore
from PyQt5 import QtGui
from datetime import datetime


from stylesheet import STYLESHEET
from cam_app import AnalyzeSettings, AnalyzedData
from cam_image import CamImage


class CamAppSignals(QtCore.QObject):
    start_grabbing = QtCore.pyqtSignal()
    stop_grabbing = QtCore.pyqtSignal()
    grab_last_images = QtCore.pyqtSignal()
    updata_analyze_settings = QtCore.pyqtSignal(object) # object = AnalyzeSettings
    take_background = QtCore.pyqtSignal()
    set_remove_background = QtCore.pyqtSignal(bool)
    set_tresh_value = QtCore.pyqtSignal(float)
    set_roi = QtCore.pyqtSignal(int, int, int, int)
    set_max_roi = QtCore.pyqtSignal()
    get_cam_info = QtCore.pyqtSignal()
    set_exposure_time = QtCore.pyqtSignal(float)
    close_cam = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()


class GuiCamAppSignals(QtCore.QObject):
    send_img = QtCore.pyqtSignal(object)
    send_cam_info = QtCore.pyqtSignal(dict)
    change_grabbing_mode = QtCore.pyqtSignal(bool)
    connection_lost = QtCore.pyqtSignal()
    reconnection_success = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()

class StoredMarginals():
    def __init__(self):
        self.marginals_yellow = (np.array([]), np.array([])) 
        self.marginals_green = (np.array([]), np.array([]))
        self.marginals_blue = (np.array([]), np.array([]))

        self.show_yellow = False
        self.show_green = False
        self.show_blue = False

        self.path = r""
        self.currect_data = None

    def store_marginals(self, color: str):
        try:
            data_x, data_y = getattr(self, "marginals_" + color)
            with h5py.File(self.path + "marginals.h5", "a") as f:
                if "marginals_x_" + color in f:
                    del f["marginals_x_" + color]
                if "marginals_y_" + color in f:
                    del f["marginals_y_" + color]
                f.create_dataset("marginals_x_" + color, data=data_x)
                f.create_dataset("marginals_y_" + color, data=data_y)
        except Exception as e:
            print("Could not store marginals: ", e)

    def load_marginals(self):
        for color in ["yellow", "green", "blue"]:
            try:
                with h5py.File("marginals.h5", "r") as f:
                    data_x = f["marginals_x_" + color][:]
                    data_y = f["marginals_y_" + color][:]
                    setattr(self, "marginals_" + color, (data_x, data_y))
            except Exception as e:
                pass


class CamAppWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None, cam_name="", main_signals=None, 
                 gui_signals=None):
        super().__init__(parent)
        self.setWindowTitle("Lasercam2")
        self.setWindowTitle(f"Camera {cam_name}")
        self.cam_name = cam_name
        self.main_signals = main_signals
        self.gui_signals = gui_signals

        self._init_gui()
        self.setStyleSheet(STYLESHEET)

        # Attributes
        self._cam_info = {}

        # connect gui signals
        self.gui_signals.send_img.connect(self.update_img)
        self.gui_signals.send_cam_info.connect(self.pass_cam_info)
        self.gui_signals.change_grabbing_mode.connect(self.change_grabbing_mode)
        self.gui_signals.connection_lost.connect(self.handle_connection_lost)
        self.gui_signals.reconnection_success.connect(self.handle_reconnection_success)
        
        # connect widgets
        self._connect_widgets()

        # store marginals
        self.current_marginals = ([], [])
        self.stored_marginals = StoredMarginals()
        self.stored_marginals.load_marginals()
        self.pushButton_take_yellow.clicked.connect(lambda: self.take_marginals("yellow"))
        self.pushButton_take_green.clicked.connect(lambda: self.take_marginals("green"))
        self.pushButton_take_blue.clicked.connect(lambda: self.take_marginals("blue"))

        self.pushButton_del_yellow.clicked.connect(lambda: self.del_marginals("yellow"))
        self.pushButton_del_green.clicked.connect(lambda: self.del_marginals("green"))
        self.pushButton_del_blue.clicked.connect(lambda: self.del_marginals("blue"))

        self.pushButton_load_yellow.clicked.connect(lambda: self.load_marginals("yellow"))
        self.pushButton_load_green.clicked.connect(lambda: self.load_marginals("green"))
        self.pushButton_load_blue.clicked.connect(lambda: self.load_marginals("blue"))

        self.pushButton_change_yellow.clicked.connect(lambda: self.change_marginals_color("yellow"))
        self.pushButton_change_green.clicked.connect(lambda: self.change_marginals_color("green"))
        self.pushButton_change_blue.clicked.connect(lambda: self.change_marginals_color("blue"))
        self.comboBox_font_size.currentTextChanged.connect(self.update_font_size)

        # attributes
        self.marginal_yellow_colors = ["#E0E02F", "#962FE0", "#E02F2F"]
        self.marginal_yellow_color_index = 0
        self.marginal_green_colors = ["#55C734", "#E02F2F", "#792FE0"]
        self.marginal_green_color_index = 0
        self.marginal_blue_colors = ["#2C53DB", "#E0D42F", "#E02F2F"]
        self.marginal_blue_color_index = 0
        self.grabbing = False
        self.marginals_mode = "Integral"
        self.mx0 = 0
        self.mx_width = 0
        self.my0 = 0
        self.my_width = 0
        self.marginals_removed = True
        self.pixel_size = 1

        self.font_size = 1

        # init gui settings
        self.set_marginal_cut_value_visible(False)

        # udpate cam values in gui
        self.requeset_cam_values()

        # Set up dialog in case of connection loss
        self._setup_reconnect_dialog()

    def _init_gui(self):
        # Central widget
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        central_layout = QtWidgets.QVBoxLayout(central)

        #############
        # Values
        widget_values = QtWidgets.QWidget()
        layout_values = QtWidgets.QHBoxLayout(widget_values)
        layout_values.setContentsMargins(0, 0, 0, 0)
        layout_values.setSpacing(10)
        central_layout.addWidget(widget_values, stretch=0)

        self.label_x_center = self._make_value_card(layout_values, "x center", "x")
        self.label_x_width = self._make_value_card(layout_values, "x width (1/e²)", "x")
        self.label_y_center = self._make_value_card(layout_values, "y center", "y")
        self.label_y_width = self._make_value_card(layout_values, "y width (1/e²)", "y")
        self.label_saturation = self._make_value_card(layout_values, "Saturation", "s")


        #############
        # Splitter
        self.splitter = QtWidgets.QSplitter()
        central_layout.addWidget(self.splitter, stretch=1)


        #############
        # plot widget
        self.widget_plot = CamImage()
        self.splitter.addWidget(self.widget_plot)

        ###############
        # settings area
        self.scrollArea = QtWidgets.QScrollArea()
        container = QtWidgets.QWidget()
        container.setObjectName("settingsPanel")
        self.splitter.addWidget(self.scrollArea)

        layout_scrollArea = QtWidgets.QVBoxLayout(container)
        layout_scrollArea.setContentsMargins(5, 5, 5, 5)
        layout_scrollArea.setSpacing(10)

        # Exposure time
        self.groupBox_exposure_time = QtWidgets.QGroupBox("Exposure Time")
        self.doubleSpinBox_exposure_time = QtWidgets.QDoubleSpinBox()
        layout_exposure_time = QtWidgets.QVBoxLayout(self.groupBox_exposure_time)
        layout_exposure_time.addWidget(self.doubleSpinBox_exposure_time)
        layout_scrollArea.addWidget(self.groupBox_exposure_time)

        # Roi
        self.groupBox_Roi = QtWidgets.QGroupBox("Roi")
        self.pushButton_roi_set_max_window = QtWidgets.QPushButton("Set Max Window")
        self.pushButton_roi_set_current_window = QtWidgets.QPushButton("Set Current Window")
        layout_roi = QtWidgets.QVBoxLayout(self.groupBox_Roi)
        layout_roi.addWidget(self.pushButton_roi_set_max_window)
        layout_roi.addWidget(self.pushButton_roi_set_current_window)
        layout_scrollArea.addWidget(self.groupBox_Roi)

        # Marginals
        self.groupBox_marginals = QtWidgets.QGroupBox("Marginals")
        self.radioButton_marginals_integral = QtWidgets.QRadioButton("Integral")
        self.radioButton_marginals_cut = QtWidgets.QRadioButton("Cut")

        self.label_marginals_x_cut = QtWidgets.QLabel("x cut")
        self.label_marginals_y_cut = QtWidgets.QLabel("x cut")
        self.label_marginals_x_cut_width = QtWidgets.QLabel("x width")
        self.label_marginals_y_cut_width = QtWidgets.QLabel("y width")
        self.spinBox_marginals_x_cut = QtWidgets.QSpinBox()
        self.spinBox_marginals_x_cut_width = QtWidgets.QSpinBox()
        self.spinBox_marginals_y_cut = QtWidgets.QSpinBox()
        self.spinBox_marginals_y_cut_width = QtWidgets.QSpinBox()
        layout_marginals = QtWidgets.QGridLayout(self.groupBox_marginals)
        layout_marginals.addWidget(self.radioButton_marginals_cut, 0, 0)
        layout_marginals.addWidget(self.radioButton_marginals_integral, 1, 0)
        layout_marginals.addWidget(self.label_marginals_x_cut, 2, 0)
        layout_marginals.addWidget(self.spinBox_marginals_x_cut, 2, 1)
        layout_marginals.addWidget(self.label_marginals_x_cut_width, 3, 0)
        layout_marginals.addWidget(self.spinBox_marginals_x_cut_width, 3, 1)        
        layout_marginals.addWidget(self.label_marginals_y_cut, 4, 0)
        layout_marginals.addWidget(self.spinBox_marginals_y_cut, 4, 1)
        layout_marginals.addWidget(self.label_marginals_y_cut_width, 5, 0)
        layout_marginals.addWidget(self.spinBox_marginals_y_cut_width, 5, 1)
        layout_scrollArea.addWidget(self.groupBox_marginals)

        self.radioButton_marginals_cut.setChecked(True)

        # Analyze
        self.groupBox_analyze = QtWidgets.QGroupBox("Analyze")
        self.radioButton_pdm_not_fit = QtWidgets.QRadioButton("No Fit")
        self.radioButton_pdm_marginal_fit = QtWidgets.QRadioButton("Marginal Fit")
        self.checkBox_fit_offset = QtWidgets.QCheckBox("Fit Offset")

        layout_analyze = QtWidgets.QGridLayout(self.groupBox_analyze)
        layout_analyze.addWidget(self.radioButton_pdm_not_fit, 0, 0)
        layout_analyze.addWidget(self.radioButton_pdm_marginal_fit, 2, 0)
        layout_analyze.addWidget(self.checkBox_fit_offset, 7, 0)
        layout_scrollArea.addWidget(self.groupBox_analyze)

        self.radioButton_pdm_not_fit.setChecked(True)

        # Background
        self.groupBox_background = QtWidgets.QGroupBox("Background")
        self.pushButton_take_background = QtWidgets.QPushButton("Take Background Image")
        self.checkBox_remove_background = QtWidgets.QCheckBox("Remove BackgroundImage")

        layout_background = QtWidgets.QVBoxLayout(self.groupBox_background)
        layout_background.addWidget(self.pushButton_take_background)
        layout_background.addWidget(self.checkBox_remove_background)
        layout_scrollArea.addWidget(self.groupBox_background)

        # Seniorenmodus
        self.groupBox_senior_mode = QtWidgets.QGroupBox("Senior mode")
        self.comboBox_font_size = QtWidgets.QComboBox()
        self.comboBox_font_size.addItems(["Medium", "Large", "XLarge"])
        layout_senior_mode = QtWidgets.QVBoxLayout(self.groupBox_senior_mode)
        layout_senior_mode.addWidget(self.comboBox_font_size)
        layout_scrollArea.addWidget(self.groupBox_senior_mode)

        self.pushButton_save_image = QtWidgets.QPushButton("Save Image")
        layout_scrollArea.addWidget(self.pushButton_save_image)

        # Add strech at bottom to push everything to top
        layout_scrollArea.addStretch()

        # Set the container as the scroll area#s widget
        self.scrollArea.setWidget(container)
        self.scrollArea.setWidgetResizable(True)

        ###############
        # Bottom layout
        bottom_widget = QtWidgets.QWidget()
        bottom_layout = QtWidgets.QGridLayout(bottom_widget)
        central_layout.addWidget(bottom_widget, stretch=0)

        ##########################
        # Marginal control buttons
        widget_marginals = QtWidgets.QWidget()
        layout_marginals = QtWidgets.QGridLayout(widget_marginals)
        for i, color in enumerate(["yellow", "green", "blue"]):
            for j, name in enumerate(["take", "load", "change", "del"]):
                pushButton = QtWidgets.QPushButton(name)
                pushButton.setObjectName(f"pushbutton_{name}_{color}")
                setattr(self, f"pushButton_{name}_{color}", pushButton)
                layout_marginals.addWidget(pushButton, i, j)
        bottom_layout.addWidget(widget_marginals, 0, 0)

        ###################
        # Start Stop button
        self.pushButton_start_grabbing = QtWidgets.QPushButton("Start grabbing")
        bottom_layout.addWidget(self.pushButton_start_grabbing, 0, 1)

    def _make_value_card(self, parent_layout, title, axis):
        card = QtWidgets.QFrame()
        card.setObjectName("valueCard")
        card.setProperty("axis", axis)

        title_label = QtWidgets.QLabel(title)
        title_label.setObjectName("valueTitle")

        value_label = QtWidgets.QLabel("---")
        value_label.setObjectName("valueNumber")
        value_label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)

        layout = QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(14, 8, 14, 10)
        layout.setSpacing(2)
        layout.addWidget(title_label)
        layout.addWidget(value_label)

        parent_layout.addWidget(card)
        return value_label

    def _connect_widgets(self):                
        # connect widgets
        self.pushButton_start_grabbing.clicked.connect(self.grabbing_changed)
        self.radioButton_marginals_integral.toggled.connect(
            self.analyze_settings_changed)
        self.radioButton_marginals_cut.toggled.connect(
            self.analyze_settings_changed)
        self.spinBox_marginals_x_cut.editingFinished.connect(
            self.analyze_settings_changed)
        self.spinBox_marginals_y_cut.editingFinished.connect(
            self.analyze_settings_changed)
        self.spinBox_marginals_x_cut_width.editingFinished.connect(
            self.analyze_settings_changed)
        self.radioButton_pdm_not_fit.toggled.connect(
            self.analyze_settings_changed)
        self.spinBox_marginals_y_cut_width.editingFinished.connect(
            self.analyze_settings_changed)
        self.radioButton_pdm_marginal_fit.toggled.connect(
            self.analyze_settings_changed)
        self.pushButton_take_background.clicked.connect(
            self.take_background)
        self.checkBox_remove_background.stateChanged.connect(
            self.state_background_changed)
        self.checkBox_fit_offset.stateChanged.connect(
            self.analyze_settings_changed)
        self.pushButton_roi_set_current_window.clicked.connect(
            self.roi_set_current_window)
        self.pushButton_roi_set_max_window.clicked.connect(
            self.roi_set_max_window)
        self.pushButton_save_image.clicked.connect(
            self.save_image)
        self.doubleSpinBox_exposure_time.editingFinished.connect(
            self.set_exposure_time)

    def _setup_reconnect_dialog(self):
        self.reconnect_dialog = QtWidgets.QDialog(self)
        self.reconnect_dialog.setWindowTitle("Camera reconnect")
        self.reconnect_dialog.setModal(True)

        layout = QtWidgets.QVBoxLayout(self.reconnect_dialog)

        self.reconnect_label = QtWidgets.QLabel("Connection lost. Reconnecting...")

        self.reconnect_gif_label = QtWidgets.QLabel()

        gif_path = os.path.join(os.path.dirname(__file__), "assets", "loading2.gif")
        self.reconnect_movie = QtGui.QMovie(gif_path)

        if self.reconnect_movie.isValid():
            self.reconnect_gif_label.setMovie(self.reconnect_movie)
        else:
            self.reconnect_gif_label.setText("Loading...")

        layout.addWidget(self.reconnect_label)
        layout.addWidget(self.reconnect_gif_label)
        self.reconnect_dialog.resize(260, 140)

    def handle_connection_lost(self):
        if self.reconnect_movie.isValid():
            self.reconnect_movie.start()
        self.reconnect_dialog.show()

    def handle_reconnection_success(self):
        if self.reconnect_movie.isValid():
            self.reconnect_movie.stop()
        self.reconnect_dialog.hide()
        self.change_grabbing_mode(True)

    def update_font_size(self, size_name: str):
        size = size_name.lower()            # "medium" / "large" / "xlarge"
        labels = [self.label_x_center,
                self.label_x_width,
                self.label_y_center,
                self.label_y_width,
                self.label_saturation]
        for label in labels:
            label.setProperty("fontSize", size)
            label.style().unpolish(label)   # make Qt re-evaluate the
            label.style().polish(label)     #

    def update_cam_values(self):
        try:
            exposure_time = self._cam_info["exposure_time"]
            exposure_limits = self._cam_info["exposure_limits"]
            self.doubleSpinBox_exposure_time.setMinimum(exposure_limits[0])
            self.doubleSpinBox_exposure_time.setMaximum(exposure_limits[1])
            self.doubleSpinBox_exposure_time.setValue(exposure_time)
            self.pixel_size = self._cam_info["pixel_size"]
        except KeyError:
            pass

    def set_exposure_time(self):
        val = self.doubleSpinBox_exposure_time.value()
        self.main_signals.set_exposure_time.emit(val)
        #self.requeset_cam_values()

    def requeset_cam_values(self):
        self.main_signals.get_cam_info.emit()

    def pass_cam_info(self, cam_info: dict):#
        self._cam_info = cam_info
        self.update_cam_values()

    def save_image(self):
        if self.current_data is None:
            return

        self.main_signals.get_cam_info.emit()
        img = self.current_data.img
        timestamp = self.current_data.timestamp
        x_center_um = self.current_data.x_center_um
        y_center_um = self.current_data.y_center_um
        x_e_square_um = self.current_data.x_e_square_um
        y_e_square_um = self.current_data.y_e_square_um
        home_path = os.path.expanduser("~")

        now = datetime.now()

        year = str(now.year)
        month = now.month
        month = str(month) if month > 9 else "0" + str(month)
        day = now.day
        day = str(day) if day > 9 else "0" + str(day)

        filepath = home_path + r"/"+ year + month + day + r"_" + self.cam_name\
            + r".h5"

        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(None, 
                                                   "Save file as",
                                                   filepath,  # Starting directory
                                                   "HDF5 Files (*.h5);;All Files (*)"
                                                   )

        if file_path:  # Only proceed if a file was selected
            # Ensure the file has the .h5 extension
            if not file_path.endswith('.h5'):
                file_path += '.h5'

            with h5py.File(file_path, 'w') as f:
                f.create_dataset("image", data=img, dtype='float64')
                f.create_dataset("timestamp", data=timestamp, dtype='float64')
                f.create_dataset("x_center_um", data=x_center_um, dtype='float64')
                f.create_dataset("y_center_um", data=y_center_um, dtype='float64')
                f.create_dataset("x_e_square_um", data=x_e_square_um, dtype='float64')
                f.create_dataset("y_e_square_um", data=y_e_square_um, dtype='float64')

                group = f.create_group('camera_info')
                # Save each key-value pair as an attribute
                for key, value in self._cam_info.items():
                    # Convert None and empty tuples to a placeholder (e.g., empty string or -1)
                    if value is None:
                        value = ''
                    elif isinstance(value, tuple) and len(value) == 0:
                        value = '()'

                    # Save as an attribute
                    group.attrs[key] = value

    def roi_set_max_window(self):
        self.main_signals.set_max_roi.emit()

    def roi_set_current_window(self):
        x_min, x_max, y_min, y_max = self.widget_plot.get_view_range()
        x0 = int(x_min)
        y0 = int(y_min)
        self.main_signals.set_roi.emit(x0, int(x_max), y0, int(y_max))

    def take_background(self):
        self.main_signals.take_background.emit()

    def state_background_changed(self, state: bool):
        self.main_signals.set_remove_background.emit(state)

    def load_marginals(self, color):
        setattr(self.stored_marginals, "show_" + color, True)

    def take_marginals(self, color):
        setattr(self.stored_marginals, "marginals_" + color, self.current_marginals)
        setattr(self.stored_marginals, "show_" + color, True)
        self.stored_marginals.store_marginals(color)

    def del_marginals(self, color):
        setattr(self.stored_marginals, "show_" + color, False)

    def change_marginals_color(self, color: str):
        current_index = getattr(self, f"marginal_{color}_color_index")
        colors = getattr(self, f"marginal_{color}_colors")
        new_index = (current_index + 1) % len(colors)
        setattr(self, f"marginal_{color}_color_index",  new_index)
        new_color = colors[new_index]
        self.update_marginal_button_color(color, new_color)

    def update_marginal_button_color(self, color: str, new_color: str):
        style_sheet  = f"background-color: {new_color}; color: black;"
        for button_type in ["take", "del", "load", "change"]:
            button = getattr(self, f"pushButton_{button_type}_{color}")
            button.setStyleSheet(style_sheet)

    def analyze_settings_changed(self):
        analyze_settings = AnalyzeSettings()

        # Marginals
        self.mx0 = self.spinBox_marginals_x_cut.value()
        self.my0 = self.spinBox_marginals_y_cut.value()
        self.mx_width = self.spinBox_marginals_x_cut_width.value()
        self.my_width = self.spinBox_marginals_y_cut_width.value()
        analyze_settings.marginals_cut =\
            (self.mx0, self.my0, self.mx_width, self.my_width)
        self.set_marginal_cut_value_visible(False)
        if self.radioButton_marginals_integral.isChecked():
            self.marginals_mode = "integral"
        elif self.radioButton_marginals_cut.isChecked():
            self.marginals_mode = "cut"
            self.set_marginal_cut_value_visible(True)
        else:
            self.marginals_mode = "None"
        analyze_settings.marginals_mode = self.marginals_mode

        analyze_settings.fit_offset = self.checkBox_fit_offset.isChecked()

        # Peak detection method
        if self.radioButton_pdm_not_fit.isChecked():
            method = "no_fit"
        if self.radioButton_pdm_marginal_fit.isChecked():
            method = "marginal_fit"
        analyze_settings.detection_method = method

        self.main_signals.updata_analyze_settings.emit(analyze_settings)

    def set_marginal_cut_value_visible(self, visible: bool):
        self.label_marginals_x_cut.setVisible(visible)
        self.spinBox_marginals_x_cut.setVisible(visible)
        self.label_marginals_y_cut.setVisible(visible)
        self.spinBox_marginals_y_cut.setVisible(visible)
        self.label_marginals_x_cut_width.setVisible(visible)
        self.spinBox_marginals_x_cut_width.setVisible(visible)
        self.label_marginals_y_cut_width.setVisible(visible)
        self.spinBox_marginals_y_cut_width.setVisible(visible)


    def change_grabbing_mode(self, mode: bool):
        self.grabbing = not mode
        self.grabbing_changed()

    def grabbing_changed(self):
        if self.grabbing:
            self.grab_thread.quit()   # stop the event loop
            self.grab_thread.wait()   # wait until thread finishes
            self.grab_thread.deleteLater()
            self.main_signals.stop_grabbing.emit()
            self.pushButton_start_grabbing.setText("Start grabbing")
        else:
            # Grab worker
            self.grab_thread = QtCore.QThread(self)
            self.grab_worker = Worker(self.main_signals.grab_last_images.emit)
            self.grab_worker.moveToThread(self.grab_thread)
            self.grab_thread.started.connect(self.grab_worker.start)
            self.grab_thread.start()
            self.main_signals.start_grabbing.emit()
            self.pushButton_start_grabbing.setText("Stop grabbing")

        self.grabbing = not self.grabbing

    def update_img(self, data: AnalyzedData):
        # plot image
        self.current_data = data
        self.label_saturation.setText(f"{data.saturation:.2g}")

        self.widget_plot.clear_plots()
        self.widget_plot.plot_image(data.img)
        if self.marginals_mode == "cut":
            self.widget_plot.set_horizontal_data_line0(self.mx0, 0, data.img.shape[0])
            self.widget_plot.set_horizontal_data_line1(self.mx0 + self.mx_width, 0, data.img.shape[0])
            self.widget_plot.set_vertical_data_line0(self.my0, 0, data.img.shape[1])
            self.widget_plot.set_vertical_data_line1(self.my0 + self.my_width, 0, data.img.shape[1])
            self.marginals_removed = False
        else:
            if not self.marginals_removed:
                self.widget_plot.remove_data_lines()
                self.marginals_removed = True

        # plot marginals
        x, y = data.marginals
        self.current_marginals = data.marginals
        x_ax, y_ax = data.marginals_ax
        self.widget_plot.set_marginals_plot_sidebar_maximum(data.max_pixel_val)
        self.widget_plot.plot_marginals(x_ax, y_ax, x, y)
        if data.marginals_fit is not None:
            x_fit, y_fit = data.marginals_fit
            self.widget_plot.plot_marginals_fit(x_ax, y_ax, x_fit, y_fit)
            self.label_x_center.setText(f"{data.x_center_um:.4g}")
            self.label_y_center.setText(f"{data.y_center_um:.4g}")
            self.label_x_width.setText(f"{data.x_e_square_um:.4g}")
            self.label_y_width.setText(f"{data.y_e_square_um:.4g}")

        # plot stored marginals
        if self.stored_marginals.show_yellow:
            self.widget_plot.plot_marginals_yellow(x_ax, y_ax, 
                self.stored_marginals.marginals_yellow[0],
                self.stored_marginals.marginals_yellow[1],
                color=self.marginal_yellow_colors[self.marginal_yellow_color_index])
        if self.stored_marginals.show_green:
            self.widget_plot.plot_marginals_green(x_ax, y_ax, 
                self.stored_marginals.marginals_green[0],
                self.stored_marginals.marginals_green[1],
                color=self.marginal_green_colors[self.marginal_green_color_index])
        if self.stored_marginals.show_blue:
            self.widget_plot.plot_marginals_blue(x_ax, y_ax, 
                self.stored_marginals.marginals_blue[0],
                self.stored_marginals.marginals_blue[1],
                color=self.marginal_blue_colors[self.marginal_blue_color_index])

    def closeEvent(self, event):
        self.main_signals.close_cam.emit(self.cam_name)

class Worker(QtCore.QObject):
    data = QtCore.pyqtSignal(int)

    def __init__(self, func, interval_time:int=100):
        super().__init__()
        self.func = func
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(interval_time) # in ms
        self._timer.timeout.connect(self.func)

    @QtCore.pyqtSlot()
    def start(self):
        self._timer.start()

    @QtCore.pyqtSlot()
    def stop(self):
        self._timer.stop()

if __name__ == "__main__":
    main_signals = CamAppSignals()
    gui_signals = GuiCamAppSignals()
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion") 
    window = CamAppWindow(main_signals=main_signals, gui_signals=gui_signals)
    window.show()
    sys.exit(app.exec())