from peekaboo_linux.models import Bounds, Snapshot, UIElement
from peekaboo_linux.snapshot import SnapshotStore, resolve_element


def _snapshot():
    return Snapshot(
        id="snap-1",
        created_at=100.0,
        elements=[
            UIElement("save-1", "button", "Save", Bounds(0, 0, 10, 10), ["click"], None, []),
            UIElement("cancel-1", "button", "Cancel", Bounds(20, 0, 10, 10), [], None, []),
        ],
    )


def test_snapshot_store_round_trips_json(tmp_path):
    store = SnapshotStore(root=tmp_path)
    store.save(_snapshot())

    loaded = store.load("snap-1")

    assert loaded.id == "snap-1"
    assert [element.label for element in loaded.elements] == ["Save", "Cancel"]


def test_snapshot_store_saves_image_assets(tmp_path):
    store = SnapshotStore(root=tmp_path)
    source = tmp_path / "screen.png"
    source.write_bytes(b"png")

    path = store.save_image(_snapshot(), source, name="screen.png")

    assert path == tmp_path / "snap-1" / "screen.png"
    assert path.read_bytes() == b"png"


def test_snapshot_store_lists_recent_snapshot_first(tmp_path):
    store = SnapshotStore(root=tmp_path)
    store.save(Snapshot(id="older", created_at=1.0, elements=[]))
    store.save(Snapshot(id="newer", created_at=2.0, elements=[]))

    assert [snapshot.id for snapshot in store.list()] == ["newer", "older"]
    assert store.latest().id == "newer"


def test_snapshot_store_clean_prunes_old_snapshots(tmp_path):
    store = SnapshotStore(root=tmp_path)
    store.save(Snapshot(id="older", created_at=1.0, elements=[]))
    store.save(Snapshot(id="newer", created_at=10.0, elements=[]))

    removed = store.clean(older_than=5.0)

    assert removed == ["older"]
    assert [snapshot.id for snapshot in store.list()] == ["newer"]


def test_resolve_element_prefers_id_then_unique_label():
    snapshot = _snapshot()

    assert resolve_element(snapshot, "cancel-1").label == "Cancel"
    assert resolve_element(snapshot, "Save").id == "save-1"


def test_resolve_element_rejects_ambiguous_label():
    snapshot = Snapshot(
        id="snap-2",
        created_at=100.0,
        elements=[
            UIElement("a", "button", "Save", Bounds(0, 0, 10, 10), [], None, []),
            UIElement("b", "button", "Save", Bounds(20, 0, 10, 10), [], None, []),
        ],
    )

    assert resolve_element(snapshot, "Save") is None
