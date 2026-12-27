"use client";

import React, { useState, useEffect } from 'react';
import { Sidebar } from '../components/Sidebar';
import { ChatPanel } from '../components/ChatPanel';
import { ActivityTimeline } from '../components/ActivityTimeline';
import { FilePreviewPanel } from '../components/FilePreviewPanel';
import { SettingsModal } from '../components/SettingsModal';
import { ConfirmationModal } from '../components/ConfirmationModal';
import {
  fetchHistory,
  createNewChat,
  deleteChatSession,
  fetchSettings,
  getStoredOverrides,
  streamChatMessage,
  confirmAction,
  uploadFile,
  ChatSession,
  Message,
  ToolStepEvent,
  ClientConfigOverrides
} from '../lib/api';

export default function Home() {
  const [chats, setChats] = useState<ChatSession[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [events, setEvents] = useState<ToolStepEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [lastUserPrompt, setLastUserPrompt] = useState<string>('');

  // Settings & Error State
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [provider, setProvider] = useState('google_ai');
  const [activeModel, setActiveModel] = useState<string>('');
  const [isOffline, setIsOffline] = useState(false);
  const [clientOverrides, setClientOverrides] = useState<ClientConfigOverrides | null>(null);

  const [connectionError, setConnectionError] = useState<{
    message: string;
    lastError?: string;
    debugPayload?: string;
  } | null>(null);

  const [confirmationState, setConfirmationState] = useState<{
    isOpen: boolean;
    confirmationId: string | null;
    toolName: string | null;
    toolArgs: Record<string, any> | null;
  }>({
    isOpen: false,
    confirmationId: null,
    toolName: null,
    toolArgs: null
  });

  const [previewFilePath, setPreviewFilePath] = useState<string | null>(null);

  useEffect(() => {
    loadHistory();
    loadConfig();
  }, []);

  const loadConfig = async () => {
    const overrides = getStoredOverrides();
    setClientOverrides(overrides);
    const data = await fetchSettings();
    const resolvedProvider = overrides?.provider || data?.gemma_provider || 'google_ai';
    const resolvedOffline =
      typeof overrides?.offline_mode === 'boolean'
        ? overrides.offline_mode
        : Boolean(data?.offline_mode);
    setProvider(resolvedProvider);
    setIsOffline(resolvedOffline);
    if (resolvedProvider === 'ollama' || resolvedOffline) {
      setActiveModel(overrides?.ollama_model || data?.ollama_model || 'gemma4:latest');
    } else {
      const serverModel =
        !data?.google_ai_model || data?.google_ai_model === 'gemma-4'
          ? 'gemini-3.5-flash-lite'
          : data.google_ai_model;
      setActiveModel(overrides?.google_ai_model || serverModel);
    }
  };

  const loadHistory = async () => {
    const history = await fetchHistory();
    setChats(history);
    if (history.length > 0 && !activeChatId) {
      setActiveChatId(history[0].id);
      setMessages(history[0].messages || []);
    }
  };

  const handleNewChat = async () => {
    const newChat = await createNewChat("New Session");
    if (!newChat) {
      setConnectionError({
        message: "Can't reach the Gemma Nexus backend server right now. If hosted on Render free tier, it may be waking up or failed to start (HTTP 502)."
      });
      return;
    }
    setChats([newChat, ...chats]);
    setActiveChatId(newChat.id);
    setMessages([]);
    setEvents([]);
    setConnectionError(null);
  };

  const handleSelectChat = (id: string) => {
    setActiveChatId(id);
    const selected = chats.find(c => c.id === id);
    setMessages(selected?.messages || []);
    setEvents([]);
    setConnectionError(null);
  };

  const handleSendMessage = async (text: string) => {
    let chatId = activeChatId;
    if (!chatId) {
      const newChat = await createNewChat(text.slice(0, 30));
      if (!newChat) {
        setConnectionError({
          message: "Can't reach the Gemma Nexus backend server to start a session. Please check that the backend is online."
        });
        return;
      }
      chatId = newChat.id;
      setActiveChatId(chatId);
      setChats([newChat, ...chats]);
    }

    setLastUserPrompt(text);
    const userMsg: Message = {
      id: Date.now().toString(),
      chat_id: chatId,
      role: 'user',
      content: text,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMsg]);
    setIsStreaming(true);
    setEvents([]);
    setConnectionError(null);

    streamChatMessage(
      chatId,
      text,
      (ev: ToolStepEvent) => {
        setEvents(prev => [...prev, ev]);

        if (ev.step_type === 'error') {
          setIsStreaming(false);
          const toolResult = ev.tool_result || {};
          setConnectionError({
            message: ev.reasoning || 'Connection failed.',
            lastError: toolResult.last_error,
            debugPayload: toolResult.debug_payload
          });
        }

        if (ev.step_type === 'confirmation_required' && ev.confirmation_id) {
          setConfirmationState({
            isOpen: true,
            confirmationId: ev.confirmation_id,
            toolName: ev.tool_name || null,
            toolArgs: ev.tool_args || null
          });
        }

        if (ev.step_type === 'final_response' && ev.reasoning) {
          const asstMsg: Message = {
            id: (Date.now() + 1).toString(),
            chat_id: chatId!,
            role: 'assistant',
            content: ev.reasoning,
            citations: ev.citations,
            created_at: new Date().toISOString()
          };
          setMessages(prev => [...prev, asstMsg]);
        }
      },
      () => {
        setIsStreaming(false);
        loadHistory();
      },
      clientOverrides || getStoredOverrides()
    );
  };

  const handleRetryConnection = () => {
    if (lastUserPrompt) {
      handleSendMessage(lastUserPrompt);
    }
  };

  const handleFileUpload = async (file: File) => {
    try {
      const res = await uploadFile(file);
      if (res && res.path) {
        handleSendMessage(`I have uploaded a file: "${file.name}" at path: "${res.path}". Please analyze its contents.`);
      }
    } catch (e) {
      console.error('File upload error:', e);
    }
  };

  const handleApproveAction = async (id: string) => {
    await confirmAction(id, true);
    setConfirmationState({ isOpen: false, confirmationId: null, toolName: null, toolArgs: null });
  };

  const handleRejectAction = async (id: string) => {
    await confirmAction(id, false);
    setConfirmationState({ isOpen: false, confirmationId: null, toolName: null, toolArgs: null });
  };

  const handleDeleteChat = async (id: string) => {
    const success = await deleteChatSession(id);
    if (success) {
      const updatedChats = chats.filter(c => c.id !== id);
      setChats(updatedChats);
      if (activeChatId === id) {
        if (updatedChats.length > 0) {
          setActiveChatId(updatedChats[0].id);
          setMessages(updatedChats[0].messages || []);
        } else {
          setActiveChatId(null);
          setMessages([]);
          setEvents([]);
        }
      }
    }
  };

  const activeChat = chats.find(c => c.id === activeChatId);

  return (
    <div className="flex h-screen w-screen bg-[#12151C] overflow-hidden p-2 gap-2 font-sans">
      {/* Sidebar Navigation */}
      <Sidebar
        chats={chats}
        activeChatId={activeChatId}
        onSelectChat={handleSelectChat}
        onDeleteChat={handleDeleteChat}
        onNewChat={handleNewChat}
        onOpenSettings={() => setIsSettingsOpen(true)}
        provider={provider}
        activeModel={activeModel}
        isOffline={isOffline}
      />

      {/* Main Chat Panel */}
      <ChatPanel
        messages={messages}
        activeChatTitle={activeChat?.title || ''}
        onSendMessage={handleSendMessage}
        onFileUpload={handleFileUpload}
        isStreaming={isStreaming}
        onPreviewFile={(path) => setPreviewFilePath(path)}
        connectionError={connectionError}
        onRetryConnection={handleRetryConnection}
        onDismissConnectionError={() => setConnectionError(null)}
      />

      {/* Signature Nexus Convergence Graph & Timeline */}
      <ActivityTimeline
        events={events}
        isThinking={isStreaming}
      />

      {/* File Preview Drawer */}
      {previewFilePath && (
        <FilePreviewPanel
          filePath={previewFilePath}
          onClose={() => setPreviewFilePath(null)}
        />
      )}

      {/* Settings Modal */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSettingsSaved={loadConfig}
      />

      {/* Confirmation Modal */}
      <ConfirmationModal
        isOpen={confirmationState.isOpen}
        confirmationId={confirmationState.confirmationId}
        toolName={confirmationState.toolName}
        toolArgs={confirmationState.toolArgs}
        onApprove={handleApproveAction}
        onReject={handleRejectAction}
      />
    </div>
  );
}
