---
type: community
cohesion: 0.50
members: 4
---

# CLI Tests

**Cohesion:** 0.50 - moderately connected
**Members:** 4 nodes

## Members
- [[test_cli.py]] - code - tests/test_cli.py
- [[test_click_invokes_absolute_coordinates()]] - code - tests/test_cli.py
- [[test_permissions_status_json_outputs_envelope()]] - code - tests/test_cli.py
- [[test_type_invokes_input_backend()]] - code - tests/test_cli.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/CLI_Tests
SORT file.name ASC
```
