"""Shared presentation of configured inspection results."""
from collections.abc import Mapping
import math
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PySide6.QtGui import QColor


def ramp_inspection_value(config, ramp_refs, results):
    """Return the raw input for ramps explicitly backed by the same raw source.

    Ambiguous or unavailable bindings produce no marker. Never infer an
    elevation from a factor name or use a normalized value as a ramp coordinate.
    """
    surfaces = config.get_section("surfaces") or {}
    factors = config.get_section("factors") or {}
    sources = set()
    for ref in ramp_refs:
        matches = [surface for surface in surfaces.values()
                   if surface.get("op") == "ramp" and surface.get("color_ramp") == ref]
        if not matches:
            return None
        for surface in matches:
            factor = factors.get(surface.get("input_factor"), {})
            source = surface.get("source")
            if factor.get("op") != "raw_source" or factor.get("sources") != [source]:
                return None
            sources.add(source)
    if len(sources) != 1:
        return None
    source = next(iter(sources))
    values = {float(item["raw"]) for item in results.values()
              if item.get("source") == source and isinstance(item.get("raw"), (int,float))
              and math.isfinite(item["raw"])}
    return next(iter(values)) if len(values) == 1 else None


class InspectionValuesWidget(QWidget):
    """Display configured raw and mapped values, plus the current ramp color."""

    def __init__(self, specs, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.labels = {}
        for name in specs:
            layout.addWidget(QLabel(name.replace("_", " ").title()+":"))
            self.labels[name] = QLabel("--")
            layout.addWidget(self.labels[name])
        self.swatch = QLabel("Ramp: --")
        layout.addWidget(self.swatch)
        layout.addStretch()

    def apply_results(self, results):
        """Display values in configuration order."""
        for name, label in self.labels.items():
            item = results.get(name, {})
            raw, factor = item.get("raw"), item.get("factor")
            raw_text = f"{raw:.1f}" if isinstance(raw,(int,float)) else str(raw) if raw is not None else "--"
            factor_text = f"{factor:.2f}" if isinstance(factor,(int,float)) else str(factor) if factor is not None else None
            label.setText(f"{factor_text} ({raw_text})" if factor_text is not None else raw_text)

    def set_color(self, rgba):
        """Show current interpolated ramp color, not the rendered pixel."""
        if rgba is None:
            self.swatch.setText("              ")
            self.swatch.setStyleSheet("")
            return
        color = QColor(*rgba)
        #self.swatch.setText(f"Ramp: {color.name().upper()}")
        foreground = "black" if color.lightness() > 128 else "white"
        self.swatch.setStyleSheet(f"background: {color.name()}; color: {foreground}; padding: 3px;")
