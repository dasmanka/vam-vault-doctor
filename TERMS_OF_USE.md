# Terms of Use — VaM Vault Doctor & FrameGuard

**Last Updated:** 2026

## 1. Nature of the Software
VaM Vault Doctor & FrameGuard is an independent, local-first technical utility designed for archive integrity inspection, `.var` dependency resolution, GPU VRAM texture optimization, and VR frame-time profiling for Virt-A-Mate installations. It is not affiliated with, endorsed by, or officially connected to MeshedVR or Virt-A-Mate.

## 2. Local Processing & Non-Destructive Operation
- All scanning, quarantine moves, scene reference remapping, and texture resizing run strictly on the user's local machine (`127.0.0.1:17430`).
- The software never uploads user `.var` packages, scenes, textures, or file lists to external servers.
- Every modifying operation creates a local backup and rollback manifest in `<VaM_Dir>/_VaMVaultDoctor_Backup/` prior to altering files. Notwithstanding these built-in safeguards, users remain solely responsible for maintaining independent backups of irreplaceable personal libraries.

## 3. Licensing (Free Core & Pro Lifetime)
- **Free Core** features (full `.var` scanner, duplicate detector, missing dependency graph, VRAM bloat auditor, rollback engine, and base `FrameGuardHUD.cs`) are free to use for personal library maintenance.
- **Pro Lifetime** keys (`VAM-...`) are cryptographically signed with Ed25519 and verified 100% offline. A Pro Lifetime license grants a single user perpetual non-transferable access to Pro automation tools on their personal machines.
- Redistribution, resale, or public sharing of personal license keys is prohibited.

## 4. Acceptable Use
This tool is strictly a neutral file-system and rendering-performance utility. Users are solely responsible for ensuring they have legal rights and permissions for all third-party packages and archives they store or process on their own devices.

## 5. Warranty Disclaimer
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT. IN NO EVENT SHALL THE AUTHORS BE LIABLE FOR ANY DATA LOSS OR INDIRECT DAMAGES ARISING FROM USE OF THE SOFTWARE.
