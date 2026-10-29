"""Prepare clean LaTeX sources for arXiv or journal submission."""
from .core import strip_comments, remove_commands, remove_environments, clean_tex, referenced_files, build_submission

__version__ = "0.1.0"
__all__ = ["strip_comments", "remove_commands", "remove_environments", "clean_tex", "referenced_files",
           "build_submission"]
