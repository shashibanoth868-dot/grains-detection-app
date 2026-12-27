"""SpiceAI ML pipeline package (classical ML on engineered features).

See training/features.py for why this is not a CNN, and
training/README_ML.md for how to train / evaluate / predict.
"""

from .features import FEATURE_CONFIG, FEATURE_DIM, extract_features

__all__ = ["FEATURE_CONFIG", "FEATURE_DIM", "extract_features"]
