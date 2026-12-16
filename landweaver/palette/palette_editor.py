from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSlider, QLabel, QPushButton, QSizePolicy)

from landweaver.helper.inspect_point import inspect_sources
from landweaver.palette.gradient_widget import BlendedGradientWidget
from landweaver.palette.inspection_values import InspectionValuesWidget, ramp_inspection_value
from landweaver.palette.managed_color_table import ManagedColorTable
from landweaver.palette.palette_manager import BlendedPaletteManager


# palette_editor
class BlendedPaletteEditorWidget(QWidget):
    def __init__(self, manager: BlendedPaletteManager, *,
                 pipeline_path: str | Path | None = None):
        super().__init__()
        self.mgr = manager
        self._pipeline_path = pipeline_path

        table_labels = self.mgr.table_labels

        sldr1_left = table_labels["range1"]["high"]
        sldr1_right = table_labels["range1"]["low"]
        sldr2_left = table_labels["range2"]["low"]
        sldr2_right = table_labels["range2"]["high"]

        # Init UI
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # 1. Sliders
        s_layout = QHBoxLayout()
        s_layout.setSpacing(28)

        self.slider1 = self._create_slider(sldr1_left, sldr1_right, self.on_slider_move)
        self.slider2 = self._create_slider(sldr2_left, sldr2_right, self.on_slider_move)

        s_layout.addLayout(self.slider1["layout"])
        s_layout.addLayout(self.slider2["layout"])
        layout.addLayout(s_layout)

        # 2. Main Content Area
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(10)

        self.gradient = BlendedGradientWidget(self.mgr)
        self.table = ManagedColorTable(self.mgr, table_labels)
        self.table.refresh()

        # Connections
        self.table.data_modified.connect(self._update_gradient_preview)

        self.gradient.set_preview_height(self.table.palette_rows_height)
        gradient_column = QVBoxLayout()
        gradient_column.setContentsMargins(0, 0, 0, 0)
        gradient_column.setSpacing(0)
        gradient_column.addSpacing(self.table.header_height)
        gradient_column.addWidget(self.gradient)
        gradient_column.addStretch()

        content_layout.addLayout(gradient_column)
        content_layout.addWidget(self.table, 1, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(content_layout)

        # 3. Action Buttons
        self.action_bar = ActionBar()

        # Connect the signals to the Tab's methods
        self.action_bar.sig_insert.connect(self.on_insert_row)
        self.action_bar.sig_delete.connect(self.on_delete_row)

        self.action_bar.sig_save.connect(self.on_save)
        self.action_bar.sig_inspect.connect(self.on_inspect)

        self._inspection = {}
        self.inspection_values = InspectionValuesWidget(self.mgr.inspect_specs, show_sampled=True)
        layout.addWidget(self.action_bar)
        layout.addWidget(self.inspection_values)
        # Keep Save/Insert/Delete and inspected values below the table, rather
        # than anchoring them to the bottom of a tall Blend workspace.
        layout.addStretch(1)

        self.on_slider_move()

    def _update_gradient_preview(self) -> None:
        """Keep the gradient aligned when palette elevation rows change."""
        self.gradient.set_preview_height(self.table.palette_rows_height)
        self._update_inspected_color()
        self.gradient.update()

    def _update_inspected_color(self) -> None:
        """Refresh marker and swatch from the current palette blend."""
        value = ramp_inspection_value(self.mgr.config_mgr, self.mgr.ramp_refs.values(), self._inspection)
        self.gradient.set_inspected_value(value)
        self.inspection_values.set_color(self.mgr.calculate_row(value)["final"] if value is not None else None)

    def on_save(self) -> None:
        """Save every modified palette managed by this editor."""
        try:
            message = self.mgr.save_palette_files()
        except Exception as exc:
            print(f"❌ Palette save failed: {exc}")
            if hasattr(self.window(), "update_status"):
                self.window().update_status(f"Palette save failed: {exc}")
            return

        if hasattr(self.window(), "update_status"):
            self.window().update_status(message)

    def on_inspect(self, x_3857: float, y_3857: float) -> None:
        """Inspect the manually entered point and apply the returned values."""
        try:
            results = inspect_sources(x_3857, y_3857, config_path=self.mgr.config_path,
                                      pipeline_path=self._pipeline_path)
        except MemoryError as exc:
            print(f"❌ Inspect failed: {exc}")
            if hasattr(self.window(), "update_status"):
                self.window().update_status(f"Inspect failed: {exc}")
            return

        self.apply_inspection_results(results)

        if hasattr(self.window(), "update_status"):
            self.window().update_status(f"✅ Inspected X,Y: {x_3857:.1f}, {y_3857:.1f}")

    def apply_inspection_results(
            self, results: dict, *, latitude: float | None = None,
            longitude: float | None = None,
            sampled_rgb: tuple[int, int, int] | None = None, ) -> None:
        """Display inspection values and set the blend sliders from factor results."""

        self._inspection = results
        self.inspection_values.apply_results(results)
        self.inspection_values.set_sampled_color(sampled_rgb)
        sliders_by_factor = {
            self.mgr.factor_names[0]: self.slider1["slider"],
            self.mgr.factor_names[1]: self.slider2["slider"],
        }

        for slider in sliders_by_factor.values():
            slider.blockSignals(True)

        try:
            for factor_name, inspect_name in self.mgr.factor_controls.items():
                result = results.get(inspect_name, {})
                factor_value = result.get("factor")
                if not isinstance(factor_value, (int, float)):
                    continue

                sliders_by_factor[factor_name].setValue(
                    round(max(0.0, min(1.0, float(factor_value))) * 100))
        finally:
            for slider in sliders_by_factor.values():
                slider.blockSignals(False)

        self.on_slider_move()

    def _create_slider(self, left_label, right_label, callback):
        """
        Creates a custom slider with labels and a callback function.

        This method generates a horizontal slider with customizable left and right
        labels, and a central value label. The slider's value is updated dynamically
        and a tooltip is shown during dragging. The provided callback function is triggered
        whenever the slider's value changes.

        Args:
            left_label (str): The text to display on the left side of the slider.
            right_label (str): The text to display on the right side of the slider.
            callback (Callable[[int], None]): A function to invoke when the slider's value changes.
                The function receives the slider's current value as its argument.

        Returns:
            dict: A dictionary containing the following components:
                - 'layout' (QVBoxLayout): The vertical layout containing the label row and slider.
                - 'slider' (QSlider): The configured horizontal slider.
                - 'value_label' (QLabel): The label displaying the current slider value.
        """
        container = QVBoxLayout()
        container.setSpacing(2)

        # --- Label Row (left / value / right) ---
        label_layout = QHBoxLayout()

        lbl_left = QLabel(left_label.upper())
        lbl_left.setStyleSheet("color: #999; font-size: 10px; font-weight: bold;")

        lbl_value = QLabel("0.50")  # default display
        lbl_value.setStyleSheet("color: #ddd; font-size: 10px; font-weight: bold;")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_right = QLabel(right_label.upper())
        lbl_right.setStyleSheet("color: #999; font-size: 10px; font-weight: bold;")
        lbl_right.setAlignment(Qt.AlignmentFlag.AlignRight)

        label_layout.addWidget(lbl_left)
        label_layout.addStretch()
        label_layout.addWidget(lbl_value)
        label_layout.addStretch()
        label_layout.addWidget(lbl_right)

        # --- Slider ---
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setValue(50)

        # Optional: show tooltip while dragging (nice for matching inspector values)
        slider.setTracking(True)  # updates during drag
        slider.valueChanged.connect(lambda v: slider.setToolTip(f"{v / 100.0:.2f}"))

        slider.valueChanged.connect(callback)

        container.addLayout(label_layout)
        container.addWidget(slider)

        return {"layout": container, "slider": slider, "value_label": lbl_value}

    def on_slider_move(self):
        factor1_value = self.slider1["slider"].value() / 100.0
        factor2_value = self.slider2["slider"].value() / 100.0

        self.mgr.group_slider = factor1_value
        self.mgr.palette_slider = factor2_value

        self.slider1["value_label"].setText(f"{factor1_value:.2f}")
        self.slider2["value_label"].setText(f"{factor2_value:.2f}")

        self.table.update_live_mixes()
        self._update_inspected_color()
        self.gradient.update()

    def refresh_ui(self):
        """Called by MainWindow after loading files."""
        self.table.refresh()
        self.gradient.set_preview_height(self.table.palette_rows_height)
        self._update_inspected_color()
        self.gradient.update()

    def on_insert_row(self):
        # 1. Determine where to insert (midpoint between selected and next)
        curr_row = self.table.currentRow()
        elevs = sorted(self.mgr.get_master_elevations(), reverse=True)

        if curr_row < 0 or curr_row >= len(elevs) - 1:
            # Default: subtract 100 from the lowest elevation
            new_e = elevs[-1] - 100 if elevs else 1000
        else:
            # Midpoint logic
            new_e = (elevs[curr_row] + elevs[curr_row + 1]) / 2.0

        # 2. Update the buffers via manager
        for buf in self.mgr.buffers.values():
            # Use current interpolation to generate the starting color for new stop
            rgba = buf.get_color_at(new_e)
            buf.update_or_add_stop(new_e, *rgba)

        # 3. UI sync
        self.refresh_ui()

    def on_delete_row(self):
        curr_row = self.table.currentRow()
        if curr_row < 0:
            self.window().update_status("Please select a row to delete.")
            return

        # Get the elevation value from the table
        try:
            # 1. Get the QLineEdit from the first column
            widget = self.table.cellWidget(curr_row, 0)
            if not widget:
                return

            elev_to_del = float(widget.text())

            # 2. Remove from all 4 buffers in the manager
            for buf in self.mgr.buffers.values():
                buf.delete_stop(elev_to_del)

            # 3. Clear the highlight tracking
            # (Prevents the 'Apple Blue' ring from looking for a ghost row)
            self.table.clear_selection_tracking()

            # 4. Sync UI
            self.refresh_ui()
            self.window().update_status(f"Deleted elevation stop: {elev_to_del}m")

        except Exception as e:
            print(f"❌ Delete failed: {e}")


class ActionBar(QWidget):
    sig_insert = Signal()
    sig_delete = Signal()
    sig_inspect = Signal(float, float)  # x_3857, y_3857
    sig_save = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        btn_insert = QPushButton("Insert Elevation Row")
        btn_delete = QPushButton("Delete Selected Row")

        lbl_inspect_hint = QLabel("To inspect a location, right click in the render tab")

        btn_save = QPushButton("Save")

        btn_insert.clicked.connect(self.sig_insert.emit)
        btn_delete.clicked.connect(self.sig_delete.emit)
        btn_save.clicked.connect(self.sig_save.emit)

        # Action Layout
        layout.addWidget(btn_save)
        layout.addWidget(btn_insert)
        layout.addWidget(btn_delete)
        layout.addSpacing(30)
        layout.addWidget(lbl_inspect_hint)
