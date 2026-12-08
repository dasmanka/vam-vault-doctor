# FrameGuardHUD.cs — 20-Second Installation Guide

`FrameGuardHUD.cs` is a standard Virt-A-Mate `MVRScript` C# plugin. It requires **no BepInEx**, patches **zero** core DLLs, and safely restores your baseline graphics settings whenever unloaded.

## Method 1 — 1-Click Install from VaM Vault Doctor WebUI (Recommended)
1. Launch `start_vam_doctor.bat` (Windows) or `start_vam_doctor.sh` (Linux / Steam Deck).
2. Enter your Virt-A-Mate installation folder in the top bar (for example `C:\Games\VaM_1.22`).
3. Open the **FrameGuard Plugin** tab and click **Install Plugin (1-Click)**.
4. The plugin is copied to `<VaM_Dir>\Custom\Scripts\FrameGuard\FrameGuardHUD.cs`.

## Method 2 — Manual Copy
1. Copy `vam_plugin/FrameGuardHUD.cs` into `<VaM_Dir>\Custom\Scripts\FrameGuard\FrameGuardHUD.cs`.

## Loading FrameGuardHUD inside Virt-A-Mate
1. Open Virt-A-Mate and open **Main Menu → Session Plugins** (recommended so it persists across scenes) or **Scene Plugins**.
2. Click **Add Plugin → Select File…**
3. Navigate to `Custom/Scripts/FrameGuard/FrameGuardHUD.cs` and confirm.
4. Click **Open Custom UI** to view live telemetry (FPS, frame-time ms, active atoms, colliders, GPU/heap memory estimate) and switch performance presets:
   - **Quest 3 72Hz Smooth** — 2 pixel lights, 2x MSAA, 72Hz physics step
   - **Quest 3 90Hz Smooth** — 2 pixel lights, 2x MSAA, 90Hz physics step
   - **Balanced** — 4 pixel lights, 4x MSAA, 90Hz physics step
   - **Desktop Ultra** — 8 pixel lights, 4x MSAA, 90Hz physics step
5. Click **Restore Original Graphics Settings** at any time to revert every parameter to your pre-plugin baseline.
