"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  chatWithAssistantApi,
  deleteConversationApi,
  getConversationHistoryApi,
  getConversationsApi,
} from "@/services/assistant-api";
import {
  AssistantResponse,
  CitationItem,
  ConversationResponse,
  MessageResponse,
} from "@/types/assistant";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { AssistantIcon, PlusIcon, CloseIcon, ShieldIcon } from "@/components/ui/icons";

interface AssistantWorkspaceProps {
  caseId: string;
  caseCode?: string;
}

const QUICK_QUESTIONS = [
  "Summarize this case evidence and main leads.",
  "Which entities are most structurally important?",
  "Explain the highest-priority anomaly.",
  "Show transaction activity patterns.",
  "What evidence supports the main relationships?",
];

export function AssistantWorkspace({ caseId, caseCode }: AssistantWorkspaceProps) {
  const { accessToken } = useAuth();
  const [conversations, setConversations] = useState<ConversationResponse[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageResponse[]>([]);
  const [inputQuestion, setInputQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Selected citation for inspector drawer
  const [selectedCitation, setSelectedCitation] = useState<CitationItem | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const fetchConversations = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await getConversationsApi(accessToken, caseId);
      setConversations(data);
      if (data.length > 0 && !activeConversationId) {
        setActiveConversationId(data[0].id);
      }
    } catch (err: unknown) {
      console.error("Failed to load conversations", err);
    }
  }, [accessToken, caseId, activeConversationId]);

  const loadConversationHistory = useCallback(
    async (convId: string) => {
      if (!accessToken) return;
      try {
        const conv = await getConversationHistoryApi(accessToken, caseId, convId);
        setMessages(conv.messages);
      } catch (err: unknown) {
        console.error("Failed to load conversation history", err);
      }
    },
    [accessToken, caseId]
  );

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  useEffect(() => {
    if (activeConversationId) {
      loadConversationHistory(activeConversationId);
    } else {
      setMessages([]);
    }
  }, [activeConversationId, loadConversationHistory]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSendQuestion = async (qText?: string) => {
    const questionToAsk = (qText || inputQuestion).trim();
    if (!questionToAsk || !accessToken || loading) return;

    setInputQuestion("");
    setLoading(true);
    setError(null);

    const tempUserMsg: MessageResponse = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConversationId || "new",
      case_id: caseId,
      role: "USER",
      content: questionToAsk,
      model: "GraphRAG-Ollama",
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res: AssistantResponse = await chatWithAssistantApi(
        accessToken,
        caseId,
        questionToAsk,
        activeConversationId || undefined
      );

      if (!activeConversationId) {
        setActiveConversationId(res.conversation_id);
        fetchConversations();
      }

      const completedMsg: MessageResponse = {
        id: `msg-${Date.now()}`,
        conversation_id: res.conversation_id,
        case_id: res.case_id,
        role: "ASSISTANT",
        content: res.answer,
        citations_json: res.citations,
        model: res.model,
        created_at: res.created_at || new Date().toISOString(),
      };

      setMessages((prev) => [...prev.filter((m) => m.id !== tempUserMsg.id), tempUserMsg, completedMsg]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to query AI Assistant.");
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
    } finally {
      setLoading(false);
    }
  };

  const handleNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
    setError(null);
  };

  const handleDeleteConversation = async (convId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!accessToken) return;
    try {
      await deleteConversationApi(accessToken, caseId, convId);
      if (activeConversationId === convId) {
        handleNewChat();
      }
      fetchConversations();
    } catch (err: unknown) {
      console.error("Failed to delete conversation", err);
    }
  };

  // Collect all unique citations across current conversation thread
  const activeCitations = React.useMemo(() => {
    const map = new Map<string, CitationItem>();
    messages.forEach((m) => {
      m.citations_json?.forEach((c) => {
        const key = `${c.citation_type}-${c.target_id}`;
        if (!map.has(key)) map.set(key, c);
      });
    });
    return Array.from(map.values());
  }, [messages]);

  return (
    <div className="space-y-6">
      {/* Workspace Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              GraphRAG AI Copilot
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Grounded Case Assistant</h2>
          <p className="text-xs text-slate-400">
            Read-only evidence search, graph context reasoning, and interactive citation provenance.
          </p>
        </div>

        <Button variant="primary" size="sm" onClick={handleNewChat} leftIcon={<PlusIcon size={14} />}>
          New Conversation
        </Button>
      </div>

      {/* 3-Column Desktop Grid Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Column 1: Conversations History Sidebar (3 cols) */}
        <div className="lg:col-span-3 rounded-lg border border-white/10 bg-[#0d1117] p-3 space-y-3">
          <div className="flex items-center justify-between border-b border-white/10 pb-2.5">
            <h3 className="text-xs font-mono font-semibold text-slate-400 uppercase tracking-wider">
              Threads ({conversations.length})
            </h3>
            <button onClick={handleNewChat} className="text-slate-400 hover:text-[#3dd3b2] transition-colors" title="New Chat">
              <PlusIcon size={14} />
            </button>
          </div>

          <div className="space-y-1 max-h-[500px] overflow-y-auto pr-1">
            {conversations.length === 0 ? (
              <p className="text-[11px] text-slate-500 font-mono py-4 text-center">No prior threads</p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  onClick={() => setActiveConversationId(c.id)}
                  className={`group flex items-center justify-between cursor-pointer rounded p-2 text-xs transition-colors ${
                    activeConversationId === c.id
                      ? "bg-[#3dd3b2]/10 text-[#3dd3b2] border border-[#3dd3b2]/30 font-semibold"
                      : "text-slate-300 hover:bg-white/5"
                  }`}
                >
                  <span className="truncate max-w-[140px] font-mono text-[11px]">{c.title || "Untitled Chat"}</span>
                  <button
                    onClick={(e) => handleDeleteConversation(c.id, e)}
                    className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 transition-opacity"
                    title="Delete Thread"
                  >
                    <CloseIcon size={13} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Column 2: Chat Thread (6 cols) */}
        <div className="lg:col-span-6 flex flex-col h-[560px] rounded-lg border border-white/10 bg-[#0d1117] overflow-hidden">
          <div className="border-b border-white/10 bg-[#07090e] px-4 py-2.5 flex items-center justify-between">
            <span className="text-xs font-mono font-semibold text-white flex items-center gap-2">
              <AssistantIcon size={15} className="text-[#3dd3b2]" />
              <span>Grounded Investigation Chat</span>
            </span>
            <Badge variant="success">READ-ONLY SECURED</Badge>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
            {messages.length === 0 ? (
              <div className="py-12 text-center space-y-4">
                <AssistantIcon size={32} className="mx-auto text-slate-500" />
                <p className="text-sm font-medium text-slate-300">Case Assistant Ready</p>
                <p className="text-xs text-slate-500 max-w-sm mx-auto">
                  Ask questions about ingested evidence files, resolved entity profiles, or graph analytics.
                </p>

                <div className="flex flex-wrap justify-center gap-2 max-w-lg mx-auto pt-2">
                  {QUICK_QUESTIONS.map((q, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSendQuestion(q)}
                      className="rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-[11px] font-mono text-slate-300 hover:border-[#3dd3b2]/50 hover:text-white transition-all"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className="space-y-3">
                  {m.role === "USER" ? (
                    <div className="flex justify-end">
                      <div className="max-w-md rounded-lg bg-[#131922] border border-white/10 p-3 text-slate-200 font-medium">
                        {m.content}
                      </div>
                    </div>
                  ) : (
                    <div className="flex justify-start">
                      <div className="max-w-lg rounded-lg bg-[#07090e] border border-[#3dd3b2]/20 p-4 space-y-3 text-slate-200">
                        {m.content ? (
                          <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
                        ) : (
                          <div className="flex items-center gap-2 text-slate-400 font-mono">
                            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-[#3dd3b2] border-t-transparent" />
                            <span>Searching case evidence graph...</span>
                          </div>
                        )}

                        {m.citations_json && m.citations_json.length > 0 && (
                          <div className="pt-3 border-t border-white/10 space-y-1.5">
                            <span className="text-[10px] font-mono uppercase text-slate-500 font-semibold block">
                              Evidence Citations ({m.citations_json.length}):
                            </span>
                            <div className="flex flex-wrap gap-1.5">
                              {m.citations_json.map((c, i) => (
                                <button
                                  key={i}
                                  onClick={() => setSelectedCitation(c)}
                                  className="rounded border border-[#3dd3b2]/40 bg-[#3dd3b2]/10 px-2 py-0.5 text-[10px] font-mono text-[#3dd3b2] hover:bg-[#3dd3b2]/20 transition-colors"
                                >
                                  [{c.target_id || c.label}]
                                </button>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="border-t border-white/10 bg-[#07090e] p-3">
            {error && <div className="mb-2 text-[11px] font-mono text-rose-400">{error}</div>}
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Ask assistant about case evidence, graph paths, or anomalies..."
                value={inputQuestion}
                onChange={(e) => setInputQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSendQuestion()}
                className="flex-1 rounded border border-white/10 bg-[#131922] px-3 py-2 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
              />
              <Button
                variant="primary"
                size="md"
                isLoading={loading}
                disabled={!inputQuestion.trim()}
                onClick={() => handleSendQuestion()}
              >
                Ask Copilot
              </Button>
            </div>
          </div>
        </div>

        {/* Column 3: Grounded Source Provenance Citations Panel (3 cols) */}
        <div className="lg:col-span-3 rounded-lg border border-white/10 bg-[#0d1117] p-3 space-y-3">
          <div className="border-b border-white/10 pb-2.5 flex items-center justify-between">
            <h3 className="text-xs font-mono font-semibold text-white uppercase tracking-wider flex items-center gap-1.5">
              <ShieldIcon size={14} className="text-[#3dd3b2]" />
              <span>Evidence Sources</span>
            </h3>
            <span className="text-[10px] font-mono text-slate-500">{activeCitations.length} active</span>
          </div>

          <div className="space-y-2 max-h-[480px] overflow-y-auto pr-1">
            {activeCitations.length === 0 ? (
              <p className="text-[11px] text-slate-500 font-mono py-8 text-center">
                Ask a question to load grounded evidence citations.
              </p>
            ) : (
              activeCitations.map((c, idx) => (
                <div
                  key={idx}
                  onClick={() => setSelectedCitation(c)}
                  className="cursor-pointer rounded border border-white/10 bg-[#131922] p-2.5 text-[11px] transition-colors hover:border-[#3dd3b2]/40"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono text-[10px] font-semibold text-[#3dd3b2]">{c.citation_type}</span>
                    <span className="font-mono text-[9px] text-slate-500">{c.target_id.slice(0, 8)}</span>
                  </div>
                  <p className="font-medium text-white truncate">{c.label || c.target_id}</p>
                  {c.source && <p className="mt-1 text-[10px] font-mono text-slate-400 truncate">Source: {c.source}</p>}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Citation Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedCitation}
        onClose={() => setSelectedCitation(null)}
        title={`Citation: ${selectedCitation?.label || selectedCitation?.target_id}`}
        subtitle={`Type: ${selectedCitation?.citation_type}`}
      >
        {selectedCitation && (
          <div className="space-y-3 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Citation Type:</span>
                <span className="text-[#3dd3b2] font-semibold">{selectedCitation.citation_type}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Target ID:</span>
                <span className="text-sky-300">{selectedCitation.target_id}</span>
              </div>
              {selectedCitation.source && (
                <div className="flex justify-between">
                  <span className="text-slate-500">File Source:</span>
                  <span className="text-white">{selectedCitation.source}</span>
                </div>
              )}
              {selectedCitation.row !== undefined && (
                <div className="flex justify-between">
                  <span className="text-slate-500">Row Index:</span>
                  <span className="text-amber-400">Row #{selectedCitation.row}</span>
                </div>
              )}
            </div>
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
