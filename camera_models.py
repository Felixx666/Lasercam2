"""Storing of camera specific properties. Add new camera models if missing."""
from dataclasses import dataclass, field
from typing import List, Tuple

@dataclass
class CameraFeatures:
    """
    class to keep track of cameras supported features not directly stored on camera
    """
    pixelsize: float # pixelsize in micrometer (um)
    pixelformats: List[str] = field(default_factory=lambda: ["Mono8","Mono12","Mono12p"])
    binningmodes: List[Tuple[str, str]] = field(default_factory=lambda: [(x,y) for x in ["Sum","Average"] for y in ["Sum","Average"]])
    binningfactors: List[Tuple[int, int]] = field(default_factory=lambda: [(x,y) for x in [1,2,3,4] for y in [1,2,3,4]])


camera_models={
    "acA1920-40um": CameraFeatures(binningmodes = [("Sum","Sum")], pixelsize = 5.86),
    "acA1920-155um": CameraFeatures(binningmodes = [("Sum","Sum")], pixelsize = 5.86),
    "acA2040-55um": CameraFeatures(pixelsize = 3.45),
    "acA2040-90um": CameraFeatures(binningmodes = [("Sum","Sum")], pixelsize = 5.5),
    "acA4024-29um": CameraFeatures(pixelsize = 1.85),
    "daA2500-14um": CameraFeatures(pixelformats = ["Mono8","Mono12"], binningmodes = [("Sum","Average"), ("Average","Average")], binningfactors = [(x,y) for x in [1,2,4] for y in [1,2,3,4]], pixelsize = 2.2),
    "daA3840-45um": CameraFeatures(binningfactors = [(x,y) for x in [1,2,4] for y in [1,2,4]], pixelsize = 2.0),
    }
