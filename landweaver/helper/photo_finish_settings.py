"""Immutable configuration for LandWeaver's Pillow display adjustments."""
from __future__ import annotations

from dataclasses import dataclass, fields
from math import isfinite
from typing import Mapping

DEFAULT_GAMMA = 1.0
MIN_GAMMA = 0.5
MAX_GAMMA = 1.5
MIN_ADJUSTMENT = -100.0
MAX_ADJUSTMENT = 100.0
MAX_SHARPEN = 100.0


@dataclass(frozen=True, slots=True)
class PhotoFinishSettings:
    """Validated settings for the Pillow display adjustments.

    Parameters follow familiar photo-editor conventions. Zero is neutral for
    all controls except gamma; gamma 1.0 is neutral and values above 1 brighten
    midtones. Only contrast and saturation are implemented by the current viewer.
    Other fields are retained for existing configuration files and must be neutral
    when enabled.

    Args:
        enabled: Whether to apply any adjustments.
        shadows: Shadow correction in [-100, 100]; positive lifts shadows.
        highlights: Highlight correction in [-100, 100]; negative darkens.
        gamma: Midtone gamma in [0.5, 1.5]; values above 1 brighten.
        contrast: Tonal contrast in [-100, 100]; positive increases contrast.
        saturation: Color intensity adjustment in [-100, 100].
        sharpen: Edge-aware luminance sharpening strength in [0, 100].

    Raises:
        ValueError: If settings are out of range or non-finite.
        TypeError: If a field has an incompatible type.
    """

    enabled: bool = True
    shadows: float = 0.0
    highlights: float = 0.0
    gamma: float = DEFAULT_GAMMA
    contrast: float = 0.0
    sharpen: float = 0.0
    saturation: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            raise TypeError("Photo Finish 'enabled' must be a boolean.")

        bounds = {
            "shadows": (MIN_ADJUSTMENT, MAX_ADJUSTMENT),
            "highlights": (MIN_ADJUSTMENT, MAX_ADJUSTMENT),
            "gamma": (MIN_GAMMA, MAX_GAMMA),
            "contrast": (MIN_ADJUSTMENT, MAX_ADJUSTMENT),
            "sharpen": (0.0, MAX_SHARPEN),
            "saturation": (MIN_ADJUSTMENT, MAX_ADJUSTMENT),
        }
        for name, (minimum, maximum) in bounds.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Photo Finish '{name}' must be numeric, got {value!r}.")
            if not isfinite(value) or not minimum <= value <= maximum:
                raise ValueError(
                    f"Photo Finish '{name}' must be finite and in "
                    f"[{minimum:g}, {maximum:g}], got {value!r}."
                )

    @classmethod
    def from_mapping(cls, config: Mapping[str, object]) -> "PhotoFinishSettings":
        """Construct settings from a mapping, optionally under ``photo_finish``.

        Args:
            config: Flat parameter mapping or mapping with ``photo_finish`` key.
                Missing parameters use neutral defaults. Unknown keys are errors.

        Returns:
            Immutable validated settings.

        Raises:
            TypeError: If config or its section is not a mapping.
            ValueError: If unknown keys or invalid values are supplied.
        """
        if not isinstance(config, Mapping):
            raise TypeError("Photo Finish settings must be a mapping.")
        values = config.get("photo_finish", config)
        if not isinstance(values, Mapping):
            raise TypeError("'photo_finish' must be a mapping.")
        valid_names = {field.name for field in fields(cls)}
        unexpected = set(values) - valid_names
        if unexpected:
            raise ValueError(f"Unknown Photo Finish settings: {sorted(unexpected)!r}.")
        return cls(**values)

    @property
    def is_neutral(self) -> bool:
        """Whether applying these settings leaves every source pixel unchanged."""
        return not self.enabled or (
            self.shadows == 0
            and self.highlights == 0
            and self.gamma == DEFAULT_GAMMA
            and self.contrast == 0
            and self.sharpen == 0
            and self.saturation == 0
        )

