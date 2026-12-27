"use client";

import React, { useState, useEffect } from 'react';
import { X, Cpu, Key, Sliders, Shield, Save, Check, Sparkles } from 'lucide-react';
import { fetchSettings, saveSettings, getStoredOverrides, saveStoredOverrides } from '../lib/api';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSettingsSaved: () => void;
}

const CLOUD_MODEL_PRESETS = [
  'gemini-3.5-flash-lite',
  'gemini-3-flash-preview',
  'gemini-3.5-flash',
  'gemini-flash-lite-latest',
];

export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose, onSettingsSaved }) => {
  const [provider, setProvider] = useState<'ollama' | 'google_ai'>('google_ai');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [googleAiKey, setGoogleAiKey] = useState('');
  const [googleAiModel, setGoogleAiModel] = useState('gemini-3.5-flash-lite');
  const [offlineMode, setOfflineMode] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setSaveError(null);
      const localOverrides = getStoredOverrides();
      fetchSettings().then(data => {
        if (data) {
          const isDemo = Boolean(data.demo_mode);
          setDemoMode(isDemo);
          const serverProvider = data.gemma_provider === 'ollama' ? 'ollama' : 'google_ai';
          setProvider((localOverrides?.provider as 'ollama' | 'google_ai') || serverProvider);
          setOllamaUrl(localOverrides?.ollama_base_url || data.ollama_base_url || 'http://localhost:11434');
          setGoogleAiKey(localOverrides?.google_ai_api_key || data.google_ai_api_key || '');
          const serverModel =
            !data.google_ai_model || data.google_ai_model === 'gemma-4'
              ? 'gemini-3.5-flash-lite'
              : data.google_ai_model;
          setGoogleAiModel(localOverrides?.google_ai_model || serverModel);
          setOfflineMode(
            typeof localOverrides?.offline_mode === 'boolean'
              ? localOverrides.offline_mode
              : Boolean(data.offline_mode)
          );
        } else {
          if (localOverrides) {
            if (localOverrides.provider) setProvider(localOverrides.provider);
            if (localOverrides.ollama_base_url) setOllamaUrl(localOverrides.ollama_base_url);
            if (localOverrides.google_ai_api_key) setGoogleAiKey(localOverrides.google_ai_api_key);
            if (localOverrides.google_ai_model) setGoogleAiModel(localOverrides.google_ai_model);
            if (typeof localOverrides.offline_mode === 'boolean') setOfflineMode(localOverrides.offline_mode);
          }
          setSaveError('Backend unreachable — saving locally for your browser session.');
        }
      });
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSave = async () => {
    setSaveError(null);
    const trimmedModel = googleAiModel.trim() || 'gemini-3.5-flash-lite';
    const trimmedKey = googleAiKey.trim();

    const overrides = {
      provider,
      ollama_base_url: ollamaUrl.trim() || 'http://localhost:11434',
      google_ai_model: trimmedModel,
      google_ai_api_key: trimmedKey || undefined,
      offline_mode: offlineMode,
    };

    // Always persist browser-session overrides so hosted demo users can switch providers/models freely
    saveStoredOverrides(overrides);

    if (!demoMode) {
      const res = await saveSettings({
        gemma_provider: provider,
        ollama_base_url: overrides.ollama_base_url,
        google_ai_api_key: trimmedKey,
        google_ai_model: trimmedModel,
        offline_mode: offlineMode,
      });
      if (!res.ok) {
        // Still allow browser-session override to succeed when demo mode or network error occurs
        setSaveError(res.error || 'Saved to browser session only.');
      }
    }

    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      onSettingsSaved();
      onClose();
    }, 500);
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 font-mono-tech select-none">
      <div className="w-full max-w-md bg-[#1A1F2B] border border-[#2A3142] rounded p-5 space-y-4 shadow-2xl max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between pb-3 border-b border-[#2A3142]">
          <h2 className="text-xs font-bold text-[#E8E6E0] flex items-center gap-2 uppercase tracking-wider font-sans">
            <Sliders className="w-4 h-4 text-[#C77B3D]" /> Agent Configuration
          </h2>
          <button onClick={onClose} className="p-1 rounded text-[#8C96A8] hover:text-[#E8E6E0] hover:bg-[#2A3142]">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Model Provider Choice */}
        <div className="space-y-2">
          <label className="text-[10px] uppercase font-bold text-[#8C96A8] flex items-center gap-1">
            <Cpu className="w-3.5 h-3.5 text-[#C77B3D]" /> Provider Selection
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setProvider('ollama')}
              className={`p-2.5 rounded border text-xs font-medium flex flex-col items-center gap-1 transition-all ${
                provider === 'ollama'
                  ? 'bg-[#12151C] border-[#C77B3D] text-[#C77B3D]'
                  : 'bg-[#12151C] border-[#2A3142] text-[#8C96A8] hover:border-[#353E54]'
              }`}
            >
              <span className="font-bold">Ollama (Local)</span>
              <span className="text-[9px] text-[#8C96A8]">Gemma 4 On-Device</span>
            </button>
            <button
              type="button"
              onClick={() => setProvider('google_ai')}
              className={`p-2.5 rounded border text-xs font-medium flex flex-col items-center gap-1 transition-all ${
                provider === 'google_ai'
                  ? 'bg-[#12151C] border-[#5B8DBE] text-[#5B8DBE]'
                  : 'bg-[#12151C] border-[#2A3142] text-[#8C96A8] hover:border-[#353E54]'
              }`}
            >
              <span className="font-bold">Google AI Studio</span>
              <span className="text-[9px] text-[#8C96A8]">Cloud API Fallback</span>
            </button>
          </div>
        </div>

        {/* Ollama Endpoint */}
        {provider === 'ollama' && (
          <div className="space-y-2">
            <div className="space-y-1">
              <label className="text-[11px] text-[#E8E6E0]">Ollama Endpoint</label>
              <input
                type="text"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
                className="w-full bg-[#12151C] border border-[#2A3142] rounded px-3 py-1.5 text-xs text-[#E8E6E0] focus:outline-none focus:border-[#C77B3D]"
              />
            </div>
            {demoMode && (
              <p className="text-[10px] text-amber-300/90 font-sans leading-relaxed">
                Note: The hosted cloud backend cannot reach <code className="text-amber-200">localhost:11434</code> on your PC. To run Gemma 4 locally with Ollama, run Gemma Nexus locally on your machine.
              </p>
            )}
          </div>
        )}

        {/* Google AI Studio Config */}
        {provider === 'google_ai' && (
          <div className="space-y-3">
            <div className="space-y-1">
              <label className="text-[11px] text-[#E8E6E0] flex items-center gap-1">
                <Sparkles className="w-3.5 h-3.5 text-[#5B8DBE]" /> Cloud Model ID (GOOGLE_AI_MODEL)
              </label>
              <input
                type="text"
                value={googleAiModel}
                onChange={(e) => setGoogleAiModel(e.target.value)}
                placeholder="gemini-3.5-flash-lite"
                className="w-full bg-[#12151C] border border-[#2A3142] rounded px-3 py-1.5 text-xs text-[#E8E6E0] focus:outline-none focus:border-[#5B8DBE]"
              />
              <div className="flex flex-wrap gap-1 pt-1">
                {CLOUD_MODEL_PRESETS.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setGoogleAiModel(preset)}
                    className={`px-2 py-0.5 rounded text-[10px] border transition-colors ${
                      googleAiModel === preset
                        ? 'bg-[#5B8DBE]/20 border-[#5B8DBE] text-[#E8E6E0]'
                        : 'bg-[#12151C] border-[#2A3142] text-[#8C96A8] hover:text-[#E8E6E0]'
                    }`}
                  >
                    {preset}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1">
              <label className="text-[11px] text-[#E8E6E0] flex items-center gap-1">
                <Key className="w-3.5 h-3.5 text-amber-400" /> Google AI Key (optional in demo)
              </label>
              <input
                type="password"
                value={googleAiKey}
                onChange={(e) => setGoogleAiKey(e.target.value)}
                placeholder={demoMode ? 'Leave blank to use hosted demo key' : 'AIzaSy...'}
                className="w-full bg-[#12151C] border border-[#2A3142] rounded px-3 py-1.5 text-xs text-[#E8E6E0] focus:outline-none focus:border-[#C77B3D]"
              />
            </div>
          </div>
        )}

        {/* Offline Mode */}
        <div className="flex items-center justify-between p-2.5 rounded bg-[#12151C] border border-[#2A3142]">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-400" />
            <div>
              <p className="text-xs font-semibold text-[#E8E6E0]">Strict Offline Mode</p>
              <p className="text-[10px] text-[#8C96A8]">Force Ollama local & block cloud network</p>
            </div>
          </div>
          <input
            type="checkbox"
            checked={offlineMode}
            onChange={(e) => setOfflineMode(e.target.checked)}
            className="w-4 h-4 accent-[#C77B3D]"
          />
        </div>

        {/* Info / Notice */}
        {(demoMode || saveError) && (
          <div className="p-2.5 rounded bg-[#12151C] border border-[#5B8DBE]/40 text-[11px] text-[#8C96A8] font-sans leading-relaxed">
            {saveError || 'Hosted demo mode: changes save to your browser session only and never overwrite the server key.'}
          </div>
        )}

        {/* Save Button */}
        <button
          type="button"
          onClick={handleSave}
          className="w-full btn-nexus-primary py-2 text-xs flex items-center justify-center gap-1.5"
        >
          {savedSuccess ? <Check className="w-3.5 h-3.5" /> : <Save className="w-3.5 h-3.5" />}
          <span>{savedSuccess ? 'Settings Saved' : 'Save Configuration'}</span>
        </button>
      </div>
    </div>
  );
};
