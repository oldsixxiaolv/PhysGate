"""Moist atmospheric thermodynamics and hydrostatic thickness helpers."""
from __future__ import annotations


def virtual_temperature(temp_k, mixing_ratio):
    """Compute virtual temperature T_v = T * (1 + r / 0.622) / (1 + r) in Kelvin."""
    raise NotImplementedError


def hydrostatic_thickness(p_pa, temp_k, mixing_ratio):
    """Integrate moist hypsometric equation upward from surface (z_0 = 0) in meters."""
    raise NotImplementedError
