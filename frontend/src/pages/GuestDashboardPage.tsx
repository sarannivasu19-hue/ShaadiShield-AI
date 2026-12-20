import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Home,
  Armchair,
  Bell,
  Volume2,
  CalendarClock,
  User,
  Sparkles,
  Wifi,
  WifiOff,
  Check,
  CheckCheck,
  LogOut,
  MessageCircle,
  Send,
  HeartHandshake,
  Snowflake,
  MapPin,
  Navigation,
  Clock,
} from "lucide-react";
import { getApiUrl, getGuestToken, getWsUrl, guestApi, setGuestToken } from "../services/api";
import {
  AnnouncementItem,
  GuestThankYouItem,
  PrivateMessageItem,
  WelcomeMessageItem,
  WinterPlaceRecommendationItem,
} from "../types";

const TABS = [
  { id: "home", label: "Home", icon: Home },
  { id: "thankyou", label: "Thank You & Explore Nearby", icon: HeartHandshake },
  { id: "seats", label: "My Seats", icon: Armchair },
  { id: "announcements", label: "Announcements", icon: Bell },
  { id: "chat", label: "Message Organizer", icon: MessageCircle },
  { id: "voice", label: "Voice Announcements", icon: Volume2 },
  { id: "schedule", label: "Schedule", icon: CalendarClock },
  { id: "profile", label: "Profile", icon: User },
];

export default function GuestDashboardPage() {
  const navigate = useNavigate();
  const [tab, setTab] = useState("home");
  const [dash, setDash] = useState<any>(null);
  const [announcements, setAnnouncements] = useState<AnnouncementItem[]>([]);
  const [thankYouMsgs, setThankYouMsgs] = useState<GuestThankYouItem[]>([]);
  const [winterRecs, setWinterRecs] = useState<WinterPlaceRecommendationItem[]>([]);
  const [winterTags, setWinterTags] = useState<string[]>([]);
  const [selectedExpTag, setSelectedExpTag] = useState("ALL");
  const [wsConnected, setWsConnected] = useState(false);
  const [selectedLang, setSelectedLang] = useState("en");
  const [liveBanner, setLiveBanner] = useState("");
  const [chatMessages, setChatMessages] = useState<PrivateMessageItem[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [sendingChat, setSendingChat] = useState(false);

  const loadChat = useCallback(async () => {
    try {
      const res = await guestApi.getChat();
      setChatMessages(res.messages || []);
    } catch {
      // ignore
    }
  }, []);

  const loadData = useCallback(async () => {
    try {
      const [d, a, ty] = await Promise.all([
        guestApi.dashboard(),
        guestApi.announcements(),
        guestApi.thankYouWinter().catch(() => null),
      ]);
      setDash(d);
      setAnnouncements(a.announcements || []);
      if (ty) {
        setThankYouMsgs(ty.thank_you_messages || []);
        setWinterRecs(ty.recommendations || []);
        setWinterTags(ty.winter_experience_tags || []);
      }
      if (d?.guest?.preferred_language) setSelectedLang(d.guest.preferred_language);
    } catch {
      setGuestToken("");
      navigate("/");
    }
  }, [navigate]);

  useEffect(() => {
    loadData();
    loadChat();
  }, [loadData, loadChat]);

  useEffect(() => {
    if (tab !== "chat") return;
    loadChat();
    const timer = window.setInterval(loadChat, 5000);
    return () => window.clearInterval(timer);
  }, [tab, loadChat]);

  // Real-time WebSocket connection with automatic reconnect & HTTP polling fallback
  useEffect(() => {
    const eventId = dash?.event?.id;
    const token = getGuestToken();
    if (!eventId || !token) return;

    const wsUrl = getWsUrl(`/ws/events/${eventId}?token=${encodeURIComponent(token)}`);
    let ws: WebSocket | null = null;
    let pollTimer: number | undefined;
    let reconnectTimer: number | undefined;
    let closedByCleanup = false;

    const startPolling = () => {
      if (pollTimer) return;
      pollTimer = window.setInterval(() => {
        loadData();
        loadChat();
      }, 8000);
    };

    const connectWs = () => {
      if (!wsUrl || closedByCleanup) {
        startPolling();
        return;
      }
      ws = new WebSocket(wsUrl);
      ws.onopen = () => {
        setWsConnected(true);
        if (pollTimer) {
          clearInterval(pollTimer);
          pollTimer = undefined;
        }
        loadData();
      };
      ws.onclose = () => {
        setWsConnected(false);
        startPolling();
        if (!closedByCleanup) {
          reconnectTimer = window.setTimeout(connectWs, 5000);
        }
      };
      ws.onerror = () => {
        setWsConnected(false);
        startPolling();
      };
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "ANNOUNCEMENT") {
            setLiveBanner(`New announcement: ${msg.title}`);
            setTimeout(() => setLiveBanner(""), 5000);
            loadData();
          } else if (msg.type === "PRIVATE_MESSAGE") {
            setLiveBanner("New reply from Event Organizer");
            setTimeout(() => setLiveBanner(""), 5000);
            loadChat();
          } else if (msg.type === "THANK_YOU_RECEIVED") {
            setLiveBanner(`New Thank-You Message: ${msg.title}`);
            setTimeout(() => setLiveBanner(""), 5000);
            loadData();
          }
        } catch {
          // ignore
        }
      };
    };

    connectWs();
    return () => {
      closedByCleanup = true;
      if (pollTimer) clearInterval(pollTimer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [dash?.event?.id, loadData, loadChat]);

  async function markRead(notificationId?: string) {
    if (!notificationId) return;
    await guestApi.markRead(notificationId);
    loadData();
  }

  async function handleSendChat(e: React.FormEvent) {
    e.preventDefault();
    if (!chatInput.trim()) return;
    setSendingChat(true);
    try {
      const res = await guestApi.sendChat(chatInput.trim());
      setChatMessages((prev) => [...prev, res.message]);
      setChatInput("");
    } finally {
      setSendingChat(false);
    }
  }

  function handleSignOut() {
    setGuestToken("");
    navigate("/");
  }

  if (!dash) {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center text-sm text-slate-600">
        Loading your Guest Dashboard...
      </div>
    );
  }

  const { guest, event, seating, unread_count, welcome_messages = [] } = dash;
  const voiceItems = announcements.filter((a) => a.voice);
  const personalizedWelcome = (welcome_messages as WelcomeMessageItem[]).find(
    (w) => w.welcome_type === "PERSONALIZED"
  );
  const commonWelcome = (welcome_messages as WelcomeMessageItem[]).find(
    (w) => w.welcome_type === "COMMON"
  );

  return (
    <div className="min-h-screen bg-ivory flex flex-col">
      <header className="bg-royal-900 text-white px-4 sm:px-6 py-3 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center gap-2.5">
          <Sparkles className="w-5 h-5 text-gold-400" />
          <div>
            <div className="font-bold text-sm leading-tight">{event?.name}</div>
            <div className="text-[11px] text-gold-400">Guest Portal • {guest.full_name}</div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full bg-royal-800 border border-royal-700">
            {wsConnected ? (
              <>
                <Wifi className="w-3 h-3 text-emerald-400" />
                Live
              </>
            ) : (
              <>
                <WifiOff className="w-3 h-3 text-slate-400" />
                Reconnecting
              </>
            )}
          </span>
          <button
            onClick={handleSignOut}
            className="inline-flex items-center gap-1 text-xs text-slate-300 hover:text-white"
          >
            <LogOut className="w-3.5 h-3.5" />
            Exit
          </button>
        </div>
      </header>

      {liveBanner && (
        <div className="bg-gold-500 text-royal-950 text-center py-2 px-4 text-xs font-bold">
          {liveBanner}
        </div>
      )}

      <div className="bg-white border-b border-slate-200 overflow-x-auto">
        <nav className="max-w-5xl mx-auto px-4 flex gap-1">
          {TABS.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 px-3.5 py-3 text-xs font-semibold border-b-2 whitespace-nowrap transition ${
                  active
                    ? "border-gold-500 text-royal-900"
                    : "border-transparent text-slate-500 hover:text-royal-900"
                }`}
              >
                <Icon className="w-4 h-4" />
                {t.label}
                {t.id === "announcements" && unread_count > 0 && (
                  <span className="px-1.5 py-0.2 rounded-full bg-red-600 text-white text-[10px]">
                    {unread_count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <main className="flex-1 max-w-5xl w-full mx-auto p-4 sm:p-6 space-y-5">
        {tab === "home" && (
          <>
            <div className="bg-royal-900 text-white rounded-2xl p-6 shadow-sm space-y-2">
              <div className="text-xs uppercase font-semibold text-gold-400">
                Registration Status: {guest.status}
              </div>
              <h1 className="text-2xl font-bold">Welcome, {guest.full_name}!</h1>
              <p className="text-sm text-slate-300">
                {event?.event_date} • {event?.event_time} • {event?.venue_name}
              </p>
              <div className="pt-3 flex flex-wrap gap-3 text-xs">
                <div className="bg-royal-800 px-3.5 py-2 rounded-lg border border-royal-700">
                  Assigned Table: <strong className="text-gold-400">{seating.primary_table}</strong>
                </div>
                <div className="bg-royal-800 px-3.5 py-2 rounded-lg border border-royal-700">
                  Seats: <strong className="text-gold-400">{seating.seat_labels.join(", ")}</strong>
                </div>
                <div className="bg-royal-800 px-3.5 py-2 rounded-lg border border-royal-700">
                  Attendees: <strong>{guest.attendee_count}</strong>
                </div>
              </div>
            </div>

            {/* Automatic Personalized & Common Welcome Messages */}
            {(personalizedWelcome || commonWelcome) && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {personalizedWelcome && (
                  <div className="bg-white rounded-2xl border border-gold-400/60 p-5 shadow-sm space-y-2">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-gold-600">
                      <HeartHandshake className="w-4 h-4" />
                      Personal Wedding Welcome
                    </div>
                    <p className="text-sm text-slate-800 whitespace-pre-line leading-relaxed">
                      {personalizedWelcome.message_text}
                    </p>
                  </div>
                )}
                {commonWelcome && (
                  <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-royal-900">
                      <Sparkles className="w-4 h-4 text-gold-500" />
                      Organizer Welcome Broadcast
                    </div>
                    <p className="text-sm text-slate-800 whitespace-pre-line leading-relaxed">
                      {commonWelcome.message_text}
                    </p>
                  </div>
                )}
              </div>
            )}

            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h2 className="font-bold text-royal-950">Latest Announcements</h2>
              {announcements.slice(0, 3).map((a) => (
                <div key={a.notification_id} className="p-3.5 rounded-xl bg-ivory border border-slate-200">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-bold text-royal-900">{a.title}</span>
                    <span className="text-slate-500">{new Date(a.created_at).toLocaleTimeString()}</span>
                  </div>
                  <p className="text-sm text-slate-700">{a.message}</p>
                </div>
              ))}
            </div>
          </>
        )}

        {tab === "thankyou" && (
          <div className="space-y-6">
            {/* Thank-You Messages */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-royal-950 font-serif flex items-center gap-2">
                  <HeartHandshake className="w-5 h-5 text-gold-600" />
                  Wedding Thank-You Message
                </h2>
              </div>
              {thankYouMsgs.length === 0 ? (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 text-sm text-slate-600 shadow-sm">
                  No thank-you message has been sent yet. Check back after the celebration!
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4">
                  {thankYouMsgs.map((ty) => (
                    <div
                      key={ty.delivery_id}
                      className="bg-white rounded-2xl border border-gold-400/60 overflow-hidden shadow-sm"
                    >
                      {ty.photo_url && (
                        <img
                          src={getApiUrl(ty.photo_url)}
                          alt={`${ty.bride_name} and ${ty.groom_name}`}
                          className="w-full max-h-72 object-cover"
                        />
                      )}
                      <div className="p-6 space-y-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <div className="text-xs font-bold uppercase tracking-wider text-gold-600">
                              {ty.bride_name} &amp; {ty.groom_name}
                            </div>
                            <h3 className="text-xl font-bold text-royal-950 font-serif">
                              {ty.title}
                            </h3>
                          </div>
                          {ty.status === "READ" ? (
                            <span className="inline-flex items-center gap-1 text-xs px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
                              <CheckCheck className="w-3.5 h-3.5" /> Read
                            </span>
                          ) : (
                            <button
                              type="button"
                              onClick={async () => {
                                await guestApi.markThankYouRead(ty.delivery_id);
                                loadData();
                              }}
                              className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded-lg bg-royal-900 text-white font-semibold"
                            >
                              <Check className="w-3.5 h-3.5" /> Mark as Read
                            </button>
                          )}
                        </div>
                        <p className="text-sm text-slate-800 whitespace-pre-line leading-relaxed">
                          {ty.message}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Winter Experience & Explore Nearby */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-xl font-bold text-royal-950 font-serif flex items-center gap-2">
                    <Snowflake className="w-5 h-5 text-sky-600" />
                    Winter Experience Recommendations
                  </h2>
                  <p className="text-xs text-slate-600 mt-0.5">
                    Optional seasonal places &amp; activities curated by the Organizer for your free time.
                  </p>
                </div>
                <span className="text-[11px] px-3 py-1 rounded-full bg-sky-50 border border-sky-200 text-sky-800 font-semibold">
                  Optional Recommendations
                </span>
              </div>

              {winterTags.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => setSelectedExpTag("ALL")}
                    className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                      selectedExpTag === "ALL"
                        ? "bg-royal-900 text-white border-royal-900"
                        : "bg-ivory text-slate-700 border-slate-200"
                    }`}
                  >
                    All Experiences
                  </button>
                  {winterTags.map((tag) => (
                    <button
                      key={tag}
                      type="button"
                      onClick={() => setSelectedExpTag(tag)}
                      className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                        selectedExpTag === tag
                          ? "bg-royal-900 text-white border-royal-900"
                          : "bg-ivory text-slate-700 border-slate-200"
                      }`}
                    >
                      {tag}
                    </button>
                  ))}
                </div>
              )}

              {winterRecs.filter(
                (r) => selectedExpTag === "ALL" || r.winter_experience_tag === selectedExpTag
              ).length === 0 ? (
                <p className="text-sm text-slate-500">
                  No winter place recommendations match this filter yet.
                </p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {winterRecs
                    .filter(
                      (r) =>
                        selectedExpTag === "ALL" || r.winter_experience_tag === selectedExpTag
                    )
                    .map((r) => (
                      <div
                        key={r.id}
                        className="rounded-2xl border border-slate-200 overflow-hidden bg-ivory/60 flex flex-col justify-between"
                      >
                        <div>
                          {r.photo_url && (
                            <img
                              src={getApiUrl(r.photo_url)}
                              alt={r.place_name}
                              className="w-full h-44 object-cover"
                            />
                          )}
                          <div className="p-4 space-y-2">
                            <div className="flex flex-wrap items-center justify-between gap-1.5">
                              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-white border border-gold-400/50 text-royal-900 font-semibold">
                                {r.category}
                              </span>
                              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-sky-50 border border-sky-200 text-sky-800 font-medium">
                                Recommendation: {r.winter_experience_tag}
                              </span>
                            </div>
                            <h3 className="text-base font-bold text-royal-950 font-serif">
                              {r.place_name}
                            </h3>
                            <p className="text-xs text-slate-700 leading-relaxed">
                              {r.description}
                            </p>
                            <div className="text-xs text-slate-600 space-y-1 pt-1">
                              {r.full_address && (
                                <div className="flex items-start gap-1.5">
                                  <MapPin className="w-3.5 h-3.5 text-royal-900 shrink-0 mt-0.5" />
                                  <span>{r.full_address}</span>
                                </div>
                              )}
                              {(r.distance_from_venue || r.estimated_travel_time) && (
                                <div>
                                  Distance: <strong>{r.distance_from_venue || "—"}</strong> • Travel:{" "}
                                  <strong>{r.estimated_travel_time || "—"}</strong>
                                </div>
                              )}
                              {r.suggested_visiting_time && (
                                <div className="flex items-center gap-1.5">
                                  <Clock className="w-3.5 h-3.5 text-gold-600" />
                                  Suggested Visiting Time:{" "}
                                  <strong>{r.suggested_visiting_time}</strong>
                                </div>
                              )}
                              {r.opening_hours && (
                                <div>
                                  Hours: <strong>{r.opening_hours}</strong>
                                </div>
                              )}
                              {r.transport_info && (
                                <div className="p-2 rounded-lg bg-white border border-slate-200 text-royal-900">
                                  <strong>Optional Transport Info:</strong> {r.transport_info}
                                </div>
                              )}
                              {r.organizer_notes && (
                                <div className="italic text-slate-500">
                                  Organizer Tip: {r.organizer_notes}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>

                        {r.google_maps_url && (
                          <div className="px-4 py-3 bg-white border-t border-slate-200">
                            <a
                              href={r.google_maps_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-royal-900 text-white text-xs font-semibold hover:bg-royal-800"
                            >
                              <Navigation className="w-3.5 h-3.5 text-gold-400" />
                              Open Map Directions
                            </a>
                          </div>
                        )}
                      </div>
                    ))}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "seats" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h2 className="text-lg font-bold text-royal-950">My Individual Seat Assignments</h2>
            <p className="text-sm text-slate-600">
              Table: <strong>{seating.primary_table}</strong> • Total Attendees:{" "}
              <strong>{guest.attendee_count}</strong>
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {seating.assignments.map((a: any) => (
                <div key={a.assignment_id} className="p-4 rounded-xl bg-ivory border border-gold-400/50 flex items-center justify-between">
                  <div>
                    <div className="font-semibold text-royal-950">{a.member_name}</div>
                    <div className="text-xs text-slate-500">{a.table_label}</div>
                  </div>
                  <span className="px-3 py-1 rounded-lg bg-royal-900 text-gold-400 font-mono text-xs font-bold">
                    {a.seat_label}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "announcements" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-royal-950">Event Announcements</h2>
              <select
                value={selectedLang}
                onChange={(e) => setSelectedLang(e.target.value)}
                className="px-3 py-1.5 border border-slate-300 rounded-lg text-xs bg-white"
              >
                <option value="en">Original (English)</option>
                <option value="ta">Show Tamil (தமிழ்)</option>
                <option value="hi">Show Hindi (हिन्दी)</option>
              </select>
            </div>
            {announcements.map((a) => {
              const tr = a.translations?.find((t) => t.target_language === selectedLang);
              return (
                <div key={a.notification_id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-royal-900/10 text-royal-900">
                        {a.category}
                      </span>
                      <span className="font-bold text-royal-950 text-sm">{a.title}</span>
                    </div>
                    {a.status !== "READ" ? (
                      <button
                        onClick={() => markRead(a.notification_id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 hover:bg-slate-200 rounded text-xs"
                      >
                        <Check className="w-3 h-3" />
                        Mark Read
                      </button>
                    ) : (
                      <span className="text-[11px] text-emerald-700 font-semibold">Read</span>
                    )}
                  </div>
                  <p className="text-sm text-slate-800">{a.message}</p>
                  {tr && (
                    <div className="p-2.5 rounded-lg bg-ivory border border-gold-400/40 text-xs text-slate-700">
                      <strong className="uppercase text-royal-900">{tr.target_language}:</strong>{" "}
                      {tr.translated_text}
                    </div>
                  )}
                  {a.voice && (
                    <audio
                      controls
                      src={getApiUrl(`${a.voice.audio_url}?token=${encodeURIComponent(getGuestToken())}`)}
                      className="w-full mt-2"
                    />
                  )}
                </div>
              );
            })}
          </div>
        )}

        {tab === "chat" && (
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden flex flex-col min-h-[480px]">
            <div className="p-4 border-b border-slate-200 bg-ivory flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-royal-950 font-serif">Message Organizer</h2>
                <p className="text-xs text-slate-600">
                  Private text-only chat with the organizer for {event?.name}.
                </p>
              </div>
              <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-royal-900/5 text-royal-900">
                Text Only
              </span>
            </div>

            <div className="flex-1 p-4 space-y-3 overflow-y-auto bg-slate-50/60 max-h-[360px]">
              {chatMessages.length === 0 ? (
                <div className="text-center text-sm text-slate-500 py-10">
                  Need help finding your table or have a question? Send a message below.
                </div>
              ) : (
                chatMessages.map((m) => {
                  const isGuest = m.sender_role === "GUEST";
                  return (
                    <div key={m.id} className={`flex ${isGuest ? "justify-end" : "justify-start"}`}>
                      <div
                        className={`max-w-[78%] rounded-2xl px-4 py-2.5 text-sm shadow-sm ${
                          isGuest
                            ? "bg-royal-900 text-white rounded-br-sm"
                            : "bg-white border border-slate-200 text-slate-800 rounded-bl-sm"
                        }`}
                      >
                        <p className="whitespace-pre-wrap leading-relaxed">{m.message_text}</p>
                        <div
                          className={`mt-1 flex items-center justify-end gap-1 text-[10px] ${
                            isGuest ? "text-slate-300" : "text-slate-400"
                          }`}
                        >
                          <span>{new Date(m.created_at).toLocaleTimeString()}</span>
                          {isGuest && (
                            <span className="inline-flex items-center gap-0.5">
                              {m.status === "READ" ? (
                                <CheckCheck className="w-3 h-3 text-gold-400" />
                              ) : (
                                <Check className="w-3 h-3 text-slate-300" />
                              )}
                              <span>{m.status}</span>
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            <form onSubmit={handleSendChat} className="p-4 border-t border-slate-200 bg-white flex gap-2">
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Type a message to the event organizer..."
                className="flex-1 px-3.5 py-2.5 border border-slate-300 rounded-xl text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sendingChat || !chatInput.trim()}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-royal-900 hover:bg-royal-800 text-white text-sm font-semibold rounded-xl disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
                Send
              </button>
            </form>
          </div>
        )}

        {tab === "voice" && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-royal-950 font-serif">
              Voice Announcements ({voiceItems.length})
            </h2>
            {voiceItems.length === 0 ? (
              <div className="bg-white rounded-2xl border p-6 text-sm text-slate-500">
                No voice announcements yet.
              </div>
            ) : (
              voiceItems.map((v) => (
                <div key={v.notification_id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-royal-950">{v.title}</h3>
                      <div className="text-xs text-slate-500">
                        From: <strong>{v.voice?.organizer_name || "Event Organizer"}</strong> • Duration:{" "}
                        {v.voice?.duration_seconds || 0}s
                      </div>
                    </div>
                    <span className="text-xs text-slate-500">{new Date(v.created_at).toLocaleString()}</span>
                  </div>
                  <audio
                    controls
                    src={getApiUrl(`${v.voice?.audio_url}?token=${encodeURIComponent(getGuestToken())}`)}
                    className="w-full"
                  />
                  {v.voice?.transcript && (
                    <div className="text-sm bg-ivory p-3 rounded-lg border border-slate-200">
                      <div className="text-[11px] font-bold uppercase text-royal-900 mb-1">
                        Transcript ({v.voice?.is_demo_transcript ? "Demo Mode" : "AWS Transcribe"})
                      </div>
                      {v.voice.transcript}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {tab === "schedule" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h2 className="text-lg font-bold text-royal-950">Event Schedule</h2>
            <div className="space-y-3">
              {(event?.schedule || []).map((item: any, idx: number) => (
                <div key={idx} className="p-4 rounded-xl bg-ivory border border-slate-200 flex items-center gap-4">
                  <div className="text-xs font-bold text-royal-900 w-24 shrink-0">{item.time}</div>
                  <div>
                    <div className="font-semibold text-sm text-royal-950">{item.title}</div>
                    <div className="text-xs text-slate-500">{item.location}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "profile" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3 max-w-lg">
            <h2 className="text-lg font-bold text-royal-950">My Guest Profile</h2>
            <div className="text-sm space-y-2">
              <div><span className="text-slate-500">Guest ID:</span> <strong className="font-mono">{guest.id}</strong></div>
              <div><span className="text-slate-500">Name:</span> <strong>{guest.full_name}</strong></div>
              <div><span className="text-slate-500">Mobile:</span> <strong>{guest.mobile_number}</strong></div>
              <div><span className="text-slate-500">Attendees:</span> <strong>{guest.attendee_count}</strong></div>
              <div><span className="text-slate-500">Preferred Language:</span> <strong className="uppercase">{guest.preferred_language}</strong></div>
              <div><span className="text-slate-500">Status:</span> <strong>{guest.status}</strong></div>
            </div>
            <Link to="/" className="inline-block text-xs text-royal-800 hover:underline pt-2">
              Return to ShaadiShield AI Home
            </Link>
          </div>
        )}
      </main>
    </div>
  );
}
