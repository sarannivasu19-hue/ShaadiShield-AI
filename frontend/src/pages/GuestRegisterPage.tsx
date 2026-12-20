import React, { useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Sparkles, Calendar, MapPin, Users, CheckCircle2 } from "lucide-react";
import { guestApi, setGuestToken } from "../services/api";

export default function GuestRegisterPage() {
  const { eventId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const navigate = useNavigate();

  const [eventInfo, setEventInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    full_name: "",
    mobile_number: "",
    attendee_count: 1,
    family_details: "",
    preferred_language: "en",
    confirm_attendance: true,
  });

  useEffect(() => {
    guestApi
      .eventInfo(eventId, token)
      .then((res) => setEventInfo(res))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [eventId, token]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const res = await guestApi.register(eventId, token, {
        ...form,
        attendee_count: Number(form.attendee_count),
      });
      setGuestToken(res.guest_access_token);
      navigate("/guest", { state: { freshRegistration: res } });
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center text-sm text-slate-600">
        Loading wedding event details...
      </div>
    );
  }

  if (!eventInfo) {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl border border-red-200 p-6 max-w-md w-full text-center space-y-2">
          <h2 className="font-bold text-red-700 text-lg">Invalid QR Registration Link</h2>
          <p className="text-sm text-slate-600">{error || "Please scan the official event QR code again."}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-ivory py-10 px-4">
      <div className="max-w-lg mx-auto bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
        <div className="bg-royal-900 text-white px-6 py-6 text-center space-y-2">
          <div className="w-11 h-11 rounded-xl bg-gold-500/20 border border-gold-400/50 flex items-center justify-center mx-auto">
            <Sparkles className="w-5 h-5 text-gold-400" />
          </div>
          <div className="text-[11px] uppercase tracking-wider text-gold-400 font-semibold">
            {eventInfo.id} {eventInfo.is_demo ? "• Demo Event" : ""}
          </div>
          <h1 className="text-2xl font-bold">{eventInfo.name}</h1>
          <div className="text-xs text-slate-300 flex flex-wrap items-center justify-center gap-3 pt-1">
            <span className="inline-flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5 text-gold-400" />
              {eventInfo.event_date} • {eventInfo.event_time}
            </span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-gold-400" />
              {eventInfo.venue_name}
            </span>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="flex items-center justify-between text-xs bg-ivory p-3 rounded-lg border border-slate-200">
            <span className="inline-flex items-center gap-1.5 font-semibold text-royal-900">
              <Users className="w-4 h-4 text-gold-600" />
              Available Seats
            </span>
            <span className="font-bold text-emerald-700">
              {eventInfo.available_seats} / {eventInfo.total_capacity}
            </span>
          </div>

          {error && (
            <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name *</label>
            <input
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              placeholder="e.g., Arun Kumar"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Mobile Number *</label>
              <input
                required
                value={form.mobile_number}
                onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
                placeholder="9876543210"
                className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Attendees *</label>
              <input
                required
                type="number"
                min={1}
                max={20}
                value={form.attendee_count}
                onChange={(e) => setForm({ ...form, attendee_count: Number(e.target.value) })}
                className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred Language</label>
            <select
              value={form.preferred_language}
              onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm"
            >
              <option value="en">English</option>
              <option value="ta">Tamil (தமிழ்)</option>
              <option value="hi">Hindi (हिन्दी)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Family / Group Notes (Optional)</label>
            <input
              value={form.family_details}
              onChange={(e) => setForm({ ...form, family_details: e.target.value })}
              placeholder="e.g., Attending with parents & child"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm"
            />
          </div>

          <label className="flex items-start gap-2.5 text-xs text-slate-700 pt-1">
            <input
              type="checkbox"
              checked={form.confirm_attendance}
              onChange={(e) => setForm({ ...form, confirm_attendance: e.target.checked })}
              className="mt-0.5"
            />
            <span>I confirm my attendance and understand individual seats will be allocated automatically.</span>
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 py-3 bg-royal-900 hover:bg-royal-800 text-white font-semibold rounded-xl text-sm transition disabled:opacity-50"
          >
            <CheckCircle2 className="w-4 h-4 text-gold-400" />
            {submitting ? "Allocating Your Seats..." : "Confirm Registration & Get Seats"}
          </button>
        </form>
      </div>
    </div>
  );
}
