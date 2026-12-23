"""Shared paths of the E0 analysis scripts (repo root found from this file; no machine-specific path)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SRV = (ROOT / "server").as_posix()
SESSIONS = SRV + "/data/sessions/"
CALIB = SRV + "/data/camera_params/camera_params_lens_1.5.yaml"
sys.path.insert(0, SRV)
sys.path.insert(0, SRV + "/tools/experiments")
