// FrameGuardHUD.cs — Lightweight VR Frame Profiler & Preset Switcher for Virt-A-Mate
// Part of VaM Vault Doctor & FrameGuard (100% SFW Technical Performance Utility)
// Compatible with standard Virt-A-Mate MVRScript (no BepInEx required).

using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Profiling;

namespace VaMVaultDoctor
{
    public class FrameGuardHUD : MVRScript
    {
        private const string PRESET_CUSTOM = "Custom (Manual)";
        private const string PRESET_QUEST3_72 = "Quest 3 72Hz Smooth";
        private const string PRESET_QUEST3_90 = "Quest 3 90Hz Smooth";
        private const string PRESET_BALANCED = "Balanced";
        private const string PRESET_ULTRA = "Desktop Ultra";

        private JSONStorableBool _showOverlayBool;
        private JSONStorableStringChooser _presetChooser;
        private JSONStorableFloat _pixelLightSlider;
        private JSONStorableStringChooser _msaaChooser;
        private JSONStorableFloat _hudScaleSlider;
        private JSONStorableString _telemetryReadout;

        private int _origPixelLightCount;
        private int _origAntiAliasing;
        private ShadowQuality _origShadows;
        private float _origFixedDeltaTime;

        private float _smoothedDelta = 0.016f;
        private float _sampleTimer = 0f;
        private float _colliderSampleTimer = 6f;
        private int _activeAtoms = 0;
        private int _activeColliders = 0;
        private float _gfxMemMb = 0f;
        private float _totalMemMb = 0f;
        private string _bottleneckHint = "Balanced";
        private string _hudText = "FrameGuard initializing...";
        private GUIStyle _boxStyle;
        private GUIStyle _labelStyle;

        public override void Init()
        {
            try
            {
                CaptureBaselineQuality();
                RegisterControls();
                BuildPluginUI();
                UpdateTelemetrySnapshot();
            }
            catch (Exception ex)
            {
                SuperController.LogError("FrameGuardHUD Init error: " + ex.Message);
            }
        }

        private void CaptureBaselineQuality()
        {
            _origPixelLightCount = QualitySettings.pixelLightCount;
            _origAntiAliasing = QualitySettings.antiAliasing;
            _origShadows = QualitySettings.shadows;
            _origFixedDeltaTime = Time.fixedDeltaTime;
        }

        private void RegisterControls()
        {
            _showOverlayBool = new JSONStorableBool("Show Desktop Overlay HUD", true);
            RegisterBool(_showOverlayBool);

            var presets = new List<string>
            {
                PRESET_CUSTOM,
                PRESET_QUEST3_72,
                PRESET_QUEST3_90,
                PRESET_BALANCED,
                PRESET_ULTRA
            };
            _presetChooser = new JSONStorableStringChooser(
                "VR Performance Preset",
                presets,
                PRESET_CUSTOM,
                "VR Performance Preset",
                ApplyPresetByName
            );
            RegisterStringChooser(_presetChooser);

            _pixelLightSlider = new JSONStorableFloat(
                "Pixel Light Count",
                Mathf.Clamp(_origPixelLightCount, 1, 8),
                OnPixelLightsChanged,
                1f,
                8f,
                true
            );
            RegisterFloat(_pixelLightSlider);

            var msaaOptions = new List<string> { "0 (Off)", "2x", "4x", "8x" };
            _msaaChooser = new JSONStorableStringChooser(
                "MSAA Anti-Aliasing",
                msaaOptions,
                MsaaIntToLabel(_origAntiAliasing),
                "MSAA Anti-Aliasing",
                OnMsaaChanged
            );
            RegisterStringChooser(_msaaChooser);

            _hudScaleSlider = new JSONStorableFloat("HUD Scale", 1.0f, 0.75f, 1.75f, true);
            RegisterFloat(_hudScaleSlider);

            _telemetryReadout = new JSONStorableString("Live Telemetry", _hudText);
        }

        private void BuildPluginUI()
        {
            CreateToggle(_showOverlayBool, false);
            CreatePopup(_presetChooser, false);
            CreateSlider(_pixelLightSlider, false);
            CreatePopup(_msaaChooser, false);
            CreateSlider(_hudScaleSlider, false);

            UIDynamicButton restoreBtn = CreateButton("Restore Original Graphics Settings", false);
            if (restoreBtn != null)
            {
                restoreBtn.button.onClick.AddListener(RestoreBaselineQuality);
            }

            UIDynamicTextField readout = CreateTextField(_telemetryReadout, true);
            if (readout != null)
            {
                readout.height = 320f;
            }
        }

        private string MsaaIntToLabel(int msaa)
        {
            if (msaa >= 8) return "8x";
            if (msaa >= 4) return "4x";
            if (msaa >= 2) return "2x";
            return "0 (Off)";
        }

        private int LabelToMsaaInt(string label)
        {
            if (label == "8x") return 8;
            if (label == "4x") return 4;
            if (label == "2x") return 2;
            return 0;
        }

        private void OnPixelLightsChanged(float val)
        {
            try
            {
                QualitySettings.pixelLightCount = Mathf.Clamp(Mathf.RoundToInt(val), 1, 8);
            }
            catch (Exception ex)
            {
                SuperController.LogError("FrameGuardHUD pixelLightCount error: " + ex.Message);
            }
        }

        private void OnMsaaChanged(string choice)
        {
            try
            {
                QualitySettings.antiAliasing = LabelToMsaaInt(choice);
            }
            catch (Exception ex)
            {
                SuperController.LogError("FrameGuardHUD MSAA error: " + ex.Message);
            }
        }

        private void ApplyPresetByName(string presetName)
        {
            if (string.IsNullOrEmpty(presetName) || presetName == PRESET_CUSTOM)
            {
                return;
            }
            try
            {
                if (presetName == PRESET_QUEST3_72)
                {
                    ApplyQualityTuple(2, 2, ShadowQuality.HardOnly, 1f / 72f);
                }
                else if (presetName == PRESET_QUEST3_90)
                {
                    ApplyQualityTuple(2, 2, ShadowQuality.HardOnly, 1f / 90f);
                }
                else if (presetName == PRESET_BALANCED)
                {
                    ApplyQualityTuple(4, 4, ShadowQuality.All, 1f / 90f);
                }
                else if (presetName == PRESET_ULTRA)
                {
                    ApplyQualityTuple(8, 4, ShadowQuality.All, 1f / 90f);
                }
                UpdateTelemetrySnapshot();
            }
            catch (Exception ex)
            {
                SuperController.LogError("FrameGuardHUD ApplyPreset error: " + ex.Message);
            }
        }

        private void ApplyQualityTuple(int pixelLights, int msaa, ShadowQuality shadows, float fixedDt)
        {
            QualitySettings.pixelLightCount = pixelLights;
            QualitySettings.antiAliasing = msaa;
            QualitySettings.shadows = shadows;
            Time.fixedDeltaTime = Mathf.Clamp(fixedDt, 0.008f, 0.025f);

            if (_pixelLightSlider != null) _pixelLightSlider.valNoCallback = pixelLights;
            if (_msaaChooser != null) _msaaChooser.valNoCallback = MsaaIntToLabel(msaa);
        }

        private void RestoreBaselineQuality()
        {
            try
            {
                ApplyQualityTuple(_origPixelLightCount, _origAntiAliasing, _origShadows, _origFixedDeltaTime);
                if (_presetChooser != null) _presetChooser.valNoCallback = PRESET_CUSTOM;
                UpdateTelemetrySnapshot();
            }
            catch (Exception ex)
            {
                SuperController.LogError("FrameGuardHUD RestoreBaseline error: " + ex.Message);
            }
        }

        private void Update()
        {
            float dt = Time.unscaledDeltaTime;
            if (dt > 0.0001f && dt < 0.5f)
            {
                _smoothedDelta = Mathf.Lerp(_smoothedDelta, dt, 0.12f);
            }

            _sampleTimer += dt;
            _colliderSampleTimer += dt;
            if (_sampleTimer >= 0.5f)
            {
                _sampleTimer = 0f;
                UpdateTelemetrySnapshot();
            }
        }

        private void UpdateTelemetrySnapshot()
        {
            float frameMs = _smoothedDelta * 1000f;
            float fps = (_smoothedDelta > 0.0001f) ? (1f / _smoothedDelta) : 0f;

            try
            {
                if (SuperController.singleton != null)
                {
                    List<Atom> atoms = SuperController.singleton.GetAtoms();
                    _activeAtoms = (atoms != null) ? atoms.Count : 0;
                }
            }
            catch { _activeAtoms = 0; }

            // Sample full scene colliders only every 6 seconds to avoid VR frame-drop stutters.
            if (_colliderSampleTimer >= 6f)
            {
                _colliderSampleTimer = 0f;
                try
                {
                    Collider[] cols = UnityEngine.Object.FindObjectsOfType<Collider>();
                    _activeColliders = (cols != null) ? cols.Length : 0;
                }
                catch { _activeColliders = 0; }
            }

            try
            {
                _gfxMemMb = Profiler.GetAllocatedMemoryForGraphicsDriver() / (1024f * 1024f);
            }
            catch { _gfxMemMb = 0f; }

            try
            {
                _totalMemMb = Profiler.GetTotalAllocatedMemoryLong() / (1024f * 1024f);
            }
            catch { _totalMemMb = 0f; }

            if (frameMs <= 11.2f) _bottleneckHint = "Smooth (90Hz OK)";
            else if (frameMs <= 13.9f) _bottleneckHint = "72Hz OK / Watch GPU";
            else if (_activeColliders > 2500) _bottleneckHint = "CPU / Physics Heavy";
            else _bottleneckHint = "GPU / Shader / VRAM Load";

            _hudText = string.Format(
                "FrameGuard HUD\nFPS: {0:F1} ({1:F1} ms)\nStatus: {2}\nAtoms: {3} | Colliders: {4}\nGfx/VRAM Est: {5:F0} MB | Heap: {6:F0} MB\nLights: {7} | MSAA: {8}x | PhysHz: {9:F0}",
                fps, frameMs, _bottleneckHint, _activeAtoms, _activeColliders,
                _gfxMemMb, _totalMemMb, QualitySettings.pixelLightCount,
                QualitySettings.antiAliasing, (Time.fixedDeltaTime > 0f ? 1f / Time.fixedDeltaTime : 0f)
            );

            if (_telemetryReadout != null)
            {
                _telemetryReadout.val = _hudText;
            }
        }

        private void OnGUI()
        {
            if (_showOverlayBool == null || !_showOverlayBool.val) return;
            float scale = (_hudScaleSlider != null) ? _hudScaleSlider.val : 1f;

            if (_boxStyle == null)
            {
                _boxStyle = new GUIStyle(GUI.skin.box);
                _boxStyle.alignment = TextAnchor.UpperLeft;
            }
            if (_labelStyle == null)
            {
                _labelStyle = new GUIStyle(GUI.skin.label);
                _labelStyle.normal.textColor = new Color(0.88f, 0.96f, 1f, 1f);
            }
            _labelStyle.fontSize = Mathf.RoundToInt(13 * scale);

            float width = 310f * scale;
            float height = 118f * scale;
            Rect rect = new Rect(14f, 14f, width, height);
            GUI.Box(rect, string.Empty, _boxStyle);
            GUI.Label(new Rect(rect.x + 10f, rect.y + 8f, rect.width - 20f, rect.height - 16f), _hudText, _labelStyle);
        }

        private void OnDestroy()
        {
            RestoreBaselineQuality();
        }
    }
}
