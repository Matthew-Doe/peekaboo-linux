# Graph Report - .  (2026-05-21)

## Corpus Check
- Corpus is ~4,337 words - fits in a single context window. You may not need a graph.

## Summary
- 172 nodes · 266 edges · 13 communities (11 shown, 2 thin omitted)
- Extraction: 73% EXTRACTED · 27% INFERRED · 0% AMBIGUOUS · INFERRED: 73 edges (avg confidence: 0.74)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Capture Backends|Capture Backends]]
- [[_COMMUNITY_Data Models|Data Models]]
- [[_COMMUNITY_Input Backend|Input Backend]]
- [[_COMMUNITY_Accessibility Tree|Accessibility Tree]]
- [[_COMMUNITY_CLI Windows Results|CLI Windows Results]]
- [[_COMMUNITY_Project Overview|Project Overview]]
- [[_COMMUNITY_MCP Adapter Runtime|MCP Adapter Runtime]]
- [[_COMMUNITY_Node Package Metadata|Node Package Metadata]]
- [[_COMMUNITY_Permission Checks|Permission Checks]]
- [[_COMMUNITY_Screen Backend|Screen Backend]]
- [[_COMMUNITY_Backend Package|Backend Package]]
- [[_COMMUNITY_Package Root|Package Root]]

## God Nodes (most connected - your core abstractions)
1. `YdotoolInputBackend` - 17 edges
2. `Bounds` - 14 edges
3. `main()` - 11 edges
4. `CaptureResult` - 10 edges
5. `CosmicScreenshotBackend` - 10 edges
6. `snapshot_accessibility_tree()` - 9 edges
7. `SnapshotStore` - 8 edges
8. `get_accessibility_desktop()` - 8 edges
9. `CaptureError` - 8 edges
10. `CaptureBackend` - 8 edges

## Surprising Connections (you probably didn't know these)
- `test_bounds_center_and_element_serialization()` --calls--> `Bounds`  [INFERRED]
  tests/test_models.py → peekaboo_linux/models.py
- `_snapshot()` --calls--> `Bounds`  [INFERRED]
  tests/test_snapshot.py → peekaboo_linux/models.py
- `test_resolve_element_rejects_ambiguous_label()` --calls--> `Bounds`  [INFERRED]
  tests/test_snapshot.py → peekaboo_linux/models.py
- `test_bounds_center_and_element_serialization()` --calls--> `UIElement`  [INFERRED]
  tests/test_models.py → peekaboo_linux/models.py
- `test_permissions_status_contains_required_checks()` --calls--> `collect_permissions()`  [INFERRED]
  tests/test_permissions.py → peekaboo_linux/permissions.py

## Hyperedges (group relationships)
- **MVP Command Surface** — readme_visual_perception, readme_input_control, readme_state_listing [EXTRACTED 1.00]

## Communities (13 total, 2 thin omitted)

### Community 0 - "Capture Backends"
Cohesion: 0.15
Nodes (14): auto(), CaptureBackend, CaptureError, CaptureManager, CosmicScreenshotBackend, GrimBackend, XdgPortalBackend, Bounds (+6 more)

### Community 1 - "Data Models"
Cohesion: 0.13
Nodes (12): AppInfo, ScreenInfo, Snapshot, UIElement, default_snapshot_root(), _flatten(), resolve_element(), SnapshotStore (+4 more)

### Community 2 - "Input Backend"
Cohesion: 0.14
Nodes (11): Readiness, YdotoolInputBackend, test_ydotool_click_command(), test_ydotool_click_runs_move_then_click(), test_ydotool_click_smoke(), test_ydotool_hotkey_command_uses_legacy_key_surface(), test_ydotool_hotkey_invalid_key_raises_error(), test_ydotool_hotkey_normalizes_return_to_enter() (+3 more)

### Community 3 - "Accessibility Tree"
Cohesion: 0.20
Nodes (17): assert_atspi_bus_connectable(), _child_at(), _child_count(), discover_atspi_bus_address(), ensure_atspi_bus_address(), get_accessibility_desktop(), _name(), _role() (+9 more)

### Community 4 - "CLI Windows Results"
Cohesion: 0.18
Nodes (11): list_apps(), list_windows(), build_parser(), main(), _print(), WindowInfo, error(), ok() (+3 more)

### Community 5 - "Project Overview"
Cohesion: 0.14
Nodes (12): root, serverPath, COSMIC Wayland Target, Development Checks, Input Control Commands, Linux Desktop Automation, MVP Commands, Node 22 MCP Adapter (+4 more)

### Community 6 - "MCP Adapter Runtime"
Cohesion: 0.24
Nodes (10): server, transport, baseCommand, buildPeekabooCommand(), buildPeekabooEnv(), discoverWaylandDisplay(), runPeekabooTool(), toolDefinitions (+2 more)

### Community 7 - "Node Package Metadata"
Cohesion: 0.17
Nodes (11): bin, peekaboo-linux-mcp, dependencies, @modelcontextprotocol/sdk, engines, node, name, scripts (+3 more)

### Community 8 - "Permission Checks"
Cohesion: 0.36
Nodes (7): _check(), collect_permissions(), detect_atspi_binding(), _gi_atspi_importable(), test_detect_atspi_binding_accepts_gi_fallback(), test_permissions_reports_gi_atspi_when_pyatspi_missing(), test_permissions_status_contains_required_checks()

### Community 9 - "Screen Backend"
Cohesion: 0.32
Nodes (4): CosmicRandrScreenBackend, parse_cosmic_randr(), test_cosmic_randr_backend_invokes_list(), test_parse_cosmic_randr_outputs()

## Knowledge Gaps
- **14 isolated node(s):** `root`, `serverPath`, `name`, `version`, `type` (+9 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `main()` connect `CLI Windows Results` to `Permission Checks`, `Data Models`, `Accessibility Tree`?**
  _High betweenness centrality (0.293) - this node is a cross-community bridge._
- **Why does `Bounds` connect `Capture Backends` to `Data Models`, `CLI Windows Results`, `Screen Backend`?**
  _High betweenness centrality (0.195) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `YdotoolInputBackend` (e.g. with `test_ydotool_click_command()` and `test_ydotool_click_runs_move_then_click()`) actually correct?**
  _`YdotoolInputBackend` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Are the 11 inferred relationships involving `Bounds` (e.g. with `CaptureError` and `CaptureBackend`) actually correct?**
  _`Bounds` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `main()` (e.g. with `ok()` and `collect_permissions()`) actually correct?**
  _`main()` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `CaptureResult` (e.g. with `CaptureError` and `CaptureBackend`) actually correct?**
  _`CaptureResult` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `CosmicScreenshotBackend` (e.g. with `Bounds` and `CaptureResult`) actually correct?**
  _`CosmicScreenshotBackend` has 5 INFERRED edges - model-reasoned connections that need verification._