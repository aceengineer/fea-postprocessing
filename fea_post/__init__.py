# ABOUTME: Main package initialization for FEA post-processing library.
# ABOUTME: Exposes core classes and functions for stress analysis and reporting.

"""
FEA Post-Processing Library

A Python library for parsing, analyzing, and visualizing Finite Element Analysis results.
Supports NASTRAN output files and generic CSV formats.
"""

from fea_post.analysis import StressAnalyzer, StressResult, ElementStress
from fea_post.reporting import HTMLReportGenerator, ReportConfig
from fea_post.visualization import StressPlotter

__version__ = "0.1.0"
__author__ = "AceEngineer"

__all__ = [
    "StressAnalyzer",
    "StressResult",
    "ElementStress",
    "HTMLReportGenerator",
    "ReportConfig",
    "StressPlotter",
]
