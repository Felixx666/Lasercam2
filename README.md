# Lasercam 2.0

A desktop application for live laser beam profiling with Basler cameras.
It shows the camera image in real time, calculates the beam's position and
1/e² width, and can record these values over time to HDF5 files.

Several cameras can be connected at once, each in its own window. A built-in
simulated camera lets you try the application without any hardware.

## Features

- **Live view** of the camera image with x and y marginals (the intensity
  profiles along each axis)
- **Beam analysis** with a Gaussian fit to the marginals, giving the beam
  center and 1/e² width in µm, plus the sensor saturation
- **Marginal modes**: *Integral* (sum over the whole image) or *Cut* (sum over
  a chosen strip)
- **Background subtraction**: take a background image and subtract it from
  every frame
- **Region of interest**: crop the sensor to the current view, or reset to the
  full sensor
- **Exposure time** control
- **Reference profiles**: store up to three marginals (yellow, green, blue) and
  overlay them on the live data for comparison
- **Save image**: write the current frame and its beam values to an `.h5` file
- **Recording**: log beam values from all connected cameras at a fixed
  sampling interval
- **Auto-reconnect** when a camera connection is lost
- **Adjustable font size** (Medium, Large, XLarge)

## Requirements

- Python 3 (developed with Python 3.14)
- A Basler camera, or the built-in simulated camera
- For real cameras, it is recommended to install the
  [Basler pylon Camera Software Suite](https://www.baslerweb.com/en/software/pylon/),
  which provides the USB and GigE drivers

Python dependencies are listed in [requirements.txt](requirements.txt):
PyQt5, pyqtgraph, numpy, scipy, h5py and pypylon.

## Installation

```bash
git clone <repository-url>
cd Lasercam2
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Usage

Start the application:

```bash
python main.py
```

1. Click **Scan** to search for connected cameras. `simulatedCam` is always
   listed.
2. Select a camera and click **Connect**. A separate window opens for that
   camera.
3. In the camera window, click **Start grabbing** to begin the live view.
4. Choose **Marginal Fit** under *Analyze* to calculate beam center and width.

### Recording

In the main window:

1. Enter an output **folder path**. The folder is created if it does not
   exist.
2. Set the **sampling interval** in seconds.
3. Click **Start Record**, then **Stop Record** when finished.

One file named `<camera name>.h5` is written per connected camera. Existing
files with the same name are overwritten.

### Output files

Recorded files contain one entry per sample in these datasets:

| Dataset         | Description              |
|-----------------|--------------------------|
| `x_center_um`   | Beam center, x (µm)      |
| `y_center_um`   | Beam center, y (µm)      |
| `x_e_square_um` | 1/e² beam width, x (µm)  |
| `y_e_square_um` | 1/e² beam width, y (µm)  |
| `timestamp`     | Unix time (s)            |

Images saved with **Save Image** additionally contain an `image` dataset and a
`camera_info` group whose attributes hold the camera settings.

Example of reading a recording:

```python
import h5py

with h5py.File("simulatedCam.h5", "r") as f:
    x = f["x_center_um"][:]
    w = f["x_e_square_um"][:]
```

## Project structure

| Path                         | Contents                                         |
|------------------------------|--------------------------------------------------|
| `main.py`                    | Entry point, camera discovery and recording      |
| `gui_manager.py`             | Main window                                      |
| `cam_app.py`                 | Per-camera image acquisition and beam analysis   |
| `cam_app_window.py`          | Per-camera window                                |
| `cam_image.py`               | Image and marginal plots (pyqtgraph)             |
| `camera_driver.py`           | Wrapper around the Basler pylon API              |
| `simulated_camera_driver.py` | Simulated camera for testing without hardware    |
| `math_modules/`              | Fitting and beam calculation helpers             |
| `qt_designer_files/`         | Qt Designer `.ui` files and generated Python     |
