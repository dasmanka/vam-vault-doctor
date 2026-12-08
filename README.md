# VaM Vault Doctor & FrameGuard

**Library Integrity, `.VAR` Dependency Resolver, VRAM Texture Optimizer & VR Frame Profiler for Virt-A-Mate**

100% local, non-destructive desktop utility (portable Python + Local WebUI at `http://127.0.0.1:17430`) plus a lightweight Unity C# `MVRScript` plugin (`FrameGuardHUD.cs`). No unsigned `.exe` SmartScreen warnings, no cloud uploads, no external CDN tracking.

---

## Why VaM Vault Doctor?

Large Virt-A-Mate `AddonPackages/` folders quickly accumulate hundreds of gigabytes of obsolete `.var` versions, missing dependency chains, broken scene version pins, and uncompressed 4K/8K textures that stall VR frame rates on 8–12 GB GPUs (RTX 3060 / 4060 / 4070 & Quest 3 Link/Virtual Desktop).

### 100% Non-Destructive Guarantee
- **Never deletes user `.var` files permanently.** Quarantine strictly moves packages to `<VaM_Dir>/_VaMVaultDoctor_Quarantine/<batch_id>/`.
- **Automatic Backups + 1-Click Rollback:** Every quarantine, scene remap, or texture optimization writes a full backup and JSON manifest to `<VaM_Dir>/_VaMVaultDoctor_Backup/<batch_id>/`.

---

## Free Core vs Pro Lifetime

| Feature | Free Core | Pro Lifetime (`VAM-...`) |
|---|---|---|
| Fast non-extracting `.var` ZIP scanner (2,000+ packages in ~3–5s) | Included | Included |
| Duplicate Version Finder + exact GB reclaim report | Included | Included |
| Missing Dependency Graph + direct VaM Hub search links | Included | Included |
| VRAM Bloat Audit (detects >2048px / >4MB textures) | Included | Included |
| Corrupted `.var` archive detector + 1-Click Rollback engine | Included | Included |
| Synthetic SFW **Demo Sandbox** generator (6 test `.var` files) | Included | Included |
| `FrameGuardHUD.cs` (FPS, frame-time, atoms/colliders, VRAM estimate) | Included | Included |
| **1-Click Safe Quarantine** (obsolete duplicates & orphans) | — | **Unlocked** |
| **Scene (`.json`) Dependency Auto-Remapper** (`.3` → `.5` / `.latest`) | — | **Unlocked** |
| **Batch VRAM Texture Optimizer** (4K/8K → 2048px / 1024px LANCZOS + Safe Normals) | — | **Unlocked** |
| **Pro VR Preset Switcher** (`Quest 3 72/90Hz Smooth` / `Balanced` / `Ultra`) | — | **Unlocked** |

---

## Quick Start (Zero SmartScreen Warnings)

1. Install **Python 3.10+** (check *"Add Python to PATH"* on Windows).
2. Double-click **`start_vam_doctor.bat`** (Windows) or run **`./start_vam_doctor.sh`** (Linux / Steam Deck).
3. On first launch it automatically creates a clean `.venv/`, installs dependencies, and opens **`http://127.0.0.1:17430`**.
4. Want to test safely before touching your real library? Click **Create Demo Sandbox Folder** to generate 6 synthetic SFW `.var` archives and a sample scene in seconds.
5. For the VR overlay plugin, open the **FrameGuard Plugin** tab and click **Install Plugin (1-Click)** (see [INSTALL_VAM_PLUGIN.md](vam_plugin/INSTALL_VAM_PLUGIN.md)).

---

## Pro Offline Licensing (Ed25519)

Pro keys follow the format `VAM-...` and verify **100% offline** using Ed25519 cryptography — no online DRM servers or account logins required after activation.
- **Telegram Bot (RF Robokassa / SBP / USDT-TON / CryptoBot):** `https://t.me/dasmanka_tools_bot?start=buy_vam_pro`
- **Global & RF Checkout:** Available directly inside the **Pro Key** tab of the WebUI.

---

## Краткое описание (RU)

**VaM Vault Doctor & FrameGuard** — 100% локальная и неразрушающая техническая утилита диагностики библиотеки Virt-A-Mate:
- **Бесплатно (Free Core):** быстрое сканирование `AddonPackages/*.var` без распаковки на диск, поиск устаревших дублей и расчёт освобождаемых ГБ, граф недостающих зависимостей со ссылками на VaM Hub, аудит тяжёлых 4K/8K текстур, поиск битых `.var`, безопасная демо-песочница и базовый C#-плагин `FrameGuardHUD.cs` (FPS / frame-time / атомы / VRAM).
- **Pro Lifetime (`VAM-...`, офлайн-проверка Ed25519):** перенос дублей и сирот в карантин в 1 клик с полным откатом, авто-ремаппинг битых версий в `.json` сценах, пакетный оптимизатор 4K/8K текстур до 2048px/1024px (LANCZOS + защита карт нормалей/альфы) и пресеты для Quest 3 / RTX 3060–4070.
- **Запуск без ложных срабатываний SmartScreen:** просто запустите `start_vam_doctor.bat` (Windows) или `start_vam_doctor.sh` (Linux / Steam Deck). WebUI откроется на `http://127.0.0.1:17430`.
