import Gio from "gi://Gio";
import Meta from "gi://Meta";
import { Extension } from "resource:///org/gnome/shell/extensions/extension.js";

const BUS_NAME = "org.peekaboo.Linux.GnomeShell";
const OBJECT_PATH = "/org/peekaboo/Linux/GnomeShell";

const IFACE_XML = `
<node>
  <interface name="org.peekaboo.Linux.GnomeShell">
    <method name="ListWindows">
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="FocusWindow">
      <arg type="s" name="window_id" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="CloseWindow">
      <arg type="s" name="window_id" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="MoveWindow">
      <arg type="s" name="window_id" direction="in"/>
      <arg type="i" name="x" direction="in"/>
      <arg type="i" name="y" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="ResizeWindow">
      <arg type="s" name="window_id" direction="in"/>
      <arg type="i" name="width" direction="in"/>
      <arg type="i" name="height" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="SetWindowBounds">
      <arg type="s" name="window_id" direction="in"/>
      <arg type="i" name="x" direction="in"/>
      <arg type="i" name="y" direction="in"/>
      <arg type="i" name="width" direction="in"/>
      <arg type="i" name="height" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="ListWorkspaces">
      <arg type="s" name="response" direction="out"/>
    </method>
    <method name="SwitchWorkspace">
      <arg type="s" name="workspace_id" direction="in"/>
      <arg type="s" name="response" direction="out"/>
    </method>
  </interface>
</node>`;

function success(data = {}) {
  return JSON.stringify({ ok: true, ...data });
}

function failure(code, message) {
  return JSON.stringify({ ok: false, error: { code, message } });
}

function windowId(window) {
  if (typeof window.get_stable_sequence === "function")
    return String(window.get_stable_sequence());
  if (typeof window.get_id === "function")
    return String(window.get_id());
  return String(window.get_description());
}

function frameBounds(window) {
  const rect = window.get_frame_rect();
  return { x: rect.x, y: rect.y, width: rect.width, height: rect.height };
}

class PeekabooService {
  constructor() {
    this._dbus = Gio.DBusExportedObject.wrapJSObject(IFACE_XML, this);
    this._ownerId = 0;
  }

  enable() {
    this._dbus.export(Gio.DBus.session, OBJECT_PATH);
    this._ownerId = Gio.bus_own_name_on_connection(
      Gio.DBus.session,
      BUS_NAME,
      Gio.BusNameOwnerFlags.REPLACE,
      null,
      null,
    );
  }

  disable() {
    if (this._ownerId) {
      Gio.bus_unown_name(this._ownerId);
      this._ownerId = 0;
    }
    this._dbus.unexport();
  }

  _windows() {
    return global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null);
  }

  _findWindow(id) {
    const match = this._windows().find((window) => windowId(window) === String(id));
    if (!match)
      throw new Error(`No window matched ${id}`);
    return match;
  }

  ListWindows() {
    try {
      const windows = this._windows().map((window) => ({
        id: windowId(window),
        title: window.get_title() || "",
        app: window.get_wm_class() || "",
        bounds: frameBounds(window),
      }));
      return success({ windows });
    } catch (error) {
      return failure("command_failed", String(error.message || error));
    }
  }

  FocusWindow(windowIdValue) {
    try {
      this._findWindow(windowIdValue).activate(global.get_current_time());
      return success();
    } catch (error) {
      return failure("element_not_found", String(error.message || error));
    }
  }

  CloseWindow(windowIdValue) {
    try {
      this._findWindow(windowIdValue).delete(global.get_current_time());
      return success();
    } catch (error) {
      return failure("element_not_found", String(error.message || error));
    }
  }

  MoveWindow(windowIdValue, x, y) {
    try {
      this._findWindow(windowIdValue).move_frame(true, x, y);
      return success();
    } catch (error) {
      return failure("element_not_found", String(error.message || error));
    }
  }

  ResizeWindow(windowIdValue, width, height) {
    try {
      const window = this._findWindow(windowIdValue);
      const rect = window.get_frame_rect();
      window.move_resize_frame(true, rect.x, rect.y, width, height);
      return success();
    } catch (error) {
      return failure("element_not_found", String(error.message || error));
    }
  }

  SetWindowBounds(windowIdValue, x, y, width, height) {
    try {
      this._findWindow(windowIdValue).move_resize_frame(true, x, y, width, height);
      return success();
    } catch (error) {
      return failure("element_not_found", String(error.message || error));
    }
  }

  ListWorkspaces() {
    try {
      const manager = global.workspace_manager;
      const active = manager.get_active_workspace_index();
      const workspaces = [];
      for (let index = 0; index < manager.n_workspaces; index += 1) {
        const workspace = manager.get_workspace_by_index(index);
        workspaces.push({
          id: String(index),
          name: workspace?.get_name?.() || `Workspace ${index + 1}`,
          current: index === active,
        });
      }
      return success({ workspaces });
    } catch (error) {
      return failure("command_failed", String(error.message || error));
    }
  }

  SwitchWorkspace(workspaceId) {
    try {
      const index = Number.parseInt(workspaceId, 10);
      const workspace = global.workspace_manager.get_workspace_by_index(index);
      if (!workspace)
        return failure("element_not_found", `No workspace matched ${workspaceId}`);
      workspace.activate(global.get_current_time());
      return success();
    } catch (error) {
      return failure("command_failed", String(error.message || error));
    }
  }
}

export default class PeekabooLinuxControlExtension extends Extension {
  enable() {
    this._service = new PeekabooService();
    this._service.enable();
  }

  disable() {
    this._service?.disable();
    this._service = null;
  }
}
