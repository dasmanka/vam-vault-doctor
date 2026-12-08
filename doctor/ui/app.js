(() => {
  "use strict";

  const I18N = {
    en: {
      app_title: "VaM Vault Doctor & FrameGuard",
      app_subtitle: "Library Integrity, .VAR Dependency Resolver, VRAM Texture Optimizer & VR Profiler",
      vam_dir_label: "Virt-A-Mate Directory",
      btn_scan: "Scan Library",
      btn_demo: "Create Demo Sandbox Folder",
      tab_summary: "Summary",
      tab_duplicates: "Duplicates",
      tab_missing: "Missing & Scenes",
      tab_vram: "VRAM Audit",
      tab_plugin: "FrameGuard Plugin",
      tab_pro: "Pro Key",
      kpi_vars: "Total .VAR Packages",
      kpi_dups: "Obsolete Duplicates",
      kpi_missing: "Missing Dependencies",
      kpi_vram: "Savable VRAM",
      safety_title: "100% Non-Destructive Safety & 1-Click Rollback",
      safety_desc: "Never deletes user .var files. Every quarantine, scene remap, or texture repack writes a rollback manifest to _VaMVaultDoctor_Backup/.",
      corrupted_title: "Corrupted / Unreadable .VAR Archives",
      corrupted_desc: "Incomplete downloads or malformed ZIP headers detected safely without crashing.",
      dup_title: "Duplicate Version Finder & Safe Quarantine",
      dup_desc: "Identify older package revisions and move them safely into _VaMVaultDoctor_Quarantine/ with 1-click rollback.",
      btn_select_all: "Select All Obsolete",
      btn_quarantine_pro: "Quarantine Selected (PRO)",
      orphans_title: "Unreferenced Orphan Packages",
      orphans_desc: "Asset packages with no scenes that are not required by any other scanned .var.",
      btn_quarantine_orphans: "Quarantine Checked Orphans (PRO)",
      missing_title: "Missing .VAR Dependency Graph",
      missing_desc: "Missing dependencies across AddonPackages with direct VaM Hub search links and installed alternatives.",
      scenes_title: "Scene (.json) Auto-Remapper",
      scenes_desc: "Repoint broken .var version strings inside Saves/scene/*.json to your installed versions with automatic backup.",
      mode_exact: "Installed Highest Version (e.g. .5)",
      mode_latest: "Generic .latest Alias",
      btn_remap_pro: "Auto-Remap Selected Scenes (PRO)",
      vram_title: "VRAM Bloat Audit & Safe Batch Texture Optimizer",
      vram_desc: "Detects 4K/8K textures (>2048px or >4MB) inside .var archives and downscales with LANCZOS while backing up originals.",
      safe_normals: "Safe Normals / Alpha",
      btn_optimize_pro: "Optimize Selected .VARs (PRO)",
      plugin_title: "FrameGuardHUD.cs — In-VR Frame Profiler & Preset Switcher",
      plugin_desc: "Lightweight MVRScript C# plugin (no BepInEx required). Shows FPS, frame-time, active atoms, and switches Quest 3 / Balanced / Ultra presets.",
      btn_install_plugin: "Install Plugin (1-Click)",
      btn_uninstall_plugin: "Uninstall Plugin",
      pro_activate_title: "Offline Pro License Activation (Ed25519)",
      pro_activate_desc: "Paste your VAM-... license key below. Verification happens 100% locally offline via Ed25519.",
      btn_activate: "Activate Offline",
      btn_clear_key: "Clear Key",
      pro_buy_title: "Upgrade to Pro Lifetime",
      pro_buy_desc: "Unlocks 1-Click Safe Quarantine, Scene Auto-Remapper, Batch 4K->2K/1K VRAM Optimizer & Pro VR Presets.",
      btn_buy_tg: "Buy via Telegram Bot (Robokassa / USDT-TON / CryptoBot)",
      btn_buy_lava: "Global Checkout (Cards / PayPal / Apple Pay)",
      btn_buy_rk: "RF Checkout (Robokassa / SBP)",
    },
    ru: {
      app_title: "VaM Vault Doctor & FrameGuard",
      app_subtitle: "Целостность библиотеки, граф зависимостей .VAR, оптимизация VRAM и VR-профайлер",
      vam_dir_label: "Папка Virt-A-Mate",
      btn_scan: "Сканировать библиотеку",
      btn_demo: "Создать демо-песочницу (Demo Sandbox)",
      tab_summary: "Сводка",
      tab_duplicates: "Дубли",
      tab_missing: "Зависимости и сцены",
      tab_vram: "Аудит VRAM",
      tab_plugin: "Плагин FrameGuard",
      tab_pro: "Pro-ключ",
      kpi_vars: "Всего .VAR пакетов",
      kpi_dups: "Устаревших дублей",
      kpi_missing: "Недостающих зависимостей",
      kpi_vram: "Экономия VRAM",
      safety_title: "100% неразрушающая работа и откат в 1 клик",
      safety_desc: "Утилита никогда не удаляет .var безвозвратно. Любой карантин, ремаппинг сцен и перепаковка создают бэкап в _VaMVaultDoctor_Backup/.",
      corrupted_title: "Повреждённые .VAR архивы",
      corrupted_desc: "Недокачанные или битые ZIP-архивы фиксируются безопасно без падения сканирования.",
      dup_title: "Поиск дублей версий и безопасный карантин",
      dup_desc: "Находит старые версии пакетов и переносит их в _VaMVaultDoctor_Quarantine/ с мгновенным откатом.",
      btn_select_all: "Выбрать все старые",
      btn_quarantine_pro: "В карантин выбранные (PRO)",
      orphans_title: "Неиспользуемые пакеты-сироты",
      orphans_desc: "Пакеты без сцен, на которые не ссылается ни один другой .var в библиотеке.",
      btn_quarantine_orphans: "В карантин выбранных сирот (PRO)",
      missing_title: "Граф недостающих .VAR зависимостей",
      missing_desc: "Отсутствующие пакеты с прямыми ссылками поиска на VaM Hub и установленными альтернативными версиями.",
      scenes_title: "Авто-ремаппер версий в сценах (.json)",
      scenes_desc: "Перенаправляет битые версии .var внутри Saves/scene/*.json на реально установленные с обязательным бэкапом.",
      mode_exact: "Установленная старшая версия (напр. .5)",
      mode_latest: "Универсальный псевдоним .latest",
      btn_remap_pro: "Переназначить выбранные сцены (PRO)",
      vram_title: "Аудит VRAM и пакетный оптимизатор текстур",
      vram_desc: "Находит тяжёлые 4K/8K текстуры (>2048px или >4 МБ) в .var и сжимает через LANCZOS с сохранением оригинала в бэкапе.",
      safe_normals: "Беречь карты нормалей / альфу",
      btn_optimize_pro: "Оптимизировать выбранные .VAR (PRO)",
      plugin_title: "FrameGuardHUD.cs — VR-профайлер и пресеты Quest 3",
      plugin_desc: "Лёгкий C#-плагин MVRScript (без BepInEx). Показывает FPS, frame-time, активные атомы и переключает пресеты Quest 3 / Balanced / Ultra.",
      btn_install_plugin: "Установить плагин (1 клик)",
      btn_uninstall_plugin: "Удалить плагин",
      pro_activate_title: "Офлайн-активация Pro-лицензии (Ed25519)",
      pro_activate_desc: "Вставьте ключ формата VAM-... ниже. Проверка выполняется на 100% локально офлайн.",
      btn_activate: "Активировать офлайн",
      btn_clear_key: "Сбросить ключ",
      pro_buy_title: "Переход на Pro Lifetime",
      pro_buy_desc: "Открывает Safe Quarantine, авто-ремаппер сцен, пакетный оптимизатор 4K->2K/1K текстур и Pro VR-пресеты.",
      btn_buy_tg: "Купить через Telegram-бота (Robokassa / USDT-TON / CryptoBot)",
      btn_buy_lava: "Global оплата (Карты / PayPal / Apple Pay)",
      btn_buy_rk: "Оплата РФ (Robokassa / СБП)",
    },
  };

  const state = {
    lang: "en",
    isPro: false,
    license: null,
    lastScan: null,
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtBytes(bytes) {
    const n = Number(bytes) || 0;
    if (n < 1024) return `${n} B`;
    if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
    if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB`;
    return `${(n / 1024 ** 3).toFixed(2)} GB`;
  }

  function showToast(msg, kind = "ok") {
    const area = $("toastArea");
    const el = document.createElement("div");
    el.className = `toast toast-${kind}`;
    el.textContent = msg;
    area.prepend(el);
    setTimeout(() => el.remove(), 7000);
  }

  async function api(url, method = "GET", body = null) {
    const opts = { method, headers: {} };
    if (body !== null) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const resp = await fetch(url, opts);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const err = new Error(data.detail || `HTTP ${resp.status}`);
      err.status = resp.status;
      throw err;
    }
    return data;
  }

  function applyLang(lang) {
    state.lang = lang === "ru" ? "ru" : "en";
    const dict = I18N[state.lang];
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    $("langEn").classList.toggle("active", state.lang === "en");
    $("langRu").classList.toggle("active", state.lang === "ru");
  }

  function renderLicense(lic) {
    state.license = lic;
    state.isPro = Boolean(lic && lic.is_pro);
    const badge = $("licenseBadge");
    if (state.isPro) {
      badge.className = "badge badge-pro";
      badge.textContent = `PRO (${String(lic.tier || "pro").toUpperCase()})`;
      $("licenseDetailBox").innerHTML = `<span class="pill-ok">ACTIVE PRO</span> | tier=${esc(lic.tier)} | uid=${esc(lic.uid || "-")} | exp=${lic.exp === 0 ? "Lifetime" : esc(lic.exp)}`;
    } else {
      badge.className = "badge badge-free";
      badge.textContent = "FREE CORE";
      $("licenseDetailBox").innerHTML = `<span class="pill-warn">FREE MODE</span> | ${esc(lic?.reason || "No Pro key activated")}`;
    }
  }

  function renderPlugin(plugin) {
    const box = $("pluginStatusBox");
    if (!plugin) {
      box.textContent = "Select a VaM folder or create the Demo Sandbox first.";
      return;
    }
    const statusLabel = plugin.installed
      ? (plugin.up_to_date ? '<span class="pill-ok">INSTALLED & UP-TO-DATE</span>' : '<span class="pill-warn">INSTALLED (OUTDATED)</span>')
      : '<span class="pill-warn">NOT INSTALLED</span>';
    box.innerHTML = `${statusLabel}<br/>Target: <code>${esc(plugin.target_path)}</code>`;
  }

  function renderScan(data) {
    state.lastScan = data;
    const sum = data.library.summary;
    $("kpiTotalVars").textContent = `${sum.total_vars} (${fmtBytes(sum.total_size_bytes)})`;
    $("kpiObsolete").textContent = `${sum.obsolete_vars} (${fmtBytes(sum.reclaimable_duplicate_bytes)})`;
    $("kpiMissing").textContent = `${sum.missing_dependencies} deps / ${data.scenes.total_remappable} scene refs`;
    $("kpiVram").textContent = `${fmtBytes(data.vram.total_savable_vram_bytes)} (${data.vram.total_flagged_textures} tex)`;

    renderBackups(data.backups || []);
    renderCorrupted(data.library.corrupted_vars || []);
    renderDuplicates(data.library.duplicates || []);
    renderOrphans(data.library.orphan_packages || []);
    renderMissing(data.library.missing_dependencies || []);
    renderScenes(data.scenes.scenes || []);
    renderVram(data.vram.bloated_vars || []);
    renderPlugin(data.plugin);
  }

  function renderBackups(backups) {
    const box = $("backupList");
    if (!backups.length) {
      box.innerHTML = `<div class="muted">No backup operations recorded yet.</div>`;
      return;
    }
    box.innerHTML = backups.map((b) => {
      const done = b.rolled_back ? `<span class="pill-ok">Rolled back</span>` : `<button class="btn btn-secondary btn-sm btn-rollback" data-batch="${esc(b.batch_id)}">1-Click Rollback</button>`;
      return `<div class="list-item"><div><code>${esc(b.batch_id)}</code><div class="muted">${esc(b.operation)} &middot; ${(b.entries || []).length} file(s)</div></div><div>${done}</div></div>`;
    }).join("");
    box.querySelectorAll(".btn-rollback").forEach((btn) => {
      btn.addEventListener("click", () => handleRollback(btn.dataset.batch));
    });
  }

  function renderCorrupted(items) {
    const box = $("corruptedList");
    if (!items.length) {
      box.innerHTML = `<div class="pill-ok">0 corrupted .var files detected.</div>`;
      return;
    }
    box.innerHTML = items.map((c) => `<div class="list-item"><div><code>${esc(c.rel_path)}</code><div class="muted">${esc(c.error)}</div></div><span>${fmtBytes(c.size_bytes)}</span></div>`).join("");
  }

  function renderDuplicates(groups) {
    const el = $("duplicatesTable");
    if (!groups.length) {
      el.innerHTML = `<div class="pill-ok">No duplicate .var versions found.</div>`;
      return;
    }
    const rows = [];
    groups.forEach((g) => {
      g.obsolete.forEach((obs) => {
        rows.push(`<tr>
          <td><input type="checkbox" class="dup-chk" value="${esc(obs.rel_path)}" checked /></td>
          <td><code>${esc(g.base_id)}</code></td>
          <td><span class="pill-ok">${esc(g.latest_package_id)}</span></td>
          <td><code>${esc(obs.package_id)}</code><div class="muted">${esc(obs.rel_path)}</div></td>
          <td class="mono">${fmtBytes(obs.size_bytes)}</td>
        </tr>`);
      });
    });
    el.innerHTML = `<table><thead><tr><th></th><th>Package</th><th>Keep Latest</th><th>Obsolete Revision</th><th>Size</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function renderOrphans(orphans) {
    const el = $("orphansTable");
    if (!orphans.length) {
      el.innerHTML = `<div class="muted">No unreferenced orphan packages detected.</div>`;
      return;
    }
    const rows = orphans.map((o) => `<tr>
      <td><input type="checkbox" class="orphan-chk" value="${esc(o.rel_path)}" /></td>
      <td><code>${esc(o.package_id)}</code></td>
      <td class="mono">${esc(o.rel_path)}</td>
      <td class="mono">${fmtBytes(o.size_bytes)}</td>
    </tr>`);
    el.innerHTML = `<table><thead><tr><th></th><th>Package</th><th>Path</th><th>Size</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function renderMissing(items) {
    const el = $("missingTable");
    if (!items.length) {
      el.innerHTML = `<div class="pill-ok">All .var meta.json dependencies are satisfied.</div>`;
      return;
    }
    const rows = items.map((m) => `<tr>
      <td><code>${esc(m.dependency_id)}</code></td>
      <td>${m.installed_versions.length ? m.installed_versions.map((v) => `<code>${esc(v)}</code>`).join(", ") : '<span class="pill-err">None installed</span>'}</td>
      <td>${m.required_by.map((r) => `<code>${esc(r)}</code>`).join(", ")}</td>
      <td><a class="link" href="${esc(m.hub_search_url)}" target="_blank" rel="noopener noreferrer">Search VaM Hub &rarr;</a></td>
    </tr>`);
    el.innerHTML = `<table><thead><tr><th>Missing Dependency</th><th>Installed Versions</th><th>Required By</th><th>VaM Hub</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function renderScenes(scenes) {
    const el = $("scenesTable");
    const remappable = scenes.filter((s) => (s.remappable || []).length > 0);
    if (!remappable.length) {
      el.innerHTML = `<div class="pill-ok">No remappable broken .var version references found in Saves/scene/.</div>`;
      return;
    }
    const rows = remappable.map((s) => {
      const changes = s.remappable.map((c) => `<code>${esc(c.from)}</code> &rarr; <code class="pill-ok">${esc(c.to)}</code>`).join("<br/>");
      return `<tr>
        <td><input type="checkbox" class="scene-chk" value="${esc(s.rel_path)}" checked /></td>
        <td><code>${esc(s.rel_path)}</code></td>
        <td>${changes}</td>
      </tr>`;
    });
    el.innerHTML = `<table><thead><tr><th></th><th>Scene File</th><th>Remap Plan</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function renderVram(varsList) {
    const el = $("vramTable");
    if (!varsList.length) {
      el.innerHTML = `<div class="pill-ok">No oversized 4K/8K textures detected for current budget.</div>`;
      return;
    }
    const rows = varsList.map((v) => {
      const texLines = v.textures.map((t) => {
        const tag = t.is_protected_map ? ' <span class="pill-warn">[normal/alpha]</span>' : "";
        return `<code>${esc(t.member)}</code> (${t.width}x${t.height} &rarr; ${t.target_width}x${t.target_height})${tag}`;
      }).join("<br/>");
      return `<tr>
        <td><input type="checkbox" class="vram-chk" value="${esc(v.rel_path)}" checked /></td>
        <td><code>${esc(v.rel_path)}</code></td>
        <td>${texLines}</td>
        <td class="mono">${fmtBytes(v.vram_bytes)}</td>
        <td class="mono pill-ok">-${fmtBytes(v.savable_vram_bytes)}</td>
      </tr>`;
    });
    el.innerHTML = `<table><thead><tr><th></th><th>.VAR Package</th><th>Flagged Textures</th><th>Current VRAM</th><th>Est. Savings</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function currentVamDir() {
    return $("vamDirInput").value.trim();
  }

  function switchTab(name) {
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${name}`));
  }

  async function runScan() {
    const dir = currentVamDir();
    if (!dir) {
      showToast("Enter your Virt-A-Mate folder path or click 'Create Demo Sandbox Folder'.", "warn");
      return;
    }
    try {
      await api("/api/settings", "POST", {
        vam_dir: dir,
        texture_max_dim: Number($("vramBudgetSelect").value),
        safe_normals: $("safeNormalsCheck").checked,
      });
      const data = await api("/api/scan", "POST", {
        vam_dir: dir,
        max_dim_threshold: Number($("vramBudgetSelect").value),
        target_mode: $("remapModeSelect").value,
      });
      renderScan(data);
      showToast(`Scan finished in ${data.library.scan_ms} ms (${data.library.summary.total_vars} .var packages).`, "ok");
    } catch (err) {
      showToast(err.message, "err");
    }
  }

  async function handleQuarantine(selector, reason) {
    const relPaths = Array.from(document.querySelectorAll(`${selector}:checked`)).map((el) => el.value);
    if (!relPaths.length) {
      showToast("Select at least one .var file first.", "warn");
      return;
    }
    try {
      const res = await api("/api/pro/quarantine", "POST", { vam_dir: currentVamDir(), rel_paths: relPaths, reason });
      showToast(`Quarantined ${res.entries.length} .var file(s) safely. Rollback batch: ${res.batch_id}`, "ok");
      await runScan();
    } catch (err) {
      showToast(err.message, err.status === 402 ? "warn" : "err");
      if (err.status === 402) switchTab("pro");
    }
  }

  async function handleRollback(batchId) {
    try {
      const res = await api("/api/rollback", "POST", { vam_dir: currentVamDir(), batch_id: batchId });
      showToast(`Rollback complete for ${batchId}: restored ${res.restored_count} file(s).`, "ok");
      await runScan();
    } catch (err) {
      showToast(err.message, "err");
    }
  }

  async function handleCheckout(provider) {
    try {
      const res = await api("/api/checkout", "POST", {
        sku: $("checkoutSku").value,
        provider,
        email: $("checkoutEmail").value.trim() || null,
      });
      const url = res.checkout_url || res.payment_url || res.url;
      if (url) {
        window.open(url, "_blank", "noopener,noreferrer");
        showToast("Checkout page opened in a new tab.", "ok");
      } else {
        showToast("Checkout session created. Check hub response.", "ok");
      }
    } catch (err) {
      showToast(`${err.message} — you can also purchase via Telegram bot.`, "warn");
    }
  }

  function bindEvents() {
    document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));
    $("langEn").addEventListener("click", () => { applyLang("en"); api("/api/settings", "POST", { language: "en" }).catch(() => {}); });
    $("langRu").addEventListener("click", () => { applyLang("ru"); api("/api/settings", "POST", { language: "ru" }).catch(() => {}); });
    $("btnScan").addEventListener("click", runScan);

    $("btnDemo").addEventListener("click", async () => {
      try {
        const res = await api("/api/demo-sandbox", "POST", {});
        $("vamDirInput").value = res.sandbox_dir;
        showToast(`Demo Sandbox created (${res.created_vars} SFW .var packages). Running scan...`, "ok");
        await runScan();
      } catch (err) {
        showToast(err.message, "err");
      }
    });

    $("btnSelectAllDups").addEventListener("click", () => {
      document.querySelectorAll(".dup-chk").forEach((c) => { c.checked = true; });
    });
    $("btnQuarantineDups").addEventListener("click", () => handleQuarantine(".dup-chk", "obsolete_duplicate"));
    $("btnQuarantineOrphans").addEventListener("click", () => handleQuarantine(".orphan-chk", "unused_orphan"));

    $("btnRemapScenes").addEventListener("click", async () => {
      const scenes = Array.from(document.querySelectorAll(".scene-chk:checked")).map((c) => c.value);
      if (!scenes.length) { showToast("Select at least one scene.", "warn"); return; }
      try {
        const res = await api("/api/pro/remap-scenes", "POST", {
          vam_dir: currentVamDir(),
          scene_rel_paths: scenes,
          target_mode: $("remapModeSelect").value,
        });
        showToast(`Remapped ${res.total_replacements} reference(s) across ${res.updated_count} scene(s). Batch: ${res.batch_id}`, "ok");
        await runScan();
      } catch (err) {
        showToast(err.message, err.status === 402 ? "warn" : "err");
        if (err.status === 402) switchTab("pro");
      }
    });

    $("btnOptimizeVram").addEventListener("click", async () => {
      const vars = Array.from(document.querySelectorAll(".vram-chk:checked")).map((c) => c.value);
      if (!vars.length) { showToast("Select at least one .var archive.", "warn"); return; }
      try {
        const res = await api("/api/pro/optimize-vram", "POST", {
          vam_dir: currentVamDir(),
          rel_paths: vars,
          max_dim: Number($("vramBudgetSelect").value),
          safe_normals: $("safeNormalsCheck").checked,
        });
        showToast(`Optimized ${res.total_textures_resized} texture(s), saved ~${fmtBytes(res.total_vram_saved_bytes)} VRAM. Batch: ${res.batch_id}`, "ok");
        await runScan();
      } catch (err) {
        showToast(err.message, err.status === 402 ? "warn" : "err");
        if (err.status === 402) switchTab("pro");
      }
    });

    $("btnInstallPlugin").addEventListener("click", async () => {
      try {
        const res = await api("/api/plugin/install", "POST", { vam_dir: currentVamDir() });
        renderPlugin(res);
        showToast("FrameGuardHUD.cs installed into Custom/Scripts/FrameGuard/.", "ok");
      } catch (err) { showToast(err.message, "err"); }
    });

    $("btnUninstallPlugin").addEventListener("click", async () => {
      try {
        const res = await api("/api/plugin/uninstall", "POST", { vam_dir: currentVamDir() });
        renderPlugin(res);
        showToast("FrameGuardHUD.cs safely uninstalled (archived in backup).", "ok");
      } catch (err) { showToast(err.message, "err"); }
    });

    $("btnActivateKey").addEventListener("click", async () => {
      try {
        const res = await api("/api/license/activate", "POST", { license_key: $("licenseKeyInput").value.trim() });
        renderLicense(res.license);
        showToast("Pro license activated offline!", "ok");
      } catch (err) { showToast(err.message, "err"); }
    });

    $("btnClearKey").addEventListener("click", async () => {
      const res = await api("/api/license/activate", "POST", { license_key: "" });
      $("licenseKeyInput").value = "";
      renderLicense(res.license);
      showToast("License key cleared (Free Core mode).", "warn");
    });

    $("btnCheckoutLava").addEventListener("click", () => handleCheckout("lava"));
    $("btnCheckoutRobokassa").addEventListener("click", () => handleCheckout("robokassa"));
  }

  async function init() {
    bindEvents();
    try {
      const data = await api("/api/settings");
      applyLang(data.settings.language || "en");
      $("vamDirInput").value = data.settings.vam_dir || "";
      $("vramBudgetSelect").value = String(data.settings.texture_max_dim || 2048);
      $("safeNormalsCheck").checked = Boolean(data.settings.safe_normals);
      $("btnTelegramBuy").href = data.bot_buy_url;
      renderLicense(data.license);
      renderPlugin(data.plugin);
    } catch (err) {
      showToast(`Init warning: ${err.message}`, "warn");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
