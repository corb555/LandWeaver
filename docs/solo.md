### 6.2 Activation (Set Solo)

Triggered via a "Solo this step" checkbox on any step that outputs to a buffer.

* **Buffer Rerouting:** The target step's output buffer is temporarily modified to `"_solo"`. The original output
  destination
  is cached in the step's dictionary under the key `_original_buffer`.
* **System Step Activation:** The two canned `_solo` pipeline steps are changed to `enabled: True`, ensuring the render
  engine
  executes the isolated preview.
* **Performance Note:** The rendering engine will process the entire pipeline during Solo mode. Unused buffers will be
  calculated in the background. No rendering optimization is required for this feature.

### 6.3 Interruption & Deactivation (Clear Solo)

Solo mode is highly volatile and intentionally temporary to prevent file corruption.

* **Auto-Clear on Navigation:** Clicking *any* other step in the pipeline immediately deactivates Solo mode.
* **Save Blocking:** If a user attempts to Save while Solo is active, the action is intercepted:
  *"Solo is active. Turn off Solo before saving. `[Turn Off Solo]` `[Cancel]`"*.
* **Deactivation Process:**
    1. The target step's buffer is restored using the value stored in `_original_buffer`.
    2. The `_original_buffer` key is deleted from the step.
    3. The canned `_solo` pipeline steps are reverted to `enabled: False`.

---