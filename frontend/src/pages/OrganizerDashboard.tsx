import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  CalendarHeart,
  QrCode,
  Users,
  Grid3X3,
  MessageSquareText,
  Inbox,
  Mic,
  CloudRain,
  CheckSquare,
  FileBarChart2,
  Settings,
  LogOut,
  Sparkles,
  Copy,
  Download,
  ExternalLink,
  Plus,
  Search,
  Menu,
  X,
  Pencil,
  HeartHandshake,
  Trash2,
} from "lucide-react";
import { getOrgToken, getWsUrl, orgApi, setOrgToken } from "../services/api";
import {
  AnnouncementItem,
  EventMetrics,
  GuestRecord,
  Organizer,
  TableItem,
  WeddingEvent,
} from "../types";
import {
  CommunicationCenterSection,
  VoiceAnnouncementsSection,
  WeatherAlertsSection,
} from "../components/organizer/OrganizerCommsSections";
import { OrganizerInboxSection } from "../components/organizer/OrganizerInboxSection";
import { OrganizerThankYouWinterSection } from "../components/organizer/OrganizerThankYouWinterSection";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "events", label: "Event Management", icon: CalendarHeart },
  { id: "qr", label: "QR Registration", icon: QrCode },
  { id: "guests", label: "Guest Management", icon: Users },
  { id: "seating", label: "Seat Allocation", icon: Grid3X3 },
  { id: "comms", label: "Communication Center", icon: MessageSquareText },
  { id: "thankyou", label: "Thank You & Guest Appreciation", icon: HeartHandshake },
  { id: "messages", label: "Guest Messages", icon: Inbox },
  { id: "voice", label: "Voice Announcements", icon: Mic },
  { id: "weather", label: "Weather Alerts", icon: CloudRain },
  { id: "attendance", label: "Attendance Management", icon: CheckSquare },
  { id: "reports", label: "Reports", icon: FileBarChart2 },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function OrganizerDashboard() {
  const navigate = useNavigate();
  const [section, setSection] = useState("overview");
  const [mobileOpen, setMobileOpen] = useState(false);

  const [organizer, setOrganizer] = useState<Organizer | null>(null);
  const [events, setEvents] = useState<WeddingEvent[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string>("");
  const [metrics, setMetrics] = useState<EventMetrics | null>(null);
  const [guests, setGuests] = useState<GuestRecord[]>([]);
  const [tables, setTables] = useState<TableItem[]>([]);
  const [announcements, setAnnouncements] = useState<AnnouncementItem[]>([]);
  const [attendanceData, setAttendanceData] = useState<any>(null);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [qrImageUrl, setQrImageUrl] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [guestStatusFilter, setGuestStatusFilter] = useState("ALL");
  const [editingGuest, setEditingGuest] = useState<GuestRecord | null>(null);
  const [guestEditForm, setGuestEditForm] = useState({
    full_name: "",
    mobile_number: "",
    family_details: "",
    preferred_language: "en",
  });
  const [toast, setToast] = useState("");
  const [inboxUnread, setInboxUnread] = useState(0);

  // Event creation & wedding info edit state
  const [showNewEvent, setShowNewEvent] = useState(false);
  const [editingWedding, setEditingWedding] = useState(false);
  const [weddingEditForm, setWeddingEditForm] = useState({
    bride_name: "",
    groom_name: "",
    bride_father_name: "",
    bride_mother_name: "",
    groom_father_name: "",
    groom_mother_name: "",
    primary_wedding_person: "BRIDE" as "BRIDE" | "GROOM",
  });
  const [eventForm, setEventForm] = useState({
    name: "",
    bride_name: "",
    groom_name: "",
    bride_father_name: "",
    bride_mother_name: "",
    groom_father_name: "",
    groom_mother_name: "",
    primary_wedding_person: "BRIDE" as "BRIDE" | "GROOM",
    event_date: "2027-01-20",
    event_time: "09:30 AM",
    venue_name: "",
    venue_address: "",
    num_tables: 10,
    seats_per_table: 10,
    description: "",
  });

  const activeEvent = events.find((e) => e.id === selectedEventId) || events[0] || null;

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3000);
  };

  const loadBootstrap = useCallback(async () => {
    try {
      const [me, evRes] = await Promise.all([orgApi.me(), orgApi.listEvents()]);
      setOrganizer(me);
      const list = evRes.events || [];
      setEvents(list);
      if (list.length > 0 && !selectedEventId) {
        setSelectedEventId(list[0].id);
      }
    } catch {
      setOrgToken("");
      navigate("/organizer/login");
    }
  }, [navigate, selectedEventId]);

  const loadEventData = useCallback(async (evtId: string) => {
    if (!evtId) return;
    try {
      const [sum, gRes, sRes, aRes, attRes, logRes, inboxRes] = await Promise.all([
        orgApi.eventSummary(evtId),
        orgApi.listGuests(evtId),
        orgApi.seatingMap(evtId),
        orgApi.listAnnouncements(evtId),
        orgApi.attendance(evtId),
        orgApi.auditLogs(evtId),
        orgApi.listInbox(evtId),
      ]);
      setMetrics(sum.metrics);
      setEvents((prev) => prev.map((e) => (e.id === evtId ? sum.event : e)));
      setGuests(gRes.guests || []);
      setTables(sRes.tables || []);
      setAnnouncements(aRes.announcements || []);
      setAttendanceData(attRes);
      setAuditLogs(logRes.logs || []);
      setInboxUnread(inboxRes.total_unread || 0);
      const blob = await orgApi.fetchQrBlob(evtId);
      setQrImageUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return URL.createObjectURL(blob);
      });
    } catch (err: any) {
      showToast(err.message);
    }
  }, []);

  useEffect(() => {
    loadBootstrap();
  }, [loadBootstrap]);

  useEffect(() => {
    if (selectedEventId) {
      loadEventData(selectedEventId);
    }
  }, [selectedEventId, loadEventData]);

  // Real-time WebSocket listener for new private Guest messages (with polling fallback)
  useEffect(() => {
    const token = getOrgToken();
    if (!selectedEventId || !token) return;
    const wsUrl = getWsUrl(`/ws/events/${selectedEventId}?token=${encodeURIComponent(token)}`);
    if (!wsUrl) {
      const timer = window.setInterval(() => {
        orgApi
          .listInbox(selectedEventId)
          .then((res) => setInboxUnread(res.total_unread || 0))
          .catch(() => {});
      }, 10000);
      return () => clearInterval(timer);
    }
    const ws = new WebSocket(wsUrl);
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === "PRIVATE_MESSAGE") {
          setInboxUnread((c) => c + 1);
          showToast(`New message from ${msg.guest_name}: "${msg.message?.message_text?.slice(0, 45)}..."`);
        }
      } catch {
        // ignore
      }
    };
    return () => ws.close();
  }, [selectedEventId]);

  async function handleLogout() {
    try {
      await orgApi.logout();
    } catch {
      // ignore if token already expired
    }
    setOrgToken("");
    navigate("/organizer/login");
  }

  async function handleCreateEvent(e: React.FormEvent) {
    e.preventDefault();
    try {
      const created = await orgApi.createEvent({
        ...eventForm,
        num_tables: Number(eventForm.num_tables),
        seats_per_table: Number(eventForm.seats_per_table),
      });
      setEvents((prev) => [...prev, created]);
      setSelectedEventId(created.id);
      setShowNewEvent(false);
      setEventForm({
        name: "",
        bride_name: "",
        groom_name: "",
        bride_father_name: "",
        bride_mother_name: "",
        groom_father_name: "",
        groom_mother_name: "",
        primary_wedding_person: "BRIDE",
        event_date: "2027-01-20",
        event_time: "09:30 AM",
        venue_name: "",
        venue_address: "",
        num_tables: 10,
        seats_per_table: 10,
        description: "",
      });
      showToast(`Event ${created.id} created with ${created.total_capacity} seats!`);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  function startEditWedding(evt: WeddingEvent) {
    setWeddingEditForm({
      bride_name: evt.bride_name,
      groom_name: evt.groom_name,
      bride_father_name: evt.bride_father_name || "",
      bride_mother_name: evt.bride_mother_name || "",
      groom_father_name: evt.groom_father_name || "",
      groom_mother_name: evt.groom_mother_name || "",
      primary_wedding_person: evt.primary_wedding_person || "BRIDE",
    });
    setEditingWedding(true);
  }

  async function handleSaveWeddingEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!activeEvent) return;
    try {
      await orgApi.updateEvent(activeEvent.id, weddingEditForm);
      setEditingWedding(false);
      loadEventData(activeEvent.id);
      showToast("Wedding information updated!");
    } catch (err: any) {
      showToast(err.message);
    }
  }

  async function handleCheckIn(guestId: string) {
    if (!activeEvent) return;
    try {
      await orgApi.checkIn(activeEvent.id, guestId);
      showToast("Guest checked in successfully!");
      loadEventData(activeEvent.id);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  async function handleCancelGuest(guestId: string) {
    if (!activeEvent) return;
    try {
      const res = await orgApi.cancelGuest(activeEvent.id, guestId);
      showToast(`Registration cancelled. Released ${res.released_seats} seat(s).`);
      loadEventData(activeEvent.id);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  function startEditGuest(g: GuestRecord) {
    setEditingGuest(g);
    setGuestEditForm({
      full_name: g.full_name,
      mobile_number: g.mobile_number,
      family_details: g.family_details || "",
      preferred_language: g.preferred_language || "en",
    });
  }

  async function handleSaveGuestEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!activeEvent || !editingGuest) return;
    try {
      await orgApi.updateGuest(activeEvent.id, editingGuest.id, guestEditForm);
      setEditingGuest(null);
      showToast("Guest details updated.");
      loadEventData(activeEvent.id);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  async function handleDeleteGuest(g: GuestRecord) {
    if (!activeEvent) return;
    if (!window.confirm(`Delete guest "${g.full_name}"? Any assigned seats will be released.`)) {
      return;
    }
    try {
      const res = await orgApi.deleteGuest(activeEvent.id, g.id);
      showToast(`Guest deleted. Released ${res.released_seats} seat(s).`);
      loadEventData(activeEvent.id);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  function downloadCsv(filename: string, header: string, rows: string[]) {
    const blob = new Blob([header + rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function exportGuestsCsv() {
    const header = "Guest ID,Name,Mobile,Attendees,Table,Seats,Status\n";
    const rows = guests.map(
      (g) =>
        `${g.id},"${g.full_name}",${g.mobile_number},${g.attendee_count},"${g.seating.primary_table}","${g.seating.seat_labels.join(" ")}",${g.status}`
    );
    downloadCsv(`shaadishield-${activeEvent?.id || "event"}-guests.csv`, header, rows);
  }

  function exportAttendanceCsv() {
    const header = "Guest ID,Name,Mobile,Table,Attendee Count,Checked In,Checked-In At\n";
    const rows = (attendanceData?.guests || []).map(
      (g: any) =>
        `${g.guest_id},"${g.full_name}",${g.mobile_number},"${g.primary_table}",${g.attendee_count},${g.checked_in ? "YES" : "NO"},"${g.checked_in_at || ""}"`
    );
    downloadCsv(`shaadishield-${activeEvent?.id || "event"}-attendance.csv`, header, rows);
  }

  function exportSeatingCsv() {
    const header = "Table,Seat,Status,Guest Name\n";
    const rows: string[] = [];
    tables.forEach((t) => {
      t.seats.forEach((s: any) => {
        rows.push(`"${t.table_label}",S${s.seat_number},${s.status},"${s.guest_name || ""}"`);
      });
    });
    downloadCsv(`shaadishield-${activeEvent?.id || "event"}-seating.csv`, header, rows);
  }

  function exportAnnouncementsCsv() {
    const header = "ID,Title,Category,Status,Total Recipients,Delivered,Read,Queued,Created At\n";
    const rows = announcements.map(
      (a) =>
        `${a.id},"${a.title}",${a.category},${a.delivery_status},${a.stats.total},${a.stats.delivered},${a.stats.read},${a.stats.queued},${a.created_at}`
    );
    downloadCsv(`shaadishield-${activeEvent?.id || "event"}-announcements.csv`, header, rows);
  }

  function exportEngagementCsv() {
    const header = "Metric,Value\n";
    const rows = metrics
      ? [
          `Total Invitations,${metrics.total_invitations}`,
          `Pending Invitations,${metrics.pending_invitations ?? 0}`,
          `Confirmed Registrations,${metrics.confirmed_registrations}`,
          `Registered Attendees,${metrics.total_registered_attendees}`,
          `Checked-In Attendees,${metrics.total_checked_in_attendees}`,
          `Allocated Seats,${metrics.allocated_seats}`,
          `Available Seats,${metrics.available_seats}`,
          `Hall Occupancy %,${metrics.occupancy_pct}`,
          `Total Announcements,${metrics.total_announcements}`,
          `Unread Guest Conversations,${inboxUnread}`,
        ]
      : [];
    downloadCsv(`shaadishield-${activeEvent?.id || "event"}-engagement.csv`, header, rows);
  }

  async function handleDeleteEvent(eventId: string, eventName: string) {
    if (!window.confirm(`Delete "${eventName}" (${eventId})? This will remove all associated guests, seats, and announcements for this event.`)) {
      return;
    }
    try {
      await orgApi.deleteEvent(eventId);
      const remaining = events.filter((ev) => ev.id !== eventId);
      setEvents(remaining);
      if (selectedEventId === eventId) {
        setSelectedEventId(remaining[0]?.id || "");
      }
      showToast(`Event ${eventId} deleted.`);
    } catch (err: any) {
      showToast(err.message);
    }
  }

  const filteredGuests = guests.filter(
    (g) =>
      (guestStatusFilter === "ALL" || g.status === guestStatusFilter) &&
      (g.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        g.mobile_number.includes(searchQuery))
  );

  return (
    <div className="min-h-screen flex bg-ivory">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-royal-950 text-white transform transition-transform lg:static lg:translate-x-0 flex flex-col ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="p-5 border-b border-royal-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gold-500/20 border border-gold-400/50 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-gold-400" />
            </div>
            <div>
              <div className="font-bold text-sm tracking-tight">ShaadiShield AI</div>
              <div className="text-[10px] text-gold-400">Organizer Portal</div>
            </div>
          </div>
          <button onClick={() => setMobileOpen(false)} className="lg:hidden text-slate-300">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = section === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setSection(item.id);
                  setMobileOpen(false);
                }}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition ${
                  active
                    ? "bg-gold-500 text-royal-950 font-semibold"
                    : "text-slate-300 hover:bg-royal-800 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="flex-1 text-left">{item.label}</span>
                {item.id === "messages" && inboxUnread > 0 && (
                  <span className="px-1.5 py-0.5 rounded-full bg-red-600 text-white text-[10px] font-bold">
                    {inboxUnread}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-royal-800 space-y-2">
          <div className="text-xs text-slate-300 truncate">{organizer?.full_name}</div>
          <button
            onClick={handleLogout}
            className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-royal-800 hover:bg-royal-700 text-xs font-semibold text-white"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 border rounded-lg"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-base sm:text-lg font-bold text-royal-950">
              {NAV_ITEMS.find((n) => n.id === section)?.label}
            </h1>
          </div>

          <div className="flex items-center gap-2">
            {events.length > 0 && (
              <select
                value={selectedEventId}
                onChange={(e) => setSelectedEventId(e.target.value)}
                className="px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-royal-900 bg-ivory"
              >
                {events.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id} — {e.name}
                  </option>
                ))}
              </select>
            )}
          </div>
        </header>

        {toast && (
          <div className="fixed bottom-5 right-5 z-50 bg-royal-900 text-white px-4 py-3 rounded-xl shadow-lg text-sm border border-gold-400/50">
            {toast}
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto space-y-6">
          {/* 1. OVERVIEW */}
          {section === "overview" && activeEvent && metrics && (
            <>
              <div className="bg-royal-900 text-white rounded-2xl p-6 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-sm">
                <div>
                  <span className="text-xs font-semibold text-gold-400 uppercase tracking-wide">
                    {activeEvent.id} {activeEvent.is_demo ? "• DEMO EVENT" : ""}
                  </span>
                  <h2 className="text-2xl font-bold mt-1">{activeEvent.name}</h2>
                  <p className="text-sm text-slate-300 mt-1">
                    {activeEvent.event_date} • {activeEvent.event_time} • {activeEvent.venue_name}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => setSection("qr")}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-gold-500 text-royal-950 rounded-lg text-xs font-bold"
                  >
                    <QrCode className="w-4 h-4" />
                    Show Event QR
                  </button>
                  <button
                    onClick={() => setSection("comms")}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-royal-800 hover:bg-royal-700 text-white rounded-lg text-xs font-semibold border border-royal-700"
                  >
                    <MessageSquareText className="w-4 h-4" />
                    Broadcast Message
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
                {[
                  { label: "Total Invitations", val: metrics.total_invitations },
                  { label: "Pending Guests", val: metrics.pending_invitations ?? 0 },
                  { label: "Confirmed Guests", val: metrics.confirmed_registrations },
                  { label: "Registered Attendees", val: metrics.total_registered_attendees },
                  { label: "Checked-In Guests", val: metrics.total_checked_in_attendees },
                  { label: "Allocated Seats", val: metrics.allocated_seats },
                  { label: "Available Seats", val: metrics.available_seats },
                  { label: "Hall Occupancy", val: `${metrics.occupancy_pct}%` },
                  { label: "Announcements Sent", val: metrics.total_announcements },
                  { label: "Unread Guest Chats", val: inboxUnread },
                ].map((card) => (
                  <div key={card.label} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
                    <div className="text-xs font-medium text-slate-500">{card.label}</div>
                    <div className="text-2xl font-bold text-royal-950 mt-1">{card.val}</div>
                  </div>
                ))}
              </div>

              {/* Live Analytics, Weather & Recent Activity */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                  <div className="text-sm font-bold text-royal-950">Seating &amp; Arrival Analytics</div>
                  <div className="space-y-2 text-xs">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-slate-600">Seat Occupancy</span>
                        <span className="font-bold text-royal-950">{metrics.allocated_seats}/{metrics.total_capacity} ({metrics.occupancy_pct}%)</span>
                      </div>
                      <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-royal-900 rounded-full" style={{ width: `${Math.min(100, metrics.occupancy_pct)}%` }} />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-slate-600">Guest Arrival Rate</span>
                        <span className="font-bold text-emerald-700">
                          {metrics.total_checked_in_attendees}/{metrics.total_registered_attendees}
                        </span>
                      </div>
                      <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-emerald-600 rounded-full"
                          style={{
                            width: `${Math.min(
                              100,
                              metrics.total_registered_attendees > 0
                                ? Math.round((metrics.total_checked_in_attendees / metrics.total_registered_attendees) * 100)
                                : 0
                            )}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold text-royal-950">Winter Weather Advisory</span>
                    <button
                      type="button"
                      onClick={() => setSection("weather")}
                      className="text-xs font-semibold text-royal-800 hover:underline"
                    >
                      Manage
                    </button>
                  </div>
                  <div className="p-3 rounded-xl bg-sky-50/70 border border-sky-200 text-xs space-y-1">
                    <div>
                      Condition: <strong className="text-royal-950">{activeEvent.weather_status}</strong>
                      {activeEvent.weather_temp_c !== null && ` (${activeEvent.weather_temp_c}°C)`}
                    </div>
                    <div className="text-slate-600">Source: {activeEvent.weather_source}</div>
                  </div>
                  <div className="text-xs text-slate-600">
                    Guest Communications: <strong>{announcements.length}</strong> broadcast(s), <strong>{inboxUnread}</strong> unread chat(s).
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
                  <div className="text-sm font-bold text-royal-950">Recent Activity</div>
                  {auditLogs.slice(0, 3).length === 0 ? (
                    <p className="text-xs text-slate-500">No recent activity logged.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {auditLogs.slice(0, 3).map((l) => (
                        <div key={l.id} className="text-xs p-2 rounded bg-ivory border border-slate-200">
                          <strong className="text-royal-900">{l.action}</strong>: {l.details}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {/* THANK YOU & WINTER EXPERIENCE RECOMMENDATIONS */}
          {section === "thankyou" && activeEvent && (
            <OrganizerThankYouWinterSection event={activeEvent} guests={guests} />
          )}

          {/* 2. EVENT MANAGEMENT */}
          {section === "events" && (
            <div className="space-y-5">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-royal-950">Your Wedding Events ({events.length})</h2>
                <button
                  onClick={() => setShowNewEvent((s) => !s)}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-royal-900 text-white text-sm font-semibold rounded-lg"
                >
                  <Plus className="w-4 h-4" />
                  {showNewEvent ? "Cancel" : "Create Wedding Event"}
                </button>
              </div>

              {showNewEvent && (
                <form
                  onSubmit={handleCreateEvent}
                  className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5"
                >
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div className="md:col-span-3">
                      <h3 className="text-base font-bold text-royal-950 font-serif">Event Details</h3>
                    </div>
                    <input required placeholder="Event Name (e.g., Saran & Priya Wedding)" value={eventForm.name} onChange={(e) => setEventForm({ ...eventForm, name: e.target.value })} className="md:col-span-3 px-3 py-2 border rounded-lg text-sm" />
                    <input required type="date" value={eventForm.event_date} onChange={(e) => setEventForm({ ...eventForm, event_date: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input required placeholder="Event Time (e.g. 09:30 AM)" value={eventForm.event_time} onChange={(e) => setEventForm({ ...eventForm, event_time: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input required placeholder="Venue Name" value={eventForm.venue_name} onChange={(e) => setEventForm({ ...eventForm, venue_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input required placeholder="Venue Address" value={eventForm.venue_address} onChange={(e) => setEventForm({ ...eventForm, venue_address: e.target.value })} className="md:col-span-3 px-3 py-2 border rounded-lg text-sm" />
                    <input required type="number" min={1} max={200} placeholder="Number of Tables" value={eventForm.num_tables} onChange={(e) => setEventForm({ ...eventForm, num_tables: Number(e.target.value) })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input required type="number" min={1} max={50} placeholder="Seats per Table" value={eventForm.seats_per_table} onChange={(e) => setEventForm({ ...eventForm, seats_per_table: Number(e.target.value) })} className="px-3 py-2 border rounded-lg text-sm" />
                    <div className="flex items-center text-xs font-semibold text-royal-900">
                      Total Capacity: {eventForm.num_tables * eventForm.seats_per_table} seats
                    </div>
                  </div>

                  {/* WEDDING INFORMATION SECTION */}
                  <div className="p-4 rounded-xl bg-ivory border border-gold-400/50 space-y-3">
                    <h3 className="text-base font-bold text-royal-950 font-serif uppercase tracking-wide">
                      WEDDING INFORMATION
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      <input required placeholder="Bride Name *" value={eventForm.bride_name} onChange={(e) => setEventForm({ ...eventForm, bride_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                      <input required placeholder="Groom Name *" value={eventForm.groom_name} onChange={(e) => setEventForm({ ...eventForm, groom_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                      <input placeholder="Bride's Father Name (optional)" value={eventForm.bride_father_name} onChange={(e) => setEventForm({ ...eventForm, bride_father_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                      <input placeholder="Bride's Mother Name (optional)" value={eventForm.bride_mother_name} onChange={(e) => setEventForm({ ...eventForm, bride_mother_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                      <input placeholder="Groom's Father Name (optional)" value={eventForm.groom_father_name} onChange={(e) => setEventForm({ ...eventForm, groom_father_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                      <input placeholder="Groom's Mother Name (optional)" value={eventForm.groom_mother_name} onChange={(e) => setEventForm({ ...eventForm, groom_mother_name: e.target.value })} className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white" />
                    </div>
                    <div className="pt-1">
                      <label className="block text-xs font-semibold text-royal-900 mb-1.5">
                        Whose wedding is this? (Primary Selection)
                      </label>
                      <div className="flex flex-wrap gap-3">
                        <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border bg-white text-sm cursor-pointer">
                          <input
                            type="radio"
                            name="primary_wedding_person"
                            checked={eventForm.primary_wedding_person === "BRIDE"}
                            onChange={() => setEventForm({ ...eventForm, primary_wedding_person: "BRIDE" })}
                          />
                          <span>Bride: <strong>{eventForm.bride_name || "Bride"}</strong></span>
                        </label>
                        <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border bg-white text-sm cursor-pointer">
                          <input
                            type="radio"
                            name="primary_wedding_person"
                            checked={eventForm.primary_wedding_person === "GROOM"}
                            onChange={() => setEventForm({ ...eventForm, primary_wedding_person: "GROOM" })}
                          />
                          <span>Groom: <strong>{eventForm.groom_name || "Groom"}</strong></span>
                        </label>
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-end">
                    <button type="submit" className="px-5 py-2.5 bg-royal-900 text-white text-sm font-semibold rounded-xl">
                      Create Event &amp; Generate QR
                    </button>
                  </div>
                </form>
              )}

              {editingWedding && activeEvent && (
                <form
                  onSubmit={handleSaveWeddingEdit}
                  className="bg-white rounded-2xl border border-gold-400 p-6 shadow-sm space-y-4"
                >
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-bold text-royal-950 font-serif">
                      Edit Wedding Information — {activeEvent.id}
                    </h3>
                    <button type="button" onClick={() => setEditingWedding(false)} className="text-xs text-slate-500 hover:text-red-600">
                      Cancel
                    </button>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <input required placeholder="Bride Name *" value={weddingEditForm.bride_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, bride_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input required placeholder="Groom Name *" value={weddingEditForm.groom_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, groom_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input placeholder="Bride's Father Name (optional)" value={weddingEditForm.bride_father_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, bride_father_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input placeholder="Bride's Mother Name (optional)" value={weddingEditForm.bride_mother_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, bride_mother_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input placeholder="Groom's Father Name (optional)" value={weddingEditForm.groom_father_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, groom_father_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                    <input placeholder="Groom's Mother Name (optional)" value={weddingEditForm.groom_mother_name} onChange={(e) => setWeddingEditForm({ ...weddingEditForm, groom_mother_name: e.target.value })} className="px-3 py-2 border rounded-lg text-sm" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-royal-900 mb-1.5">
                      Whose wedding is this?
                    </label>
                    <div className="flex flex-wrap gap-3">
                      <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border text-sm cursor-pointer">
                        <input
                          type="radio"
                          checked={weddingEditForm.primary_wedding_person === "BRIDE"}
                          onChange={() => setWeddingEditForm({ ...weddingEditForm, primary_wedding_person: "BRIDE" })}
                        />
                        Bride ({weddingEditForm.bride_name})
                      </label>
                      <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border text-sm cursor-pointer">
                        <input
                          type="radio"
                          checked={weddingEditForm.primary_wedding_person === "GROOM"}
                          onChange={() => setWeddingEditForm({ ...weddingEditForm, primary_wedding_person: "GROOM" })}
                        />
                        Groom ({weddingEditForm.groom_name})
                      </label>
                    </div>
                  </div>
                  <div className="flex justify-end">
                    <button type="submit" className="px-5 py-2 bg-royal-900 text-white text-sm font-semibold rounded-xl">
                      Save Wedding Details
                    </button>
                  </div>
                </form>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {events.map((e) => (
                  <div
                    key={e.id}
                    onClick={() => setSelectedEventId(e.id)}
                    className={`bg-white rounded-2xl border p-5 shadow-sm cursor-pointer transition ${
                      selectedEventId === e.id ? "border-gold-500 ring-1 ring-gold-400" : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-royal-900">{e.id}</span>
                      <span className="text-xs text-slate-500">{e.total_capacity} seats</span>
                    </div>
                    <h3 className="font-bold text-royal-950 mt-1">{e.name}</h3>
                    <p className="text-xs text-slate-600 mt-1">
                      {e.bride_name} &amp; {e.groom_name} (Primary: {e.primary_wedding_person === "GROOM" ? e.groom_name : e.bride_name})
                    </p>
                    <p className="text-xs text-slate-500 mt-1">{e.event_date} • {e.event_time} • {e.venue_name}</p>
                    <div className="mt-3 flex items-center gap-4">
                      <button
                        type="button"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          setSelectedEventId(e.id);
                          startEditWedding(e);
                        }}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-royal-800 hover:underline"
                      >
                        <Pencil className="w-3 h-3" />
                        Edit Wedding Info
                      </button>
                      <button
                        type="button"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          handleDeleteEvent(e.id, e.name);
                        }}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-rose-700 hover:underline"
                      >
                        <Trash2 className="w-3 h-3" />
                        Delete Event
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 3. SINGLE EVENT QR REGISTRATION */}
          {section === "qr" && activeEvent && (
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
              <div className="text-center space-y-3">
                {qrImageUrl ? (
                  <img
                    src={qrImageUrl}
                    alt="Event QR Code"
                    className="w-64 h-64 mx-auto rounded-2xl border-4 border-royal-900 p-2 bg-white shadow"
                  />
                ) : (
                  <div className="w-64 h-64 mx-auto bg-slate-100 rounded-2xl flex items-center justify-center text-sm text-slate-500">
                    Generating QR...
                  </div>
                )}
                <div className="text-xs text-slate-500">
                  Single Unique Event QR — Zero Guest PII inside QR payload.
                </div>
              </div>
              <div className="space-y-4">
                <h2 className="text-xl font-bold text-royal-950">One QR Code for the Entire Wedding</h2>
                <p className="text-sm text-slate-600">
                  Share this single QR code on invitations, entrance boards, or WhatsApp. Every Guest who scans it registers their group and automatically receives individual consecutive seats.
                </p>
                <div className="p-3 bg-ivory rounded-lg border border-slate-200 font-mono text-xs break-all text-royal-900">
                  {activeEvent.registration_url}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(activeEvent.registration_url);
                      showToast("Registration URL copied!");
                    }}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-royal-900 text-white text-xs font-semibold rounded-lg"
                  >
                    <Copy className="w-4 h-4" />
                    Copy URL
                  </button>
                  {qrImageUrl && (
                    <a
                      href={qrImageUrl}
                      download={`shaadishield-${activeEvent.id}-qr.png`}
                      className="inline-flex items-center gap-1.5 px-4 py-2 border border-slate-300 text-slate-800 text-xs font-semibold rounded-lg hover:bg-slate-50"
                    >
                      <Download className="w-4 h-4" />
                      Download QR
                    </a>
                  )}
                  <a
                    href={`/register/${activeEvent.id}?token=${activeEvent.qr_token}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-gold-500 text-royal-950 text-xs font-bold rounded-lg"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Preview Registration Page
                  </a>
                </div>
              </div>
            </div>
          )}

          {/* 4. GUEST MANAGEMENT */}
          {section === "guests" && activeEvent && (
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-bold text-royal-950">Registered Guests ({filteredGuests.length})</h2>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={guestStatusFilter}
                    onChange={(e) => setGuestStatusFilter(e.target.value)}
                    className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                  >
                    <option value="ALL">All Statuses</option>
                    <option value="CONFIRMED">Confirmed</option>
                    <option value="CHECKED_IN">Checked In</option>
                    <option value="CANCELLED">Cancelled</option>
                  </select>
                  <div className="relative">
                    <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      placeholder="Search name or mobile..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                    />
                  </div>
                </div>
              </div>

              {editingGuest && (
                <form onSubmit={handleSaveGuestEdit} className="p-4 rounded-xl bg-ivory border border-gold-400/60 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold text-royal-950">Edit Guest — {editingGuest.full_name}</span>
                    <button type="button" onClick={() => setEditingGuest(null)} className="text-xs text-slate-500">Cancel</button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-4 gap-2.5">
                    <input required value={guestEditForm.full_name} onChange={(e) => setGuestEditForm({ ...guestEditForm, full_name: e.target.value })} placeholder="Full Name" className="px-3 py-2 border rounded-lg text-sm bg-white" />
                    <input required value={guestEditForm.mobile_number} onChange={(e) => setGuestEditForm({ ...guestEditForm, mobile_number: e.target.value })} placeholder="Mobile" className="px-3 py-2 border rounded-lg text-sm bg-white" />
                    <input value={guestEditForm.family_details} onChange={(e) => setGuestEditForm({ ...guestEditForm, family_details: e.target.value })} placeholder="Family details" className="px-3 py-2 border rounded-lg text-sm bg-white" />
                    <select value={guestEditForm.preferred_language} onChange={(e) => setGuestEditForm({ ...guestEditForm, preferred_language: e.target.value })} className="px-3 py-2 border rounded-lg text-sm bg-white">
                      <option value="en">English</option>
                      <option value="ta">Tamil</option>
                      <option value="hi">Hindi</option>
                    </select>
                  </div>
                  <button type="submit" className="px-4 py-1.5 bg-royal-900 text-white text-xs font-semibold rounded-lg">
                    Save Guest Changes
                  </button>
                </form>
              )}
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
                    <tr>
                      <th className="py-2.5 px-3">Guest</th>
                      <th className="py-2.5 px-3">Mobile</th>
                      <th className="py-2.5 px-3">Count</th>
                      <th className="py-2.5 px-3">Table &amp; Seats</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredGuests.map((g) => (
                      <tr key={g.id} className="hover:bg-slate-50">
                        <td className="py-3 px-3 font-medium text-royal-950">{g.full_name}</td>
                        <td className="py-3 px-3 text-slate-600">{g.mobile_number}</td>
                        <td className="py-3 px-3 font-semibold">{g.attendee_count}</td>
                        <td className="py-3 px-3 text-xs">
                          <strong>{g.seating.primary_table}</strong>
                          <div className="text-slate-500">{g.seating.seat_labels.join(", ")}</div>
                        </td>
                        <td className="py-3 px-3">
                          <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                            g.status === "CHECKED_IN"
                              ? "bg-emerald-100 text-emerald-800"
                              : g.status === "CANCELLED"
                              ? "bg-red-100 text-red-700"
                              : "bg-blue-100 text-blue-800"
                          }`}>
                            {g.status}
                          </span>
                        </td>
                        <td className="py-3 px-3 text-right space-x-1 whitespace-nowrap">
                          {g.status === "CONFIRMED" && (
                            <button
                              onClick={() => handleCheckIn(g.id)}
                              className="px-2.5 py-1 bg-emerald-600 text-white text-xs rounded"
                            >
                              Check In
                            </button>
                          )}
                          <button
                            onClick={() => startEditGuest(g)}
                            className="px-2.5 py-1 bg-slate-100 text-slate-800 border border-slate-300 text-xs rounded"
                          >
                            Edit
                          </button>
                          {g.status !== "CANCELLED" && (
                            <button
                              onClick={() => handleCancelGuest(g.id)}
                              className="px-2.5 py-1 bg-amber-50 text-amber-800 border border-amber-200 text-xs rounded"
                            >
                              Cancel
                            </button>
                          )}
                          <button
                            onClick={() => handleDeleteGuest(g)}
                            className="px-2.5 py-1 bg-red-50 text-red-700 border border-red-200 text-xs rounded"
                          >
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 5. VISUAL SEAT ALLOCATION */}
          {section === "seating" && activeEvent && (
            <div className="space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-bold text-royal-950">Visual Hall Seating Map</h2>
                <div className="flex items-center gap-4 text-xs">
                  <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-slate-100 border border-slate-300" /> Available</span>
                  <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-amber-400" /> Reserved</span>
                  <span className="inline-flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-emerald-500" /> Occupied</span>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {tables.map((tbl) => (
                  <div key={tbl.id} className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="font-bold text-royal-950">{tbl.table_label}</h3>
                      <span className="text-xs font-semibold text-slate-600">
                        {tbl.allocated}/{tbl.capacity} ({tbl.occupancy_pct}%)
                      </span>
                    </div>
                    <div className="grid grid-cols-5 gap-1.5">
                      {tbl.seats.map((s) => (
                        <div
                          key={s.id}
                          title={s.member_name ? `${s.seat_label}: ${s.member_name}` : `${s.seat_label}: Available`}
                          className={`p-1.5 rounded-lg text-center text-[10px] font-bold border ${
                            s.status === "OCCUPIED"
                              ? "bg-emerald-500 text-white border-emerald-600"
                              : s.status === "RESERVED"
                              ? "bg-amber-400 text-royal-950 border-amber-500"
                              : "bg-slate-50 text-slate-600 border-slate-200"
                          }`}
                        >
                          S{s.seat_number}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 6. COMMUNICATION CENTER */}
          {section === "comms" && activeEvent && (
            <CommunicationCenterSection
              event={activeEvent}
              announcements={announcements}
              guests={guests}
              onRefresh={() => loadEventData(activeEvent.id)}
            />
          )}

          {/* 6B. GUEST MESSAGES INBOX */}
          {section === "messages" && activeEvent && (
            <OrganizerInboxSection
              event={activeEvent}
              onUnreadChange={setInboxUnread}
            />
          )}

          {/* 7. VOICE ANNOUNCEMENTS */}
          {section === "voice" && activeEvent && (
            <VoiceAnnouncementsSection
              event={activeEvent}
              announcements={announcements}
              onRefresh={() => loadEventData(activeEvent.id)}
            />
          )}

          {/* 8. WEATHER ALERTS */}
          {section === "weather" && activeEvent && (
            <WeatherAlertsSection
              event={activeEvent}
              onRefresh={() => loadEventData(activeEvent.id)}
            />
          )}

          {/* 9. ATTENDANCE */}
          {section === "attendance" && attendanceData && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-white rounded-xl border p-4"><div className="text-xs text-slate-500">Invited</div><div className="text-2xl font-bold">{attendanceData.stats.invited}</div></div>
                <div className="bg-white rounded-xl border p-4"><div className="text-xs text-slate-500">Confirmed Waiting</div><div className="text-2xl font-bold">{attendanceData.stats.confirmed_waiting}</div></div>
                <div className="bg-white rounded-xl border p-4"><div className="text-xs text-slate-500">Checked-In Groups</div><div className="text-2xl font-bold text-emerald-700">{attendanceData.stats.checked_in_groups}</div></div>
                <div className="bg-white rounded-xl border p-4"><div className="text-xs text-slate-500">Checked-In Attendees</div><div className="text-2xl font-bold text-emerald-700">{attendanceData.stats.checked_in_attendees}</div></div>
              </div>
              <div className="bg-white rounded-2xl border p-5 shadow-sm overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
                    <tr>
                      <th className="py-2.5 px-3">Guest</th>
                      <th className="py-2.5 px-3">Mobile</th>
                      <th className="py-2.5 px-3">Table</th>
                      <th className="py-2.5 px-3">Count</th>
                      <th className="py-2.5 px-3 text-right">Check-In</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {attendanceData.guests.map((g: any) => (
                      <tr key={g.guest_id}>
                        <td className="py-2.5 px-3 font-medium">{g.full_name}</td>
                        <td className="py-2.5 px-3 text-slate-600">{g.mobile_number}</td>
                        <td className="py-2.5 px-3 text-xs">{g.primary_table}</td>
                        <td className="py-2.5 px-3 font-semibold">{g.attendee_count}</td>
                        <td className="py-2.5 px-3 text-right">
                          {g.checked_in ? (
                            <span className="text-xs font-bold text-emerald-700">CHECKED IN</span>
                          ) : (
                            <button
                              onClick={() => handleCheckIn(g.guest_id)}
                              className="px-3 py-1 bg-royal-900 text-white text-xs font-semibold rounded-lg"
                            >
                              Check In
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 10. REPORTS */}
          {section === "reports" && (
            <div className="space-y-5">
              <div className="bg-white rounded-2xl border p-6 shadow-sm space-y-4">
                <div>
                  <h2 className="text-lg font-bold text-royal-950">Reports &amp; CSV Exports</h2>
                  <p className="text-sm text-slate-600">Export guest registrations, attendance, seating, announcement delivery, and engagement reports as CSV.</p>
                </div>
                <div className="flex flex-wrap gap-2.5">
                  <button
                    onClick={exportGuestsCsv}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-royal-900 text-white text-xs font-semibold rounded-lg"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Guest Registrations CSV
                  </button>
                  <button
                    onClick={exportAttendanceCsv}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-emerald-700 text-white text-xs font-semibold rounded-lg"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Attendance Report CSV
                  </button>
                  <button
                    onClick={exportSeatingCsv}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-gold-500 text-royal-950 text-xs font-semibold rounded-lg"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Seating Report CSV
                  </button>
                  <button
                    onClick={exportAnnouncementsCsv}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-white border border-slate-300 text-slate-800 text-xs font-semibold rounded-lg"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Announcement Delivery CSV
                  </button>
                  <button
                    onClick={exportEngagementCsv}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-white border border-slate-300 text-slate-800 text-xs font-semibold rounded-lg"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Guest Engagement CSV
                  </button>
                </div>
              </div>
              <div className="bg-white rounded-2xl border p-6 shadow-sm space-y-2">
                <h3 className="font-bold text-royal-950 mb-3">Recent Audit Logs</h3>
                {auditLogs.length === 0 ? (
                  <p className="text-sm text-slate-500">No audit events recorded yet.</p>
                ) : (
                  auditLogs.map((l) => (
                    <div key={l.id} className="text-xs p-2.5 rounded bg-slate-50 border flex items-center justify-between gap-3">
                      <div>
                        <strong className="text-royal-900">{l.action}</strong> — {l.details}
                      </div>
                      <span className="text-slate-500 shrink-0">{new Date(l.created_at).toLocaleString()}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* 11. SETTINGS */}
          {section === "settings" && organizer && (
            <div className="bg-white rounded-2xl border p-6 shadow-sm space-y-4 max-w-2xl">
              <h2 className="text-lg font-bold text-royal-950">Platform &amp; AWS Adapter Settings</h2>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="p-3 bg-ivory rounded-lg border"><div className="text-xs text-slate-500">Mode</div><strong>{organizer.app_mode}</strong></div>
                <div className="p-3 bg-ivory rounded-lg border"><div className="text-xs text-slate-500">Storage Provider</div><strong>{organizer.providers?.storage}</strong></div>
                <div className="p-3 bg-ivory rounded-lg border"><div className="text-xs text-slate-500">Transcription</div><strong>{organizer.providers?.transcription}</strong></div>
                <div className="p-3 bg-ivory rounded-lg border"><div className="text-xs text-slate-500">Translation</div><strong>{organizer.providers?.translation}</strong></div>
              </div>
              <p className="text-xs text-slate-500">
                To switch to AWS Mode (S3, Transcribe, Translate, SQS, SNS, Aurora PostgreSQL), update environment variables in <code>.env</code> as documented in README.md.
              </p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
