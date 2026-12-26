"""Downdraft: голосовой агент для Windows и Mac."""
import sys

__version__ = "2.2.0"

if sys.platform == "darwin":
    # остальной код общий: на Mac вместо win работает mac с теми же функциями
    from . import mac as win
    sys.modules[__name__ + ".win"] = win
