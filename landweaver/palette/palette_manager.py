from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from pygments.lexers import factor

from landweaverserver.render.render_config import RenderConfig
from landweaver.palette.color_ramp import ColorRamp
from landweaver.palette.palette_buffer import PaletteBuffer


@dataclass(frozen=True, slots=True)
class PaletteBinding:
    """Connect a manager buffer slot to a configured ramp."""

    ramp_ref: str
    used_by: str


class PaletteRepository:
    """Shared file access for palette managers."""

    def __init__(self, config_mgr: RenderConfig):
        self.config_mgr = config_mgr

    @staticmethod
    def format_label(value: str) -> str:
        """Convert a configuration identifier to a display label."""
        return value.replace("_", " ").title()

    def resolve_ramp(
            self, ramp_ref: str, *, used_by: str, ) -> Path:
        """Resolve and validate one configured ramp file."""

        if not isinstance(ramp_ref, str) or not ramp_ref.strip():
            raise RuntimeError(f"Palette reference used by '{used_by}' must be a non-empty string.")

        path = self.config_mgr.resolve_file(ramp_ref, used_by=used_by, require_exists=False, )

        if not path.is_file():
            raise RuntimeError(f"Palette file '{ramp_ref}' was not found:\n{path}")

        return path

    def load_buffer(
            self, ramp_ref: str, path: Path, ) -> PaletteBuffer:
        """Load one ramp file into a new PaletteBuffer."""

        try:
            color_ramp = ColorRamp()
            color_ramp.load(path)

            buffer = PaletteBuffer(self.format_label(ramp_ref))
            buffer.load_from_config(color_ramp, path, )

            return buffer

        except Exception as exc:
            raise RuntimeError(f"Unable to load palette file: {path}") from exc

    def reload_buffer(
            self, buffer: PaletteBuffer, path: Path, ) -> None:
        """Reload one existing buffer from disk."""

        try:
            color_ramp = ColorRamp()
            color_ramp.load(path)

            buffer.load_from_config(color_ramp, path, )

        except Exception as exc:
            raise RuntimeError(f"Unable to reload palette file: {path}") from exc

    @staticmethod
    def save_buffer(
            buffer: PaletteBuffer, *, buffer_key: str, ) -> bool:
        """Save one dirty PaletteBuffer.

        Returns:
            True when the buffer was saved.
        """

        if not buffer.is_dirty:
            return False

        if not buffer.file_path:
            print(f"Cannot save {buffer_key}: "
                  "no file path is associated with the buffer.")
            return False

        color_ramp = ColorRamp()
        color_ramp.misc_lines = getattr(buffer, "misc_lines", [], )

        color_ramp.save(buffer.file_path, buffer._data, )

        buffer.is_dirty = False
        return True


class PaletteManagerBase(ABC):
    """Shared palette-manager lifecycle."""

    def __init__(self, config_mgr: RenderConfig):
        self.config_mgr = config_mgr
        self.repository = PaletteRepository(config_mgr)

        self.buffers: dict[str, PaletteBuffer] = {}
        self.ramp_refs: dict[str, str] = {}

    def start(self) -> None:
        """Resolve and load all palettes required by this manager."""
        bindings = self._get_palette_bindings()

        buffers: dict[str, PaletteBuffer] = {}
        ramp_refs: dict[str, str] = {}

        for buffer_key, binding in bindings.items():
            path = self.repository.resolve_ramp(binding.ramp_ref, used_by=binding.used_by, )

            buffers[buffer_key] = self.repository.load_buffer(binding.ramp_ref, path, )
            ramp_refs[buffer_key] = binding.ramp_ref

        self.buffers = buffers
        self.ramp_refs = ramp_refs

    @abstractmethod
    def _get_palette_bindings(self) -> dict[str, PaletteBinding]:
        """Return the palette slots required by the manager."""
        raise NotImplementedError

    @property
    def is_dirty(self) -> bool:
        """Return True when any managed palette has unsaved changes."""
        return any(buffer.is_dirty for buffer in self.buffers.values())

    def get_master_elevations(self) -> list[float]:
        """Return the sorted union of elevations across managed palettes."""
        elevations = set()

        for buffer in self.buffers.values():
            elevations.update(buffer.elevations)

        return sorted(elevations)

    def sync_elevation_change(
            self, old_elev: float, new_elev: float, ) -> None:
        """Change an elevation across every palette managed together."""

        for buffer in self.buffers.values():
            for row in buffer._data:
                if row[0] == old_elev:
                    row[0] = new_elev

            buffer._data.sort(key=lambda row: row[0])
            buffer.is_dirty = True

    def save_palette_files(self) -> str:
        """Save every modified managed palette."""

        try:
            save_count = 0

            for buffer_key, buffer in self.buffers.items():
                if self.repository.save_buffer(buffer, buffer_key=buffer_key, ):
                    save_count += 1

        except Exception as exc:
            raise ValueError("Save Error", f"Failed to save palettes: {exc}", ) from exc

        if not save_count:
            return "No changes to save."

        return (f"Saved {save_count} palette"
                f"{'s' if save_count != 1 else ''}.")

    def reload_palette_files(self) -> str:
        """Reload managed palettes from the current configuration."""

        try:
            bindings = self._get_palette_bindings()

            if set(bindings) != set(self.buffers):
                raise RuntimeError("Palette structure has changed. "
                                   "Restart the palette manager.")

            for buffer_key, binding in bindings.items():
                path = self.repository.resolve_ramp(binding.ramp_ref, used_by=binding.used_by, )

                self.repository.reload_buffer(self.buffers[buffer_key], path, )

                self.ramp_refs[buffer_key] = binding.ramp_ref

        except Exception as exc:
            raise ValueError("Load Error", f"Failed to load palettes: {exc}", ) from exc

        return "Loaded palette files."

    def save_all_palettes(self) -> None:
        """Save every modified managed palette."""
        self.save_palette_files()


class SinglePaletteManager(PaletteManagerBase):
    """Manage one editable palette."""

    BUFFER_KEY = "palette"

    def __init__(
            self, config_mgr: RenderConfig, ramp_ref: str, *, used_by: str = "palette_editor", ):
        super().__init__(config_mgr)

        self.ramp_ref = ramp_ref
        self.used_by = used_by

    def _get_palette_bindings(self) -> dict[str, PaletteBinding]:
        return {
            self.BUFFER_KEY: PaletteBinding(ramp_ref=self.ramp_ref, used_by=self.used_by, )
        }

    @property
    def buffer(self) -> PaletteBuffer:
        """Return the single managed palette buffer."""
        return self.buffers[self.BUFFER_KEY]

    @property
    def label(self) -> str:
        """Return the display label for the selected palette."""
        return self.repository.format_label(self.ramp_ref)

    def select_palette(
            self, ramp_ref: str, *, used_by: str | None = None, ) -> None:
        """Select and load another configured palette."""

        self.ramp_ref = ramp_ref

        if used_by is not None:
            self.used_by = used_by

        if self.buffers:
            self.reload_palette_files()
        else:
            self.start()

    def calculate_row(self, elev: float) -> dict:
        """Return the palette color at one elevation."""
        return {
            self.BUFFER_KEY: self.buffer.get_color_at(elev)
        }


class BlendedPaletteManager(PaletteManagerBase):
    """Manage four color palettes and visualize their two-factor blend.

    The ``blend_editor`` section of render.yml is application metadata for the
    Blend workspace and point inspection. It names the palette files and the
    two blend axes; it does not define the server's compositing pipeline.
    Adjust the two sliders to explore intermediate colors, or inspect a map
    location to populate the configured factor controls from sampled values.

    Configuration:
        type:
            Blend editor layout. Must be ``four_way_blend`` for the supported
            two-axis, four-palette editor.
        factors:
            Mapping of exactly two named blend axes, in YAML order. Each axis
            defines distinct ``low`` and ``high`` endpoint labels. The first
            axis groups the palettes; the second selects within each group.
        low:
            Nonempty label for the low endpoint of this blend axis. Must
            differ from ``high`` and match a key in the palette mapping.
        high:
            Nonempty label for the high endpoint of this blend axis. Must
            differ from ``low`` and match a key in the palette mapping.
        palettes:
            Two-by-two mapping of four palette file references. Outer keys
            match the first axis endpoints and inner keys match the second
            axis endpoints. Each leaf names a color ramp under ``files``.
        inspect:
            Mapping of named raster inspection entries. Each entry identifies
            a source and factor to inspect and may bind the result to a blend
            axis through ``controls``. The palette manager accepts omission;
            point inspection requires at least one entry.
        controls:
            Optional name of a blend axis declared in ``blend_editor.factors``.
            The inspected factor value updates that axis's slider. At most one
            inspection entry may control each axis. Omit to inspect a value
            without controlling a blend slider.
    """

    AXIS_COUNT = 2
    ENDPOINT_COUNT = 2
    FOUR_WAY_BLEND_TYPE = "four_way_blend"

    BUFFER_KEYS = ("group1_pal1", "group1_pal2", "group2_pal1", "group2_pal2",)

    def __init__(self, config_mgr: RenderConfig):
        super().__init__(config_mgr)

        self.group_slider = 0.5
        self.palette_slider = 0.5

        self.factor_names: tuple[str, str] = ("", "")
        self.factor_endpoints: dict[str, tuple[str, str]] = {}
        self.factor_controls: dict[str, str] = {}
        self.inspect_specs: dict[str, dict] = {}

        # These labels remain the compatibility surface consumed by the existing
        # color-table/gradient widgets. Their values come entirely from config.
        self.group1_label = ""
        self.group2_label = ""
        self.palette1_label = ""
        self.palette2_label = ""

    @property
    def config_path(self) -> Path:
        """Return the active render configuration path."""
        return self.config_mgr.config_path

    @property
    def table_labels(self) -> dict[str, dict[str, str]]:
        """Return configured endpoint labels for the blended color table."""
        factor1_name, factor2_name = self.factor_names
        factor1_low, factor1_high = self.factor_endpoints[factor1_name]
        factor2_low, factor2_high = self.factor_endpoints[factor2_name]

        return {
            "range1": {
                "low": self.repository.format_label(factor1_low),
                "high": self.repository.format_label(factor1_high),
            }, "range2": {
                "low": self.repository.format_label(factor2_low),
                "high": self.repository.format_label(factor2_high),
            },
        }

    def format_label(self, value: str) -> str:
        """Convert a configured identifier to a display label."""
        return self.repository.format_label(value)

    def _get_palette_bindings(self) -> dict[str, PaletteBinding]:
        """Resolve and validate the configured two-factor, four-palette blend."""
        config = self.config_mgr.get_section("blend_editor")

        if not isinstance(config, Mapping):
            raise ValueError("Missing or invalid 'blend_editor' configuration.")

        if config.get("type") != self.FOUR_WAY_BLEND_TYPE:
            raise ValueError(f"blend_editor.type must be {self.FOUR_WAY_BLEND_TYPE!r}.")

        factors = config.get("factors")
        if not isinstance(factors, Mapping) or len(factors) != self.AXIS_COUNT:
            raise ValueError("blend_editor.factors must define exactly two factors.")

        def factor_endpoints(name: str, factor: object) -> tuple[str, str]:
            if not isinstance(factor, Mapping):
                raise ValueError(f"blend_editor.factors.{name} must be a mapping.")

            low = factor.get("low")
            high = factor.get("high")

            if not isinstance(low, str) or not low.strip():
                raise ValueError(f"blend_editor.factors.{name}.low must be a non-empty string.")

            if not isinstance(high, str) or not high.strip():
                raise ValueError(f"blend_editor.factors.{name}.high must be a non-empty string.")

            if low == high:
                raise ValueError(f"blend_editor.factors.{name} low and high must differ.")

            return low, high

        factor_names = tuple(factors)
        factor1_name, factor2_name = factor_names

        factor1_low, factor1_high = factor_endpoints(factor1_name, factors[factor1_name])
        factor2_low, factor2_high = factor_endpoints(factor2_name, factors[factor2_name])

        palettes = config.get("palettes")
        if not isinstance(palettes, Mapping):
            raise ValueError("blend_editor.palettes must define a 2x2 palette mapping.")

        expected_outer = {factor1_low, factor1_high}
        if set(palettes) != expected_outer:
            raise ValueError(
                "blend_editor.palettes must have entries for the first factor endpoints: "
                f"{factor1_low!r} and {factor1_high!r}.")

        expected_inner = {factor2_low, factor2_high}

        for outer_name in (factor1_low, factor1_high):
            row = palettes[outer_name]

            if not isinstance(row, Mapping) or set(row) != expected_inner:
                raise ValueError(f"blend_editor.palettes must have entries that match "
                                 f"the second factor endpoints: {factor2_low!r} and "
                                 f"{factor2_high!r}.\n"
                                 f"blend_edit.palettes currently has '{outer_name}'")

        # Slider 1 is HIGH -> LOW; slider 2 is LOW -> HIGH.
        group1_pal1_ref = palettes[factor1_high][factor2_low]
        group1_pal2_ref = palettes[factor1_high][factor2_high]
        group2_pal1_ref = palettes[factor1_low][factor2_low]
        group2_pal2_ref = palettes[factor1_low][factor2_high]

        self.factor_names = factor_names
        self.factor_endpoints = {
            factor1_name: (factor1_low, factor1_high), factor2_name: (factor2_low, factor2_high),
        }

        self.group1_label = self.repository.format_label(factor1_high)
        self.group2_label = self.repository.format_label(factor1_low)
        self.palette1_label = self.repository.format_label(factor2_low)
        self.palette2_label = self.repository.format_label(factor2_high)

        self._load_inspect_config(config.get("inspect"))

        return {
            "group1_pal1": PaletteBinding(ramp_ref=group1_pal1_ref,
                used_by=f"blend_editor.palettes.{factor1_high}.{factor2_low}", ),
            "group1_pal2": PaletteBinding(ramp_ref=group1_pal2_ref,
                used_by=f"blend_editor.palettes.{factor1_high}.{factor2_high}", ),
            "group2_pal1": PaletteBinding(ramp_ref=group2_pal1_ref,
                used_by=f"blend_editor.palettes.{factor1_low}.{factor2_low}", ),
            "group2_pal2": PaletteBinding(ramp_ref=group2_pal2_ref,
                used_by=f"blend_editor.palettes.{factor1_low}.{factor2_high}", ),
        }

    def _load_inspect_config(self, inspect_config) -> None:
        """Store configured inspection entries and their optional factor bindings."""
        if inspect_config is None:
            self.inspect_specs = {}
            self.factor_controls = {}
            return

        if not isinstance(inspect_config, Mapping):
            raise ValueError("blend_editor.inspect must be a mapping.")

        inspect_specs: dict[str, dict] = {}
        factor_controls: dict[str, str] = {}
        valid_factors = set(self.factor_names)

        for inspect_name, spec in inspect_config.items():
            if not isinstance(spec, Mapping):
                raise ValueError(f"Inspection '{inspect_name}' must be a mapping.")

            inspect_specs[inspect_name] = dict(spec)

            controls = spec.get("controls")
            if controls is None:
                continue

            if controls not in valid_factors:
                raise ValueError(
                    f"Inspection '{inspect_name}' controls unknown blend factor {controls!r}.")
            if controls in factor_controls:
                raise ValueError(f"Blend factor '{controls}' is controlled by both "
                                 f"'{factor_controls[controls]}' and '{inspect_name}'.")

            factor_controls[controls] = inspect_name

        self.inspect_specs = inspect_specs
        self.factor_controls = factor_controls

    def calculate_row(self, elev: float) -> dict:
        """Calculate source and blended colors for one elevation."""

        group1_pal1 = self.buffers["group1_pal1"].get_color_at(elev)
        group1_pal2 = self.buffers["group1_pal2"].get_color_at(elev)
        group2_pal1 = self.buffers["group2_pal1"].get_color_at(elev)
        group2_pal2 = self.buffers["group2_pal2"].get_color_at(elev)

        group1_mix = self._lerp_colors(group1_pal1, group1_pal2, self.palette_slider)
        group2_mix = self._lerp_colors(group2_pal1, group2_pal2, self.palette_slider)
        final_mix = self._lerp_colors(group1_mix, group2_mix, self.group_slider)

        return {
            "final": final_mix, "group1_mix": group1_mix, "group2_mix": group2_mix,
            "group1_pal1": group1_pal1, "group1_pal2": group1_pal2, "group2_pal1": group2_pal1,
            "group2_pal2": group2_pal2,
        }

    @staticmethod
    def _lerp_colors(
            c1, c2, t: float, ) -> tuple[int, int, int, int]:
        """Linearly interpolate between two RGBA colors."""

        return tuple(int(round(c1[index] * (1 - t) + c2[index] * t)) for index in range(4))
