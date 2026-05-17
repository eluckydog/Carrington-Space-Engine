# Carrington Space Engine — Core Package
"""A pluggable space weather engine calibrated by the 1859 Carrington event."""

__version__ = "1.0.0"

from .dst_model_v2 import DstEvolutionModelV2
from .event_params import EVENT_PARAMS, get_event_params
from .cross_calibrate import CrossCalibrator
from .cme_propagation import CMEPropagation
from .constants import AU, DAY, YEAR, GMsun, EARTH_RADIUS

# Re-export for convenience
DstV2 = DstEvolutionModelV2

# Pluggable environment components
from .earth_environ.dipole_tilt import DipoleTilt
from .earth_environ.pressure_correction import PressureCorrection
from .earth_environ.atmosphere import Atmosphere
from .earth_environ.pluggable_engine import PluggableEngine

__all__ = [
    "DstEvolutionModelV2", "DstV2",
    "EVENT_PARAMS", "get_event_params",
    "CrossCalibrator",
    "CMEPropagation",
    "DipoleTilt", "PressureCorrection", "Atmosphere", "PluggableEngine",
    "AU", "DAY", "YEAR", "GMsun", "EARTH_RADIUS",
]
