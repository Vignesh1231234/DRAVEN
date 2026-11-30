"""DRAVEN Cognitive Engine — Python intelligence layer.

Beyond Intelligence.

All capabilities in this package are real. Where a capability is unavailable
(no model installed, no backend compiled, no network) the system reports that
explicitly instead of simulating success.
"""

__version__ = "0.1.0"
__tagline__ = "Beyond Intelligence."

from .config import Config

__all__ = ["Config", "__version__", "__tagline__"]
