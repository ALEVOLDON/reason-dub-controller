# Connecting Reason 14 Free via MCP (`reason-mcp`)

[Русская версия](REASON_MCP_SETUP.ru.md)

This guide explains how to pair **Reason 14 Free** with [igBerroteran/reason-MCP](https://github.com/igBerroteran/reason-MCP) for bidirectional AI control over the SSL mixer, transport, and device parameters alongside this MIDI controller.

---

## 1. Install `reason-mcp`
```powershell
git clone https://github.com/igBerroteran/reason-MCP.git "%USERPROFILE%\reason-mcp"
cd "%USERPROFILE%\reason-mcp"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . "mcp>=1.2,<2"
.\.venv\Scripts\python.exe tools\install_remote.py
```
> **Note:** Pin `"mcp>=1.2,<2"` if `pip` resolves `mcp 2.x`, as `reason-mcp` imports `mcp.server.fastmcp.FastMCP`.

`install_remote.py` copies the official Reason Remote Lua codec (`Claude MCP` & `Claude MCP Mixer`) and maps into `%APPDATA%\Propellerhead Software\Remote`.

---

## 2. Create 4 Virtual MIDI Ports in `loopMIDI`
Create four ports with these exact names:
1. `Claude to Reason`
2. `Reason to Claude`
3. `Claude to Reason Mixer`
4. `Reason to Claude Mixer`

*(Keep `ReasonBridge` as well — both bridges run side by side without conflicts).*

---

## 3. Restart Reason 14 Free & Add Control Surfaces
Restart **Reason 14 Free** (Reason only scans new Remote codecs at startup), then open **`Edit → Settings → MIDI → Remote keyboards and control surfaces → Add manually`**:

1. **Main Surface (Transport + Selected Device):**
   - **Manufacturer:** `Claude`
   - **Model:** `MCP`
   - **MIDI Input:** `Claude to Reason`
   - **MIDI Output:** `Reason to Claude`
   - Tick **Master Keyboard** if you want the MCP server to play/record notes.

2. **Mixer Surface (SSL Master Section):**
   - **Manufacturer:** `Claude`
   - **Model:** `MCP Mixer`
   - **MIDI Input:** `Claude to Reason Mixer`
   - **MIDI Output:** `Reason to Claude Mixer`

3. **Prevent MIDI feedback loops** under **Easy MIDI Inputs**:
   - Untick **`Reason to Claude`** and **`Reason to Claude Mixer`**.

---

## 4. Lock `Claude MCP Mixer` to Master Section
1. Open **`Options → Surface Locking…`**.
2. Lock **`Claude MCP Mixer`** to **`Master Section`**.
3. Save your project (`Ctrl + S`).

---

## 5. Register the MCP Server
Add to your MCP client config (e.g. `%USERPROFILE%\.gemini\config\mcp_config.json`):
```json
{
  "mcpServers": {
    "reason": {
      "command": "C:\\Users\\<YOUR_USER>\\reason-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "reason_mcp"]
    }
  }
}
```
Refresh MCP servers in your client and call `reason_status` to verify the connection.
