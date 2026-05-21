---
type: community
cohesion: 0.18
members: 15
---

# CLI Windows Results

**Cohesion:** 0.18 - loosely connected
**Members:** 15 nodes

## Members
- [[WindowInfo]] - code - peekaboo_linux/models.py
- [[_print()]] - code - peekaboo_linux/cli.py
- [[build_parser()]] - code - peekaboo_linux/cli.py
- [[cli.py]] - code - peekaboo_linux/cli.py
- [[error()]] - code - peekaboo_linux/result.py
- [[list_apps()]] - code - peekaboo_linux/backends/windows.py
- [[list_windows()]] - code - peekaboo_linux/backends/windows.py
- [[main()]] - code - peekaboo_linux/cli.py
- [[ok()]] - code - peekaboo_linux/result.py
- [[result.py]] - code - peekaboo_linux/result.py
- [[test_bounds_center_and_element_serialization()]] - code - tests/test_models.py
- [[test_json_envelope_error()]] - code - tests/test_models.py
- [[test_json_envelope_success()]] - code - tests/test_models.py
- [[test_models.py]] - code - tests/test_models.py
- [[windows.py]] - code - peekaboo_linux/backends/windows.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/CLI_Windows_Results
SORT file.name ASC
```

## Connections to other communities
- 5 edges to [[_COMMUNITY_Data Models]]
- 1 edge to [[_COMMUNITY_Project Overview]]
- 1 edge to [[_COMMUNITY_Permission Checks]]
- 1 edge to [[_COMMUNITY_Accessibility Tree]]
- 1 edge to [[_COMMUNITY_Capture Backends]]

## Top bridge nodes
- [[main()]] - degree 11, connects to 3 communities
- [[test_bounds_center_and_element_serialization()]] - degree 3, connects to 2 communities
- [[cli.py]] - degree 4, connects to 1 community
- [[WindowInfo]] - degree 3, connects to 1 community