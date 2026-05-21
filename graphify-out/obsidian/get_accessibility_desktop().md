---
source_file: "peekaboo_linux/backends/accessibility.py"
type: "code"
community: "Accessibility Tree"
location: "L57"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Accessibility_Tree
---

# get_accessibility_desktop()

## Connections
- [[RuntimeError]] - `calls` [INFERRED]
- [[accessibility.py]] - `contains` [EXTRACTED]
- [[assert_atspi_bus_connectable()]] - `calls` [EXTRACTED]
- [[ensure_atspi_bus_address()]] - `calls` [EXTRACTED]
- [[snapshot_accessibility_tree()]] - `calls` [EXTRACTED]
- [[suppress_native_stderr()]] - `calls` [EXTRACTED]
- [[test_accessibility_desktop_errors_when_no_binding()]] - `calls` [INFERRED]
- [[test_accessibility_desktop_uses_gi_atspi_when_pyatspi_missing()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Accessibility_Tree