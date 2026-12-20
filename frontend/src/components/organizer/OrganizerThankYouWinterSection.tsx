import React, { useCallback, useEffect, useState } from "react";
import {
  CalendarClock,
  CheckCircle2,
  Clock,
  Edit3,
  Eye,
  HeartHandshake,
  ImagePlus,
  MapPin,
  Navigation,
  Plus,
  Send,
  Snowflake,
  Sparkles,
  Trash2,
} from "lucide-react";
import { getApiUrl, orgApi } from "../../services/api";
import {
  GuestRecord,
  ThankYouMessageItem,
  WeddingEvent,
  WinterPlaceRecommendationItem,
} from "../../types";

interface Props {
  event: WeddingEvent;
  guests: GuestRecord[];
}

const DEFAULT_CATEGORIES = [
  "Scenic viewpoints",
  "Gardens and parks",
  "Photography locations",
  "Nature attractions",
  "Lakeside locations",
  "Family-friendly attractions",
  "Cafés and restaurants",
  "Local sightseeing destinations",
];

const DEFAULT_EXPERIENCE_TAGS = [
  "Morning photography",
  "Sunset photography",
  "Scenic nature walks",
  "Family outings",
  "Outdoor photography",
  "Cozy cafés",
  "Seasonal sightseeing",
];

export function OrganizerThankYouWinterSection({ event, guests }: Props) {
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");

  // Thank You state
  const [sampleTemplate, setSampleTemplate] = useState("");
  const [messages, setMessages] = useState<ThankYouMessageItem[]>([]);
  const [editingMsgId, setEditingMsgId] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(true);
  const [tyForm, setTyForm] = useState({
    title: "Thank You for Celebrating With Us",
    message_text: "",
    bride_name: event.bride_name,
    groom_name: event.groom_name,
    photo_url: "",
    target_mode: "ALL" as "ALL" | "SELECTED",
    selected_guest_ids: [] as string[],
    scheduled_for: "",
    organizer_approved: true,
  });

  // Winter Recommendations state
  const [categories, setCategories] = useState<string[]>(DEFAULT_CATEGORIES);
  const [experienceTags, setExperienceTags] = useState<string[]>(DEFAULT_EXPERIENCE_TAGS);
  const [recs, setRecs] = useState<WinterPlaceRecommendationItem[]>([]);
  const [editingRecId, setEditingRecId] = useState<string | null>(null);
  const [filterCat, setFilterCat] = useState("ALL");
  const [recForm, setRecForm] = useState({
    place_name: "",
    category: DEFAULT_CATEGORIES[0],
    custom_category: "",
    winter_experience_tag: DEFAULT_EXPERIENCE_TAGS[0],
    photo_url: "",
    description: "",
    full_address: "",
    google_maps_url: "",
    distance_from_venue: "",
    estimated_travel_time: "",
    suggested_visiting_time: "",
    opening_hours: "",
    transport_info: "",
    organizer_notes: "",
    organizer_approved: true,
  });

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4500);
  };

  const loadHub = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await orgApi.getThankYouWinter(event.id);
      setSampleTemplate(data.sample_template || "");
      setMessages(data.thank_you_messages || []);
      setRecs(data.recommendations || []);
      if (data.categories?.length) setCategories(data.categories);
      if (data.winter_experience_tags?.length) setExperienceTags(data.winter_experience_tags);
      setTyForm((prev) => ({
        ...prev,
        bride_name: prev.bride_name || event.bride_name,
        groom_name: prev.groom_name || event.groom_name,
        message_text: prev.message_text || data.sample_template || "",
      }));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [event.id, event.bride_name, event.groom_name]);

  useEffect(() => {
    loadHub();
  }, [loadHub]);

  function resetThankYouForm() {
    setEditingMsgId(null);
    setTyForm({
      title: "Thank You for Celebrating With Us",
      message_text: sampleTemplate,
      bride_name: event.bride_name,
      groom_name: event.groom_name,
      photo_url: "",
      target_mode: "ALL",
      selected_guest_ids: [],
      scheduled_for: "",
      organizer_approved: true,
    });
  }

  function startEditThankYou(m: ThankYouMessageItem) {
    setEditingMsgId(m.id);
    setTyForm({
      title: m.title,
      message_text: m.message_text,
      bride_name: m.bride_name,
      groom_name: m.groom_name,
      photo_url: m.photo_url || "",
      target_mode: m.target_mode,
      selected_guest_ids: m.selected_guest_ids || [],
      scheduled_for: m.scheduled_for || "",
      organizer_approved: m.organizer_approved,
    });
  }

  async function handlePhotoUpload(
    e: React.ChangeEvent<HTMLInputElement>,
    target: "thankyou" | "place"
  ) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    try {
      const res = await orgApi.uploadThankYouWinterPhoto(event.id, file);
      if (target === "thankyou") {
        setTyForm((prev) => ({ ...prev, photo_url: res.photo_url }));
      } else {
        setRecForm((prev) => ({ ...prev, photo_url: res.photo_url }));
      }
      notify("Photograph uploaded successfully.");
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleSaveThankYou(e: React.FormEvent, action: "SAVE" | "SEND_NOW" | "SCHEDULE") {
    e.preventDefault();
    setError("");
    try {
      const payload = {
        title: tyForm.title,
        message_text: tyForm.message_text,
        bride_name: tyForm.bride_name,
        groom_name: tyForm.groom_name,
        photo_url: tyForm.photo_url || null,
        target_mode: tyForm.target_mode,
        selected_guest_ids: tyForm.target_mode === "SELECTED" ? tyForm.selected_guest_ids : [],
        scheduled_for: action === "SCHEDULE" ? tyForm.scheduled_for || null : tyForm.scheduled_for || null,
        organizer_approved: tyForm.organizer_approved,
      };
      let saved: ThankYouMessageItem;
      if (editingMsgId) {
        saved = await orgApi.updateThankYou(event.id, editingMsgId, payload);
      } else {
        saved = await orgApi.createThankYou(event.id, payload);
      }

      if (action === "SEND_NOW") {
        await orgApi.sendThankYou(event.id, saved.id, { send_now: true });
        notify("Thank-you message sent to selected guests!");
      } else if (action === "SCHEDULE") {
        if (!tyForm.scheduled_for) {
          setError("Please choose a post-wedding date and time to schedule.");
          return;
        }
        await orgApi.sendThankYou(event.id, saved.id, {
          send_now: false,
          scheduled_for: tyForm.scheduled_for,
        });
        notify(`Thank-you message scheduled for ${tyForm.scheduled_for}.`);
      } else {
        notify(editingMsgId ? "Thank-you message updated." : "Thank-you draft saved.");
      }

      resetThankYouForm();
      loadHub();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleSendExisting(m: ThankYouMessageItem, sendNow: boolean) {
    setError("");
    try {
      await orgApi.sendThankYou(event.id, m.id, {
        send_now: sendNow,
        scheduled_for: m.scheduled_for || null,
      });
      notify(sendNow ? "Thank-you message sent!" : "Thank-you message scheduled.");
      loadHub();
    } catch (err: any) {
      setError(err.message);
    }
  }

  function resetRecForm() {
    setEditingRecId(null);
    setRecForm({
      place_name: "",
      category: categories[0] || DEFAULT_CATEGORIES[0],
      custom_category: "",
      winter_experience_tag: experienceTags[0] || DEFAULT_EXPERIENCE_TAGS[0],
      photo_url: "",
      description: "",
      full_address: "",
      google_maps_url: "",
      distance_from_venue: "",
      estimated_travel_time: "",
      suggested_visiting_time: "",
      opening_hours: "",
      transport_info: "",
      organizer_notes: "",
      organizer_approved: true,
    });
  }

  function startEditRec(r: WinterPlaceRecommendationItem) {
    const isStandard = categories.includes(r.category);
    setEditingRecId(r.id);
    setRecForm({
      place_name: r.place_name,
      category: isStandard ? r.category : "OTHER",
      custom_category: isStandard ? "" : r.category,
      winter_experience_tag: r.winter_experience_tag || experienceTags[0],
      photo_url: r.photo_url || "",
      description: r.description,
      full_address: r.full_address,
      google_maps_url: r.google_maps_url,
      distance_from_venue: r.distance_from_venue,
      estimated_travel_time: r.estimated_travel_time,
      suggested_visiting_time: r.suggested_visiting_time,
      opening_hours: r.opening_hours,
      transport_info: r.transport_info,
      organizer_notes: r.organizer_notes,
      organizer_approved: r.organizer_approved,
    });
  }

  async function handleSaveRec(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const finalCategory =
      recForm.category === "OTHER"
        ? recForm.custom_category.trim() || "Custom Place"
        : recForm.category;

    const payload = {
      place_name: recForm.place_name,
      category: finalCategory,
      winter_experience_tag: recForm.winter_experience_tag,
      photo_url: recForm.photo_url || null,
      description: recForm.description,
      full_address: recForm.full_address,
      google_maps_url: recForm.google_maps_url,
      distance_from_venue: recForm.distance_from_venue,
      estimated_travel_time: recForm.estimated_travel_time,
      suggested_visiting_time: recForm.suggested_visiting_time,
      opening_hours: recForm.opening_hours,
      transport_info: recForm.transport_info,
      organizer_notes: recForm.organizer_notes,
      organizer_approved: recForm.organizer_approved,
    };

    try {
      if (editingRecId) {
        await orgApi.updateWinterRecommendation(event.id, editingRecId, payload);
        notify("Winter recommendation updated.");
      } else {
        await orgApi.createWinterRecommendation(event.id, payload);
        notify("Winter recommendation added.");
      }
      resetRecForm();
      loadHub();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleDeleteRec(recId: string) {
    setError("");
    try {
      await orgApi.deleteWinterRecommendation(event.id, recId);
      notify("Recommendation removed.");
      loadHub();
    } catch (err: any) {
      setError(err.message);
    }
  }

  const previewText = (tyForm.message_text || "")
    .replace(/\{guest_name\}/g, guests[0]?.full_name || "Karthik Subramanian")
    .replace(/\{bride_name\}/g, tyForm.bride_name || event.bride_name)
    .replace(/\{groom_name\}/g, tyForm.groom_name || event.groom_name)
    .replace(/\{event_name\}/g, event.name);

  const visibleRecs =
    filterCat === "ALL" ? recs : recs.filter((r) => r.category === filterCat);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="bg-gradient-to-r from-royal-950 via-royal-900 to-royal-950 text-white rounded-2xl p-6 shadow-sm border border-gold-500/30 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 text-xs uppercase tracking-widest text-gold-400 font-semibold">
            <HeartHandshake className="w-4 h-4" /> Beyond the Celebration — The wedding ends. The memories continue.
          </div>
          <h2 className="text-2xl font-bold font-serif mt-1">
            Thank You &amp; Guest Appreciation
          </h2>
          <p className="text-sm text-slate-300 mt-0.5">
            Send heartfelt thank-you keepsakes and curated Winter Experience Recommendations for{" "}
            <strong className="text-gold-300">{event.name}</strong>.
          </p>
        </div>
        <div className="text-xs bg-white/10 border border-white/15 rounded-xl px-3.5 py-2 text-slate-200">
          Optional seasonal suggestions only • No automatic bookings
        </div>
      </div>

      {toast && (
        <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm font-medium">
          {toast}
        </div>
      )}
      {error && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* PART 1: ORGANIZER THANK YOU MESSAGE */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form
          onSubmit={(e) => handleSaveThankYou(e, "SAVE")}
          className="lg:col-span-7 bg-white rounded-2xl border border-gold-400/50 p-6 shadow-sm space-y-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg font-bold text-royal-950 font-serif flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-gold-500" />
              {editingMsgId ? "Edit Thank-You Message" : "Create Thank-You Message"}
            </h3>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() =>
                  setTyForm((prev) => ({
                    ...prev,
                    message_text: sampleTemplate,
                    bride_name: event.bride_name,
                    groom_name: event.groom_name,
                  }))
                }
                className="text-xs px-3 py-1.5 rounded-lg bg-ivory border border-gold-400/60 text-royal-900 font-semibold"
              >
                Load Sample Message
              </button>
              <button
                type="button"
                onClick={() => setShowPreview((s) => !s)}
                className="inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 font-semibold"
              >
                <Eye className="w-3.5 h-3.5" /> {showPreview ? "Hide Preview" : "Preview"}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              placeholder="Message Title"
              value={tyForm.title}
              onChange={(e) => setTyForm({ ...tyForm, title: e.target.value })}
              className="sm:col-span-2 px-3 py-2 border rounded-lg text-sm"
            />
            <input
              required
              placeholder="Bride Name"
              value={tyForm.bride_name}
              onChange={(e) => setTyForm({ ...tyForm, bride_name: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm"
            />
            <input
              required
              placeholder="Groom Name"
              value={tyForm.groom_name}
              onChange={(e) => setTyForm({ ...tyForm, groom_name: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Wedding Photograph (Optional — upload or paste image URL)
            </label>
            <div className="flex flex-wrap items-center gap-2">
              <input
                placeholder="https://... or uploaded photo path"
                value={tyForm.photo_url}
                onChange={(e) => setTyForm({ ...tyForm, photo_url: e.target.value })}
                className="flex-1 min-w-[200px] px-3 py-2 border rounded-lg text-sm"
              />
              <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-ivory border border-slate-300 text-xs font-semibold text-royal-900 cursor-pointer hover:bg-slate-50">
                <ImagePlus className="w-4 h-4 text-gold-600" />
                Upload Photo
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => handlePhotoUpload(e, "thankyou")}
                />
              </label>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Thank-You Message (supports {"{guest_name}"}, {"{bride_name}"}, {"{groom_name}"}, {"{event_name}"})
            </label>
            <textarea
              required
              rows={5}
              value={tyForm.message_text}
              onChange={(e) => setTyForm({ ...tyForm, message_text: e.target.value })}
              className="w-full px-3 py-2 border rounded-lg text-sm"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Recipients</label>
              <select
                value={tyForm.target_mode}
                onChange={(e) =>
                  setTyForm({ ...tyForm, target_mode: e.target.value as "ALL" | "SELECTED" })
                }
                className="w-full px-3 py-2 border rounded-lg text-sm bg-white"
              >
                <option value="ALL">All Registered Guests ({guests.length})</option>
                <option value="SELECTED">Selected Guests Only</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Schedule After Wedding (Optional)
              </label>
              <input
                type="datetime-local"
                value={tyForm.scheduled_for}
                onChange={(e) => setTyForm({ ...tyForm, scheduled_for: e.target.value })}
                className="w-full px-3 py-2 border rounded-lg text-sm"
              />
            </div>
          </div>

          {tyForm.target_mode === "SELECTED" && (
            <div className="p-3 rounded-xl bg-ivory border border-slate-200 max-h-40 overflow-y-auto space-y-1.5">
              <div className="text-xs font-semibold text-royal-950">Select Guests:</div>
              {guests.length === 0 ? (
                <p className="text-xs text-slate-500">No registered guests yet.</p>
              ) : (
                guests.map((g) => (
                  <label key={g.id} className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={tyForm.selected_guest_ids.includes(g.id)}
                      onChange={(e) => {
                        const checked = e.target.checked;
                        setTyForm((prev) => ({
                          ...prev,
                          selected_guest_ids: checked
                            ? [...prev.selected_guest_ids, g.id]
                            : prev.selected_guest_ids.filter((id) => id !== g.id),
                        }));
                      }}
                    />
                    <span>
                      <strong>{g.full_name}</strong> ({g.mobile_number})
                    </span>
                  </label>
                ))
              )}
            </div>
          )}

          <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={tyForm.organizer_approved}
              onChange={(e) => setTyForm({ ...tyForm, organizer_approved: e.target.checked })}
            />
            Organizer Approved for Guest Visibility
          </label>

          <div className="flex flex-wrap gap-2 pt-2">
            <button
              type="button"
              onClick={(e) => handleSaveThankYou(e, "SEND_NOW")}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-royal-900 text-white text-sm font-semibold rounded-lg"
            >
              <Send className="w-4 h-4" /> Send Now
            </button>
            <button
              type="button"
              onClick={(e) => handleSaveThankYou(e, "SCHEDULE")}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-gold-500 text-royal-950 text-sm font-semibold rounded-lg"
            >
              <Clock className="w-4 h-4" /> Schedule Post-Wedding
            </button>
            <button
              type="submit"
              className="px-4 py-2 border border-slate-300 text-slate-700 text-sm font-semibold rounded-lg"
            >
              {editingMsgId ? "Update Draft" : "Save Draft"}
            </button>
            {editingMsgId && (
              <button
                type="button"
                onClick={resetThankYouForm}
                className="px-3 py-2 text-xs text-slate-500 underline"
              >
                Cancel Edit
              </button>
            )}
          </div>
        </form>

        {/* Live Preview + Delivery Status */}
        <div className="lg:col-span-5 space-y-5">
          {showPreview && (
            <div className="bg-white rounded-2xl border border-gold-400/50 overflow-hidden shadow-sm">
              <div className="px-5 py-3 bg-ivory border-b border-gold-400/30 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-royal-900">
                  Guest Card Preview
                </span>
                <span className="text-xs text-gold-700 font-semibold">
                  {tyForm.bride_name} &amp; {tyForm.groom_name}
                </span>
              </div>
              {tyForm.photo_url && (
                <img
                  src={getApiUrl(tyForm.photo_url)}
                  alt="Wedding keepsake preview"
                  className="w-full h-44 object-cover"
                />
              )}
              <div className="p-5 space-y-2">
                <h4 className="font-bold text-royal-950 font-serif text-lg">{tyForm.title}</h4>
                <p className="text-sm text-slate-700 whitespace-pre-line leading-relaxed">
                  {previewText}
                </p>
              </div>
            </div>
          )}

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h3 className="text-base font-bold text-royal-950 font-serif">
              Sent &amp; Scheduled Thank-You Messages ({messages.length})
            </h3>
            {loading ? (
              <p className="text-xs text-slate-500">Loading...</p>
            ) : messages.length === 0 ? (
              <p className="text-xs text-slate-500">No thank-you messages created yet.</p>
            ) : (
              <div className="space-y-3 max-h-[380px] overflow-y-auto pr-1">
                {messages.map((m) => (
                  <div key={m.id} className="p-3.5 rounded-xl bg-ivory border border-slate-200 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-bold text-sm text-royal-950">{m.title}</div>
                        <div className="text-xs text-slate-500">
                          {m.bride_name} &amp; {m.groom_name} • Target: {m.target_mode}
                          {m.scheduled_for ? ` • Scheduled: ${m.scheduled_for}` : ""}
                        </div>
                      </div>
                      <span
                        className={`text-[11px] px-2 py-0.5 rounded-full font-bold ${
                          m.status === "SENT"
                            ? "bg-emerald-100 text-emerald-800"
                            : m.status === "SCHEDULED"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-slate-200 text-slate-700"
                        }`}
                      >
                        {m.status}
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-2 text-[11px] text-slate-600">
                      <span>Total: <strong>{m.delivery_stats.total}</strong></span>
                      <span>Delivered: <strong className="text-emerald-700">{m.delivery_stats.delivered}</strong></span>
                      <span>Read: <strong className="text-royal-900">{m.delivery_stats.read}</strong></span>
                      <span>Queued: <strong>{m.delivery_stats.queued}</strong></span>
                      <span>Scheduled: <strong>{m.delivery_stats.scheduled}</strong></span>
                    </div>

                    {m.deliveries.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {m.deliveries.slice(0, 6).map((d) => (
                          <span
                            key={d.delivery_id}
                            className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded bg-white border border-slate-200"
                          >
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                            {d.guest_name}: <strong>{d.status}</strong>
                          </span>
                        ))}
                      </div>
                    )}

                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => startEditThankYou(m)}
                        className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded bg-white border border-slate-300 text-slate-700 font-semibold"
                      >
                        <Edit3 className="w-3 h-3" /> Edit
                      </button>
                      {m.status !== "SENT" && (
                        <button
                          type="button"
                          onClick={() => handleSendExisting(m, true)}
                          className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded bg-royal-900 text-white font-semibold"
                        >
                          <Send className="w-3 h-3" /> Send Now
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* PART 2: WINTER EXPERIENCE RECOMMENDATIONS */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-xl font-bold text-royal-950 font-serif flex items-center gap-2">
              <Snowflake className="w-5 h-5 text-sky-600" />
              Winter Experience Recommendations
            </h3>
            <p className="text-sm text-slate-600">
              Curate optional winter sightseeing, photography spots, nature walks, and cozy cafés for guests to explore in their free time.
            </p>
          </div>
          <span className="text-xs px-3 py-1.5 rounded-full bg-sky-50 border border-sky-200 text-sky-800 font-semibold">
            Recommendations Only (No Auto-Booking)
          </span>
        </div>

        {/* Add / Edit Recommendation Form */}
        <form onSubmit={handleSaveRec} className="p-5 rounded-2xl bg-ivory border border-gold-400/40 space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="font-bold text-royal-950 text-sm flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-gold-600" />
              {editingRecId ? "Edit Recommended Place" : "Add Recommended Winter Place"}
            </h4>
            {editingRecId && (
              <button type="button" onClick={resetRecForm} className="text-xs text-slate-500 underline">
                Cancel Edit
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              required
              placeholder="Place Name *"
              value={recForm.place_name}
              onChange={(e) => setRecForm({ ...recForm, place_name: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <select
              value={recForm.category}
              onChange={(e) => setRecForm({ ...recForm, category: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
              <option value="OTHER">Other / Add Custom Place</option>
            </select>
            <select
              value={recForm.winter_experience_tag}
              onChange={(e) => setRecForm({ ...recForm, winter_experience_tag: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            >
              {experienceTags.map((tag) => (
                <option key={tag} value={tag}>
                  {tag}
                </option>
              ))}
            </select>

            {recForm.category === "OTHER" && (
              <input
                required
                placeholder="Custom Category Name *"
                value={recForm.custom_category}
                onChange={(e) => setRecForm({ ...recForm, custom_category: e.target.value })}
                className="md:col-span-3 px-3 py-2 border rounded-lg text-sm bg-white"
              />
            )}

            <div className="md:col-span-3 flex flex-wrap items-center gap-2">
              <input
                placeholder="Place Photograph URL (optional)"
                value={recForm.photo_url}
                onChange={(e) => setRecForm({ ...recForm, photo_url: e.target.value })}
                className="flex-1 min-w-[220px] px-3 py-2 border rounded-lg text-sm bg-white"
              />
              <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-royal-900 cursor-pointer">
                <ImagePlus className="w-4 h-4 text-gold-600" />
                Upload Place Photo
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => handlePhotoUpload(e, "place")}
                />
              </label>
            </div>

            <textarea
              rows={2}
              placeholder="Description (winter ambiance, highlights)"
              value={recForm.description}
              onChange={(e) => setRecForm({ ...recForm, description: e.target.value })}
              className="md:col-span-3 px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Full Address"
              value={recForm.full_address}
              onChange={(e) => setRecForm({ ...recForm, full_address: e.target.value })}
              className="md:col-span-2 px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Google Maps Link (https://maps.google.com/...)"
              value={recForm.google_maps_url}
              onChange={(e) => setRecForm({ ...recForm, google_maps_url: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Distance from Venue (e.g. 4.2 km)"
              value={recForm.distance_from_venue}
              onChange={(e) => setRecForm({ ...recForm, distance_from_venue: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Estimated Travel Time (e.g. 12 mins)"
              value={recForm.estimated_travel_time}
              onChange={(e) => setRecForm({ ...recForm, estimated_travel_time: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Suggested Visiting Time (e.g. 4:30 PM – 6:15 PM)"
              value={recForm.suggested_visiting_time}
              onChange={(e) => setRecForm({ ...recForm, suggested_visiting_time: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Opening Hours (only if verified)"
              value={recForm.opening_hours}
              onChange={(e) => setRecForm({ ...recForm, opening_hours: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Optional Transport Info (e.g. Local cabs near gate)"
              value={recForm.transport_info}
              onChange={(e) => setRecForm({ ...recForm, transport_info: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
            <input
              placeholder="Organizer Notes (e.g. Carry a light shawl)"
              value={recForm.organizer_notes}
              onChange={(e) => setRecForm({ ...recForm, organizer_notes: e.target.value })}
              className="px-3 py-2 border rounded-lg text-sm bg-white"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={recForm.organizer_approved}
                onChange={(e) => setRecForm({ ...recForm, organizer_approved: e.target.checked })}
              />
              Organizer Approved (visible to Guests)
            </label>
            <button
              type="submit"
              className="px-5 py-2 bg-royal-900 text-white text-sm font-semibold rounded-lg"
            >
              {editingRecId ? "Save Changes" : "Add Recommendation"}
            </button>
          </div>
        </form>

        {/* Category Filter */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setFilterCat("ALL")}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${
              filterCat === "ALL"
                ? "bg-royal-900 text-white border-royal-900"
                : "bg-white text-slate-700 border-slate-200"
            }`}
          >
            All ({recs.length})
          </button>
          {Array.from(new Set(recs.map((r) => r.category))).map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setFilterCat(cat)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${
                filterCat === cat
                  ? "bg-royal-900 text-white border-royal-900"
                  : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Recommendations Grid */}
        {visibleRecs.length === 0 ? (
          <p className="text-sm text-slate-500">No winter recommendations added yet.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {visibleRecs.map((r) => (
              <div
                key={r.id}
                className="rounded-2xl border border-slate-200 overflow-hidden bg-white shadow-sm flex flex-col"
              >
                {r.photo_url && (
                  <img
                    src={getApiUrl(r.photo_url)}
                    alt={r.place_name}
                    className="w-full h-40 object-cover"
                  />
                )}
                <div className="p-4 space-y-2 flex-1 flex flex-col justify-between">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-ivory border border-gold-400/50 text-royal-900 font-semibold">
                        {r.category}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-sky-50 text-sky-800 border border-sky-200 font-medium">
                          {r.winter_experience_tag}
                        </span>
                        {r.is_demo && (
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 font-semibold">
                            Demo Sample
                          </span>
                        )}
                      </div>
                    </div>
                    <h4 className="font-bold text-royal-950 font-serif text-base">{r.place_name}</h4>
                    <p className="text-xs text-slate-600 leading-relaxed">{r.description}</p>
                    <div className="text-xs text-slate-600 space-y-0.5 pt-1">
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
                          <CalendarClock className="w-3.5 h-3.5 text-gold-600" />
                          Suggested Time: <strong>{r.suggested_visiting_time}</strong>
                        </div>
                      )}
                      {r.opening_hours && (
                        <div>
                          Hours: <strong>{r.opening_hours}</strong>
                        </div>
                      )}
                      {r.transport_info && (
                        <div className="text-royal-900">Transport: {r.transport_info}</div>
                      )}
                      {r.organizer_notes && (
                        <div className="italic text-slate-500">Note: {r.organizer_notes}</div>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-100 mt-2">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => startEditRec(r)}
                        className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded border border-slate-300 text-slate-700 font-semibold"
                      >
                        <Edit3 className="w-3 h-3" /> Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteRec(r.id)}
                        className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded border border-rose-200 text-rose-700 font-semibold"
                      >
                        <Trash2 className="w-3 h-3" /> Delete
                      </button>
                    </div>
                    {r.google_maps_url && (
                      <a
                        href={r.google_maps_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-royal-900 hover:underline"
                      >
                        <Navigation className="w-3.5 h-3.5 text-gold-600" /> Map Link
                      </a>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
