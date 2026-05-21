---
type: community
cohesion: 0.15
members: 28
---

# Capture Backends

**Cohesion:** 0.15 - loosely connected
**Members:** 28 nodes

## Members
- [[.capture()]] - code - peekaboo_linux/backends/capture.py
- [[.capture()_2]] - code - peekaboo_linux/backends/capture.py
- [[.capture()_1]] - code - peekaboo_linux/backends/capture.py
- [[.center()]] - code - peekaboo_linux/models.py
- [[.command_for()]] - code - peekaboo_linux/backends/capture.py
- [[.command_for()_2]] - code - peekaboo_linux/backends/capture.py
- [[.command_for()_1]] - code - peekaboo_linux/backends/capture.py
- [[.command_for()_3]] - code - peekaboo_linux/backends/capture.py
- [[.to_dict()]] - code - peekaboo_linux/models.py
- [[.to_dict()_2]] - code - peekaboo_linux/models.py
- [[Bounds]] - code - peekaboo_linux/models.py
- [[CaptureBackend]] - code - peekaboo_linux/backends/capture.py
- [[CaptureError]] - code - peekaboo_linux/backends/capture.py
- [[CaptureManager]] - code - peekaboo_linux/backends/capture.py
- [[CaptureResult]] - code - peekaboo_linux/models.py
- [[CosmicScreenshotBackend]] - code - peekaboo_linux/backends/capture.py
- [[GrimBackend]] - code - peekaboo_linux/backends/capture.py
- [[XdgPortalBackend]] - code - peekaboo_linux/backends/capture.py
- [[auto()]] - code - peekaboo_linux/backends/capture.py
- [[capture.py]] - code - peekaboo_linux/backends/capture.py
- [[test_capture.py]] - code - tests/test_capture.py
- [[test_capture_auto_order_prefers_cosmic_on_cosmic()]] - code - tests/test_capture.py
- [[test_capture_auto_order_uses_grim_when_not_cosmic()]] - code - tests/test_capture.py
- [[test_capture_manager_skips_cosmic_for_stdout()]] - code - tests/test_capture.py
- [[test_cosmic_screenshot_command_writes_path()]] - code - tests/test_capture.py
- [[test_cosmic_screenshot_suppresses_helper_stdout()]] - code - tests/test_capture.py
- [[test_grim_area_capture_crops_geometry()]] - code - tests/test_capture.py
- [[test_grim_screen_command_stdout()]] - code - tests/test_capture.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Capture_Backends
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Data Models]]
- 1 edge to [[_COMMUNITY_Screen Backend]]
- 1 edge to [[_COMMUNITY_CLI Windows Results]]
- 1 edge to [[_COMMUNITY_Accessibility Tree]]

## Top bridge nodes
- [[Bounds]] - degree 14, connects to 3 communities
- [[CaptureResult]] - degree 10, connects to 1 community
- [[CaptureError]] - degree 8, connects to 1 community