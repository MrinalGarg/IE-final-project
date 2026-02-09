"""
Reader package for comprehensive MIP optimization run management.

Provides:
- Instance loading from JSON/CSV
- Model builders for variants (itr1, itr2, project)
- Comprehensive reporting and export
- CLI interface for batch runs
"""

from .instance import Instance, load_instance_json
from .models import (
    build_model_variant_itr1,
    build_model_variant_itr2,
    build_model_variant_project,
    ModelHandles,
)
from .report import summarize_solution, export_json, export_csv

__version__ = "0.1.0"