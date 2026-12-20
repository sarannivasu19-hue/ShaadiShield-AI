import React, { useCallback, useEffect, useState } from "react";
import { Inbox, Send, User, Phone, Armchair, CheckCheck } from "lucide-react";
import { orgApi } from "../../services/api";
import { OrganizerConversationSummary, PrivateMessageItem, WeddingEvent } from "../../types";

interface Props {
  event: WeddingEvent;
  onUnreadChange: (count: number) => void;
}

export function OrganizerInboxSection({ event, onUnreadChange }: Props) {
  const [conversations, setConversations] = useState<OrganizerConversationSummary[]>([]);
  const [selectedConvId, setSelectedConvId] = useState<string>("");
  const [activeGuest, setActiveGuest] = useState<any>(null);
  const [messages, setMessages] = useState<PrivateMessageItem[]>([]);
  const [replyText, setReplyText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadInbox = useCallback(async () => {
    try {
      const res = await orgApi.listInbox(event.id);
      setConversations(res.conversations || []);
      onUnreadChange(res.total_unread || 0);
      if (!selectedConvId && res.conversations?.length > 0) {
        setSelectedConvId(res.conversations[0].conversation_id);
      }
    } catch (err: any) {
      setError(err.message);
    }
  }, [event.id, onUnreadChange, selectedConvId]);

  const loadConversation = useCallback(
    async (convId: string) => {
      if (!convId) return;
      try {
        const res = await orgApi.getConversation(event.id, convId);
        setActiveGuest(res.guest);
        setMessages(res.messages || []);
        // Refresh inbox unread counts
        const inbox = await orgApi.listInbox(event.id);
        setConversations(inbox.conversations || []);
        onUnreadChange(inbox.total_unread || 0);
      } catch (err: any) {
        setError(err.message);
      }
    },
    [event.id, onUnreadChange]
  );

  useEffect(() => {
    loadInbox();
    const timer = window.setInterval(loadInbox, 5000);
    return () => window.clearInterval(timer);
  }, [loadInbox]);

  useEffect(() => {
    if (selectedConvId) {
      loadConversation(selectedConvId);
    }
  }, [selectedConvId, loadConversation]);

  async function handleReply(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedConvId || !replyText.trim()) return;
    setSending(true);
    setError("");
    try {
      const res = await orgApi.replyConversation(event.id, selectedConvId, replyText.trim());
      setMessages((prev) => [...prev, res.message]);
      setReplyText("");
      loadInbox();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden grid grid-cols-1 lg:grid-cols-3 min-h-[540px]">
      {/* Conversation List */}
      <div className="border-b lg:border-b-0 lg:border-r border-slate-200 flex flex-col">
        <div className="p-4 border-b border-slate-200 bg-ivory flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Inbox className="w-4 h-4 text-royal-900" />
            <h2 className="text-base font-bold text-royal-950 font-serif">Guest Messages</h2>
          </div>
          <span className="text-xs text-slate-500">{conversations.length} thread(s)</span>
        </div>

        <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
          {conversations.length === 0 ? (
            <div className="p-6 text-center text-sm text-slate-500">
              No private guest messages yet. When a guest sends a message from "Message Organizer", it will appear here.
            </div>
          ) : (
            conversations.map((c) => {
              const active = c.conversation_id === selectedConvId;
              return (
                <button
                  key={c.conversation_id}
                  onClick={() => setSelectedConvId(c.conversation_id)}
                  className={`w-full text-left p-4 transition hover:bg-ivory/70 ${
                    active ? "bg-ivory border-l-4 border-l-gold-500" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-royal-950 truncate">
                      {c.guest_name}
                    </span>
                    {c.unread_count > 0 && (
                      <span className="px-2 py-0.5 rounded-full bg-red-600 text-white text-[10px] font-bold">
                        {c.unread_count} new
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {c.mobile_number} • {c.table_number}
                  </div>
                  <p className="text-xs text-slate-700 mt-1.5 line-clamp-2">{c.latest_message}</p>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {new Date(c.last_message_at).toLocaleString()}
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Active Chat Panel */}
      <div className="lg:col-span-2 flex flex-col">
        {activeGuest ? (
          <>
            <div className="p-4 border-b border-slate-200 bg-ivory/60 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 text-royal-900" />
                  <h3 className="text-base font-bold text-royal-950 font-serif">
                    {activeGuest.full_name}
                  </h3>
                </div>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600 mt-1">
                  <span className="inline-flex items-center gap-1">
                    <Phone className="w-3.5 h-3.5 text-slate-400" />
                    {activeGuest.mobile_number}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Armchair className="w-3.5 h-3.5 text-gold-600" />
                    {activeGuest.table_number} ({(activeGuest.seat_numbers || []).join(", ")})
                  </span>
                </div>
              </div>
              <span className="text-xs px-2.5 py-1 rounded-full bg-royal-900/5 text-royal-900 font-medium">
                {event.name}
              </span>
            </div>

            <div className="flex-1 p-4 space-y-3 overflow-y-auto bg-slate-50/60 max-h-[380px]">
              {messages.map((m) => {
                const isOrg = m.sender_role === "ORGANIZER";
                return (
                  <div key={m.id} className={`flex ${isOrg ? "justify-end" : "justify-start"}`}>
                    <div
                      className={`max-w-[78%] rounded-2xl px-4 py-2.5 text-sm shadow-sm ${
                        isOrg
                          ? "bg-royal-900 text-white rounded-br-sm"
                          : "bg-white border border-slate-200 text-slate-800 rounded-bl-sm"
                      }`}
                    >
                      <p className="whitespace-pre-wrap leading-relaxed">{m.message_text}</p>
                      <div
                        className={`mt-1 flex items-center justify-end gap-1 text-[10px] ${
                          isOrg ? "text-slate-300" : "text-slate-400"
                        }`}
                      >
                        <span>{new Date(m.created_at).toLocaleTimeString()}</span>
                        {isOrg && <CheckCheck className="w-3 h-3 text-gold-400" />}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {error && (
              <div className="mx-4 mt-2 p-2.5 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg">
                {error}
              </div>
            )}

            <form onSubmit={handleReply} className="p-4 border-t border-slate-200 bg-white flex gap-2">
              <input
                type="text"
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="Type a text reply to this guest..."
                className="flex-1 px-3.5 py-2.5 border border-slate-300 rounded-xl text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sending || !replyText.trim()}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-royal-900 hover:bg-royal-800 text-white text-sm font-semibold rounded-xl disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
                Reply
              </button>
            </form>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center p-8 text-sm text-slate-500">
            Select a guest conversation from the inbox to read and reply.
          </div>
        )}
      </div>
    </div>
  );
}
