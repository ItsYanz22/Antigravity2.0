"use client";

import React, { useState, useEffect } from 'react';
import { X, Cpu, Key, Sliders, Shield, Save, Check } from 'lucide-react';
import { fetchSettings, saveSettings } from '../lib/api';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSettingsSaved: () => void;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose, onSettingsSaved }) => {
  const [provider, setProvider] = useState('ollama');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [googleAiKey, setGoogleAiKey] = useState('');
  const [offlineMode, setOfflineMode] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setSaveError(null);
      fetchSettings().then(data => {
        if (data) {
          setProvider(data.gemma_provider || 'ollama');
          setOllamaUrl(data.ollama_base_url || 'http://localhost:11434');
          setGoogleAiKey(data.google_ai_api_key || '');
          setOfflineMode(data.offline_mode || false);
          setDemoMode(Boolean(data.demo_mode));
        } else {
          setSaveError('Unable to reach backend server to load current settings.');
        }
      });
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSave = async () => {
    setSaveError(null);
    const res = await saveSettings({
      gemma_provider: provider,
      ollama_base_url: ollamaUrl,
      google_ai_api_key: googleAiKey,
      offline_mode: offlineMode
    });
    if (!res.ok) {
      setSaveError(res.error || 'Failed to save settings.');
      return;
    }
    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      onSettingsSaved();
      onClose();
    }, 800);
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 font-mono-tech select-none">
      <div className="w-full max-w-md bg-[#1A1F2B] border border-[#2A3142] rounded p-5 space-y-5 shadow-2xl">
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
              onClick={() => setProvider('ollama')}
              className={`p-2.5 rounded border text-xs font-medium flex flex-col items-center gap-1 transition-all ${
                provider === 'ollama'
                  ? 'bg-[#12151C] border-[#C77B3D] text-[#C77B3D]'
                  : 'bg-[#12151C] border-[#2A3142] text-[#8C96A8] hover:border-[#353E54]'
              }`}
            >
              <span className="font-bold">Ollama (Local)</span>
              <span className="text-[9px] text-[#8C96A8]">On-Device Privacy</span>
            </button>
            <button
              onClick={() => setProvider('google_ai')}
              className={`p-2.5 rounded border text-xs font-medium flex flex-col items-center gap-1 transition-all ${
                provider === 'google_ai'
                  ? 'bg-[#12151C] border-[#5B8DBE] text-[#5B8DBE]'
                  : 'bg-[#12151C] border-[#2A3142] text-[#8C96A8] hover:border-[#353E54]'
              }`}
            >
              <span className="font-bold">Google AI Studio</span>
              <span className="text-[9px] text-[#8C96A8]">Cloud Endpoint</span>
            </button>
          </div>
        </div>

        {/* Ollama Endpoint */}
        {provider === 'ollama' && (
          <div className="space-y-1">
            <label className="text-[11px] text-[#E8E6E0]">Ollama Endpoint</label>
            <input
              type="text"
              value={ollamaUrl}
              onChange={(e) => setOllamaUrl(e.target.value)}
              className="w-full bg-[#12151C] border border-[#2A3142] rounded px-3 py-1.5 text-xs text-[#E8E6E0] focus:outline-none focus:border-[#C77B3D]"
            />
          </div>
        )}

        {/* Google AI Key */}
        {provider === 'google_ai' && (
          <div className="space-y-1">
            <label className="text-[11px] text-[#E8E6E0] flex items-center gap-1">
              <Key className="w-3.5 h-3.5 text-amber-400" /> Google AI Key (GOOGLE_AI_API_KEY)
            </label>
            <input
              type="password"
              value={googleAiKey}
              onChange={(e) => setGoogleAiKey(e.target.value)}
              placeholder="AIzaSy..."
              className="w-full bg-[#12151C] border border-[#2A3142] rounded px-3 py-1.5 text-xs text-[#E8E6E0] focus:outline-none focus:border-[#C77B3D]"
            />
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

        {/* Save Error / Demo Mode Notice */}
        {(demoMode || saveError) && (
          <div className="p-2.5 rounded bg-[#12151C] border border-amber-500/40 text-[11px] text-amber-300 font-sans">
            {saveError || 'Hosted demo mode is active: server provider settings are read-only.'}
          </div>
        )}

        {/* Save Button */}
        <button
          onClick={handleSave}
          disabled={demoMode}
          className="w-full btn-nexus-primary py-2 text-xs flex items-center justify-center gap-1.5 disabled:opacity-40"
        >
          {savedSuccess ? <Check className="w-3.5 h-3.5" /> : <Save className="w-3.5 h-3.5" />}
          <span>{savedSuccess ? 'Settings Saved' : 'Save Configuration'}</span>
        </button>
      </div>
    </div>
  );
};
