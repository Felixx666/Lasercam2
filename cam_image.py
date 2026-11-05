from PyQt5 import QtWidgets

import pyqtgraph as pg
import numpy as np
from dataclasses import dataclass

pg.setConfigOption("imageAxisOrder", "row-major")


class CamImage(pg.GraphicsLayoutWidget):
    def __init__(self, parent = None):
        super().__init__(parent)

        "graphic items"
        self.image_box = self.addViewBox(row=0, col=1)
        self.image = pg.ImageItem()
        self.image_box.addItem(self.image)
        self.image_box.setAspectLocked(True)
        self.gradient = pg.GradientEditorItem(orientation = "right")
        self.gradient.loadPreset("flame") # other options: thermal, flame, inferno, 
        self.gradient.sigGradientChangeFinished.connect(self.updateImageColor)
        self.addItem(self.gradient, row = 1, col = 3)
        self.marg_y_box = self.addPlot(row=0, col=0)
        self.marg_x_box = self.addPlot(row=1, col=1)

        "settings of graphic items"
        self.ci.layout.setColumnMaximumWidth(0, 150)
        self.ci.layout.setRowMaximumHeight(1, 150)
        self.marg_x_box.showGrid(x=True, y=True)
        self.marg_y_box.showGrid(x=True, y=True)
        self.marg_x_box.setXLink(self.image_box)
        self.marg_y_box.setYLink(self.image_box)

        "start values"
        self.marg_x_box.enableAutoRange(pg.ViewBox.YAxis)
        self.marg_y_box.enableAutoRange(pg.ViewBox.XAxis)
        self.updateImageColor()

        "data storage"
        self.marg_x = self.marg_x_box.plot()
        self.marg_y = self.marg_y_box.plot()
        self.marg_x_yellow = self.marg_x_box.plot()
        self.marg_y_yellow = self.marg_y_box.plot()
        self.marg_x_red = self.marg_x_box.plot() 
        self.marg_y_red = self.marg_y_box.plot()
        self.marg_x_green = self.marg_x_box.plot()
        self.marg_y_green = self.marg_y_box.plot()
        self.marg_x_blue = self.marg_x_box.plot()
        self.marg_y_blue = self.marg_y_box.plot()
        self.marg_x_fit = self.marg_x_box.plot()
        self.marg_y_fit = self.marg_y_box.plot()

        # Add line segments 
        self.horizontal_data_line0 = pg.PlotDataItem(pen='b')
        self.horizontal_data_line1 = pg.PlotDataItem(pen="#5A64B4")
        self.vertical_data_line0 = pg.PlotDataItem(pen='b')
        self.vertical_data_line1 = pg.PlotDataItem(pen='#5A64B4')

    def get_view_range(self):
        x_range, y_range = self.image_box.viewRange()
        x_min, x_max = x_range
        y_min, y_max = y_range
        return x_min, x_max, y_min, y_max

    def set_horizontal_data_line0(self, y_pos, x_min, x_max):
        self.image_box.addItem(self.horizontal_data_line0)
        self.horizontal_data_line0.setData([x_min, x_max], [y_pos, y_pos])

    def set_horizontal_data_line1(self, y_pos, x_min, x_max):
        self.image_box.addItem(self.horizontal_data_line1)
        self.horizontal_data_line1.setData([x_min, x_max], [y_pos, y_pos])

    def set_vertical_data_line0(self, x_pos, y_min, y_max):
        self.image_box.addItem(self.vertical_data_line0)
        self.vertical_data_line0.setData([x_pos, x_pos], [y_min, y_max])

    def set_vertical_data_line1(self, x_pos, y_min, y_max):
        self.image_box.addItem(self.vertical_data_line1)
        self.vertical_data_line1.setData([x_pos, x_pos], [y_min, y_max])


    def remove_data_lines(self):
        """Remove the horizontal data line from the view."""
        self.image_box.removeItem(self.horizontal_data_line0)
        self.image_box.removeItem(self.horizontal_data_line1)
        self.image_box.removeItem(self.vertical_data_line0)
        self.image_box.removeItem(self.vertical_data_line1)

    def updateImageColor(self):
        self.image.setLookupTable(self.gradient.getLookupTable(300))

    def clear_plots(self):
        """removes all image data
        """
        self.image.clear()
        self.marg_x.clear()
        self.marg_y.clear()
        self.marg_x_fit.clear()
        self.marg_y_fit.clear()
        self.clear_marginal_plots()

    def clear_marginal_plots(self):
        """Removes all marginal plots."""
        self.marg_x_yellow.clear()
        self.marg_y_yellow.clear()
        self.marg_x_yellow.setData([], [])
        self.marg_y_yellow.setData([], [])

        self.marg_x_red.clear()
        self.marg_y_red.clear()
        self.marg_x_red.setData([], [])
        self.marg_y_red.setData([], [])

        self.marg_x_green.clear()
        self.marg_y_green.clear()
        self.marg_x_green.setData([], [])
        self.marg_y_green.setData([], [])

        self.marg_x_blue.clear()
        self.marg_y_blue.clear()
        self.marg_x_blue.setData([], [])
        self.marg_y_blue.setData([], [])

    def plot_image(self, image):
        """
        Plots full image
        
        Parameters
        ----------
        image : 2D array
            image data
        """
        self.image.setImage(image)

    def set_x_axis_range(self, ax_x):
        self.marg_x_box.setXRange(ax_x[0], ax_x[-1])

    def set_y_axis_range(self, ax_y):
        self.marg_y_box.setYRange(ax_y[0], ax_y[-1])

    def plot_marginals(self, ax_x, ax_y, marg_x, marg_y):
        self.marg_x.setData(ax_x, marg_x)
        self.marg_y.setData(marg_y, ax_y)

    def plot_marginals_fit(self, ax_x, ax_y, marg_x, marg_y):
        self.marg_x_fit.setData(ax_x, marg_x, pen="m")
        self.marg_y_fit.setData(marg_y, ax_y, pen="m")

    def plot_marginals_yellow(self, ax_x, ax_y, marg_x, marg_y, 
                              color: str="#E0E02F"):
        self.marg_x_yellow.setData(ax_x, marg_x, pen=color)
        self.marg_y_yellow.setData(marg_y, ax_y, pen=color)

    def plot_marginals_red(self, ax_x, ax_y, marg_x, marg_y, 
                           color: str = "#E02F2F"):
        self.marg_x_red.setData(ax_x, marg_x, pen=color)
        self.marg_y_red.setData(marg_y, ax_y, pen=color)

    def plot_marginals_green(self, ax_x, ax_y, marg_x, marg_y, 
                             color: str= "#55C734"):
        self.marg_x_green.setData(ax_x, marg_x, pen=color)
        self.marg_y_green.setData(marg_y, ax_y, pen=color)

    def plot_marginals_blue(self, ax_x, ax_y, marg_x, marg_y, 
                            color: str="#2C53DB"):
        self.marg_x_blue.setData(ax_x, marg_x, pen=color)
        self.marg_y_blue.setData(marg_y, ax_y, pen=color)

    def set_marginals_plot_sidebar_maximum(self, maximum):
        self.image.setLevels((0, maximum))


    def plot_from_value_buffer(self, vb):
        """plots image from `baslercam_usecam`s `ValueBuffer`
        """
        self.ax_x = np.linspace(vb.x_offset, vb.x_offset+len(vb.marginal_x), len(vb.marginal_x)) * vb.pixelsize_x
        self.ax_y = np.linspace(vb.y_offset, vb.y_offset+len(vb.marginal_y), len(vb.marginal_y)) * vb.pixelsize_y
        self.plot(vb.image_res, vb.marginal_x, vb.marginal_x_fit, vb.marginal_y, vb.marginal_y_fit, self.ax_x, self.ax_y)

    def plot(self, image, marg_x, marg_x_fit, marg_y, marg_y_fit, ax_x, ax_y):
        """
        plots full image and marginal data

        Parameters
        ----------
        image : 2D array
            image data
        marg_x : array
            marginal data along x axis
        marg_y : array
            marginal data along y axis
        ax_x : array
            scale for x axis
        ax_y : array
            scale for y axis
        """
        self.image.setImage(image, rect=[ax_x[0], ax_y[0], ax_x[-1]-ax_x[0],
                                         ax_y[-1]-ax_y[0]])
        self.marg_x.setData(ax_x, marg_x)
        self.marg_y.setData(marg_y, ax_y)
        self.marg_x_fit.setData(ax_x, marg_x_fit, pen = "teal")
        self.marg_y_fit.setData(marg_y_fit, ax_y, pen = "teal")

    def plot_marginal(self, vb, marg_x, marg_y, pen="r"):
        ax_x = np.linspace(vb.x_offset, vb.x_offset+len(marg_x),
                                len(marg_x)) * vb.pixelsize_x
        ax_y = np.linspace(vb.y_offset, vb.y_offset+len(marg_y),
                                len(marg_y)) * vb.pixelsize_y
        self.marg_x.setData(ax_x, marg_x, pen=pen)
        self.marg_y.setData(marg_y, ax_y, pen=pen)

