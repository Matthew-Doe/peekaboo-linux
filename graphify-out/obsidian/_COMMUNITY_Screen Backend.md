---
type: community
cohesion: 0.32
members: 8
---

# Screen Backend

**Cohesion:** 0.32 - loosely connected
**Members:** 8 nodes

## Members
- [[.list_screens()]] - code - peekaboo_linux/backends/screen.py
- [[CosmicRandrScreenBackend]] - code - peekaboo_linux/backends/screen.py
- [[auto()_1]] - code - peekaboo_linux/backends/screen.py
- [[parse_cosmic_randr()]] - code - peekaboo_linux/backends/screen.py
- [[screen.py]] - code - peekaboo_linux/backends/screen.py
- [[test_cosmic_randr_backend_invokes_list()]] - code - tests/test_screen.py
- [[test_parse_cosmic_randr_outputs()]] - code - tests/test_screen.py
- [[test_screen.py]] - code - tests/test_screen.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Screen_Backend
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Capture Backends]]
- 1 edge to [[_COMMUNITY_Data Models]]

## Top bridge nodes
- [[CosmicRandrScreenBackend]] - degree 5, connects to 2 communities