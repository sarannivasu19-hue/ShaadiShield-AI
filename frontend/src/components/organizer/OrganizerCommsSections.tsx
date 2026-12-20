import React, { useEffect, useRef, useState } from "react";
import {
  Send,
  Mic,
  Square,
  CloudRain,
  Languages,
  Eye,
  Volume2,
  CheckCircle2,
  RotateCcw,
} from "lucide-react";
import { getApiUrl, getOrgToken, orgApi } from "../../services/api";
import { AnnouncementItem, GuestRecord, WeddingEvent } from "../../types";

interface Props {
  event: WeddingEvent;
  announcements: AnnouncementItem[];
  guests?: GuestRecord[];
  onRefresh: () => void;
}

export function CommunicationCenterSection({ event, announcements, guests = [], onRefresh }: Props) {
  const [autoWelcomeEnabled, setAutoWelcomeEnabled] = useState(event.auto_welcome_enabled);
  const [commonWelcomeMsg, setCommonWelcomeMsg] = useState(
    event.common_welcome_message ||
      "Welcome to our wedding celebration! We are happy to have you with us. Please check your assigned table and enjoy the celebration."
  );
  const [welcomeSavedMsg, setWelcomeSavedMsg] = useState("");
  const [savingWelcome, setSavingWelcome] = useState(false);

  const [title, setTitle] = useState("Personalized Welcome");
  const [template, setTemplate] = useState(
    "Welcome, {guest_name}! Please proceed to {table_number} (Seats: {seat_numbers}) for {event_name}."
  );
  const [category, setCategory] = useState<"GENERAL" | "WELCOME">("WELCOME");
  const [targetMode, setTargetMode] = useState<"ALL" | "SELECTED">("ALL");
  const [selectedGuestIds, setSelectedGuestIds] = useState<string[]>([]);
  const [previews, setPreviews] = useState<any[]>([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    setAutoWelcomeEnabled(event.auto_welcome_enabled);
    if (event.common_welcome_message) {
      setCommonWelcomeMsg(event.common_welcome_message);
    }
  }, [event.id, event.auto_welcome_enabled, event.common_welcome_message]);

  async function handleSaveCommonWelcome(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setWelcomeSavedMsg("");
    setSavingWelcome(true);
    try {
      await orgApi.updateWelcomeConfig(event.id, autoWelcomeEnabled, commonWelcomeMsg);
      setWelcomeSavedMsg(
        autoWelcomeEnabled
          ? "Automatic Welcome Broadcast saved and ENABLED. New guests will receive it automatically on first login."
          : "Automatic Welcome Broadcast saved (currently DISABLED)."
      );
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSavingWelcome(false);
    }
  }

  async function handlePreview() {
    setError("");
    try {
      const res = await orgApi.previewAnnouncement(event.id, template);
      setPreviews(res.previews || []);
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleBroadcast(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    setSending(true);
    try {
      const res = await orgApi.broadcastAnnouncement(event.id, {
        title,
        message_template: template,
        category,
        is_personalized: template.includes("{"),
        target_mode: targetMode,
        selected_guest_ids: targetMode === "SELECTED" ? selectedGuestIds : undefined,
      });
      setStatusMsg(
        `Broadcast sent to ${res.stats.total_recipients} confirmed guest(s): ${res.stats.delivered_realtime} delivered live via WebSocket, ${res.stats.queued_offline} queued for offline guests.`
      );
      setPreviews([]);
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  async function handleTranslate(annId: string, lang: "ta" | "hi") {
    setError("");
    try {
      await orgApi.translateAnnouncement(event.id, annId, lang);
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <div className="space-y-6">
      {/* Automatic Welcome Broadcast */}
      <div className="bg-white rounded-2xl border border-gold-400/50 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-royal-950 font-serif">
              Automatic Welcome Broadcast
            </h2>
            <p className="text-sm text-slate-600">
              Automatically delivered once to every Guest on their first login, alongside their personalized wedding welcome message.
            </p>
          </div>
          <label className="inline-flex items-center gap-2 text-sm font-semibold text-royal-900 bg-ivory px-3.5 py-2 rounded-xl border border-slate-200 cursor-pointer">
            <input
              type="checkbox"
              checked={autoWelcomeEnabled}
              onChange={(e) => setAutoWelcomeEnabled(e.target.checked)}
            />
            {autoWelcomeEnabled ? "Enabled" : "Disabled"}
          </label>
        </div>

        <form onSubmit={handleSaveCommonWelcome} className="space-y-3">
          <textarea
            rows={3}
            required
            value={commonWelcomeMsg}
            onChange={(e) => setCommonWelcomeMsg(e.target.value)}
            placeholder="Welcome to our wedding celebration! We are happy to have you with us..."
            className="w-full px-3.5 py-2.5 border border-slate-300 rounded-xl text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
          />
          {welcomeSavedMsg && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-lg flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{welcomeSavedMsg}</span>
            </div>
          )}
          <button
            type="submit"
            disabled={savingWelcome}
            className="px-5 py-2.5 bg-gold-500 hover:bg-gold-400 text-royal-950 text-sm font-bold rounded-xl transition disabled:opacity-50"
          >
            {savingWelcome ? "Saving..." : "Save Automatic Welcome Broadcast"}
          </button>
        </form>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div>
          <h2 className="text-lg font-bold text-royal-950">Organizer Communication Center</h2>
          <p className="text-sm text-slate-600">
            Broadcast one personalized message to all confirmed Guests of <strong>{event.name}</strong> simultaneously via WebSockets.
          </p>
        </div>

        <form onSubmit={handleBroadcast} className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Announcement Title"
              className="md:col-span-2 px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as any)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            >
              <option value="WELCOME">Personalized Welcome</option>
              <option value="GENERAL">General Announcement</option>
            </select>
            <select
              value={targetMode}
              onChange={(e) => setTargetMode(e.target.value as "ALL" | "SELECTED")}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            >
              <option value="ALL">All Confirmed Guests</option>
              <option value="SELECTED">Selected Guests</option>
            </select>
          </div>

          {targetMode === "SELECTED" && (
            <div className="p-3 rounded-xl bg-ivory border border-slate-200 max-h-36 overflow-y-auto space-y-1.5">
              <div className="text-xs font-semibold text-royal-950">Select Target Guests:</div>
              {guests.length === 0 ? (
                <p className="text-xs text-slate-500">No registered guests yet.</p>
              ) : (
                guests.map((g) => (
                  <label key={g.id} className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={selectedGuestIds.includes(g.id)}
                      onChange={(e) =>
                        setSelectedGuestIds((prev) =>
                          e.target.checked ? [...prev, g.id] : prev.filter((id) => id !== g.id)
                        )
                      }
                    />
                    <span>
                      <strong>{g.full_name}</strong> ({g.seating.primary_table})
                    </span>
                  </label>
                ))
              )}
            </div>
          )}

          <div>
            <textarea
              rows={3}
              required
              value={template}
              onChange={(e) => setTemplate(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-2 mt-1.5 text-xs text-slate-500">
              <span>
                Variables: <code>{"{guest_name}"}</code>, <code>{"{table_number}"}</code>,{" "}
                <code>{"{seat_numbers}"}</code>, <code>{"{event_name}"}</code>
              </span>
              <span>{template.length} characters</span>
            </div>
          </div>

          {error && <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg">{error}</div>}
          {statusMsg && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-lg flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{statusMsg}</span>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handlePreview}
              className="inline-flex items-center gap-1.5 px-4 py-2 border border-slate-300 hover:bg-slate-50 text-slate-700 text-sm font-medium rounded-lg"
            >
              <Eye className="w-4 h-4" />
              Preview Personalized
            </button>
            <button
              type="submit"
              disabled={sending}
              className="inline-flex items-center gap-1.5 px-5 py-2 bg-royal-900 hover:bg-royal-800 text-white text-sm font-semibold rounded-lg disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
              {sending ? "Broadcasting..." : "Broadcast to All Guests"}
            </button>
          </div>
        </form>

        {previews.length > 0 && (
          <div className="p-4 rounded-xl bg-ivory border border-gold-400/50 space-y-2">
            <div className="text-xs font-bold uppercase text-royal-900">
              Personalized Preview (Sample Confirmed Guests)
            </div>
            {previews.map((p, i) => (
              <div key={i} className="text-sm bg-white p-2.5 rounded-lg border border-slate-200">
                <strong className="text-royal-900">{p.guest_name}</strong>{" "}
                <span className="text-xs text-slate-500">({p.table_number}):</span>{" "}
                <span className="text-slate-700">{p.rendered_message}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
        <h3 className="font-bold text-royal-950">Broadcast History ({announcements.length})</h3>
        {announcements.length === 0 ? (
          <p className="text-sm text-slate-500">No announcements sent yet.</p>
        ) : (
          <div className="space-y-3">
            {announcements.map((a) => (
              <div key={a.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-royal-900/10 text-royal-900">
                      {a.category}
                    </span>
                    <span className="font-semibold text-sm text-royal-950">{a.title}</span>
                    {a.is_demo && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 text-slate-600 font-semibold">
                        DEMO
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-slate-500">
                    {new Date(a.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="text-sm text-slate-700">{a.message_template}</p>

                {a.stats && (
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs">
                    <span className="text-slate-600">
                      Recipients: <strong>{a.stats.total}</strong> • Delivered:{" "}
                      <strong className="text-emerald-700">{a.stats.delivered}</strong> • Read:{" "}
                      <strong className="text-blue-700">{a.stats.read}</strong> • Queued:{" "}
                      <strong>{a.stats.queued}</strong>
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => a.id && handleTranslate(a.id, "ta")}
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-slate-300 rounded hover:bg-slate-100 text-xs"
                      >
                        <Languages className="w-3 h-3" />
                        Translate TA
                      </button>
                      <button
                        onClick={() => a.id && handleTranslate(a.id, "hi")}
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-slate-300 rounded hover:bg-slate-100 text-xs"
                      >
                        <Languages className="w-3 h-3" />
                        Translate HI
                      </button>
                    </div>
                  </div>
                )}

                {a.translations?.length > 0 && (
                  <div className="space-y-1 pt-2 border-t border-slate-200">
                    {a.translations.map((t, idx) => (
                      <div key={idx} className="text-xs bg-white p-2 rounded border border-slate-200">
                        <strong className="uppercase text-royal-900">{t.target_language}:</strong>{" "}
                        {t.translated_text}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function formatDuration(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function VoiceAnnouncementsSection({ event, announcements, onRefresh }: Props) {
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);

  const [micStatus, setMicStatus] = useState<"checking" | "granted" | "prompt" | "denied" | "unsupported">("checking");
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioMimeType, setAudioMimeType] = useState("audio/webm");
  const [audioPreviewUrl, setAudioPreviewUrl] = useState("");
  const [title, setTitle] = useState("Organizer Voice Announcement");
  const [language, setLanguage] = useState("en");
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    const supported =
      typeof navigator !== "undefined" &&
      Boolean(navigator.mediaDevices?.getUserMedia) &&
      typeof window !== "undefined" &&
      "MediaRecorder" in window;
    if (!supported) {
      setMicStatus("unsupported");
      return;
    }
    if (navigator.permissions?.query) {
      navigator.permissions
        .query({ name: "microphone" as PermissionName })
        .then((res) => {
          setMicStatus(res.state as any);
          res.onchange = () => setMicStatus(res.state as any);
        })
        .catch(() => setMicStatus("prompt"));
    } else {
      setMicStatus("prompt");
    }
  }, []);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (audioPreviewUrl) URL.revokeObjectURL(audioPreviewUrl);
    };
  }, [audioPreviewUrl]);

  async function startRecording() {
    setError("");
    setSuccess("");
    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === "undefined"
    ) {
      setMicStatus("unsupported");
      setError("Browser voice recording (MediaRecorder API) is not supported here. Please upload an audio file instead.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      setMicStatus("granted");

      const candidates = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/mp4",
      ];
      const chosenType = candidates.find((t) => MediaRecorder.isTypeSupported(t)) || "";
      const mr = chosenType
        ? new MediaRecorder(stream, { mimeType: chosenType })
        : new MediaRecorder(stream);

      const finalMime = mr.mimeType || chosenType || "audio/webm";
      setAudioMimeType(finalMime);
      chunksRef.current = [];

      mr.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
      };
      mr.onerror = () => {
        setError("Recording failed unexpectedly. Please retake or upload an audio file.");
        setRecording(false);
        stream.getTracks().forEach((t) => t.stop());
      };
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: finalMime });
        if (blob.size === 0) {
          setError("Recorded audio was empty. Please check your microphone and try again.");
        } else {
          setAudioBlob(blob);
          setAudioPreviewUrl(URL.createObjectURL(blob));
        }
        stream.getTracks().forEach((t) => t.stop());
      };

      mediaRecorderRef.current = mr;
      mr.start(250);
      setSeconds(0);
      setRecording(true);
      timerRef.current = window.setInterval(() => setSeconds((s) => s + 1), 1000);
    } catch (err: any) {
      const name = err?.name || "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setMicStatus("denied");
        setError("Microphone permission was denied. Please allow microphone access in your browser settings or upload an audio file.");
      } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
        setError("No microphone was detected on this device. Connect a microphone or upload an audio file.");
      } else {
        setError(`Unable to start microphone recording (${err?.message || "Unknown error"}). You can still upload an audio file.`);
      }
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  function handleFilePick(e: React.ChangeEvent<HTMLInputElement>) {
    setError("");
    const file = e.target.files?.[0];
    if (!file) return;
    setAudioBlob(file);
    setAudioMimeType(file.type || "audio/webm");
    setAudioPreviewUrl(URL.createObjectURL(file));
  }

  async function handleUpload() {
    if (!audioBlob) return;
    setUploading(true);
    setError("");
    setSuccess("");
    try {
      const ext = audioMimeType.includes("ogg")
        ? "ogg"
        : audioMimeType.includes("mp4")
        ? "mp4"
        : audioMimeType.includes("wav")
        ? "wav"
        : audioMimeType.includes("mpeg")
        ? "mp3"
        : "webm";
      const filename = audioBlob instanceof File ? audioBlob.name : `announcement.${ext}`;

      const fd = new FormData();
      fd.append("audio", audioBlob, filename);
      fd.append("title", title);
      fd.append("language", language);
      fd.append("duration_seconds", String(seconds));
      fd.append("transcript", transcript);
      const res = await orgApi.uploadVoice(event.id, fd);
      setSuccess(`Voice announcement saved and broadcast to ${res.stats.total_recipients} guest(s)!`);
      setAudioBlob(null);
      setAudioPreviewUrl("");
      setTranscript("");
      setSeconds(0);
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Failed to upload voice announcement.");
    } finally {
      setUploading(false);
    }
  }

  const voiceList = announcements.filter((a) => a.category === "VOICE" && a.voice);
  const orgToken = getOrgToken();

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-royal-950 font-serif">Voice Recording &amp; Broadcast</h2>
            <p className="text-sm text-slate-600">
              Record directly with your microphone (MediaRecorder API) or upload audio. In Local Demo Mode, enter an optional manual transcript (Amazon Transcribe adapter ready).
            </p>
          </div>
          <span
            className={`text-xs font-semibold px-3 py-1.5 rounded-full border ${
              micStatus === "granted"
                ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                : micStatus === "denied" || micStatus === "unsupported"
                ? "bg-red-50 text-red-700 border-red-200"
                : "bg-ivory text-royal-900 border-slate-200"
            }`}
          >
            Microphone: {micStatus.toUpperCase()}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Voice Announcement Title"
            className="md:col-span-2 px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
          >
            <option value="en">English</option>
            <option value="ta">Tamil</option>
            <option value="hi">Hindi</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-3 p-4 rounded-xl bg-ivory border border-slate-200">
          {!recording ? (
            <button
              type="button"
              onClick={startRecording}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-royal-900 hover:bg-royal-800 text-white text-sm font-semibold rounded-lg"
            >
              <Mic className="w-4 h-4 text-gold-400" />
              Record Voice
            </button>
          ) : (
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={stopRecording}
                className="inline-flex items-center gap-2 px-4 py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg"
              >
                <Square className="w-4 h-4" />
                Stop Recording
              </button>
              <span className="inline-flex items-center gap-2 text-sm font-mono font-bold text-red-700">
                <span className="w-2.5 h-2.5 rounded-full bg-red-600 animate-pulse" />
                Recording {formatDuration(seconds)}
              </span>
            </div>
          )}

          <label className="text-xs font-medium text-slate-600 cursor-pointer px-3 py-2 border border-dashed border-slate-400 rounded-lg hover:bg-white">
            Or upload audio file
            <input type="file" accept="audio/*" onChange={handleFilePick} className="hidden" />
          </label>
        </div>

        {audioPreviewUrl && (
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase text-royal-900">
                Audio Preview {seconds > 0 && `(${formatDuration(seconds)})`}
              </span>
              <button
                type="button"
                onClick={() => {
                  setAudioBlob(null);
                  setAudioPreviewUrl("");
                  setSeconds(0);
                }}
                className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-red-600"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Retake Recording
              </button>
            </div>
            <audio controls src={audioPreviewUrl} className="w-full" />
            <textarea
              rows={2}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Optional: Enter manual transcript for local demo mode (clearly labelled as demo_manual)..."
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <button
              type="button"
              onClick={handleUpload}
              disabled={uploading}
              className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-royal-900 hover:bg-royal-800 text-white text-sm font-semibold rounded-lg disabled:opacity-50"
            >
              <Volume2 className="w-4 h-4" />
              {uploading ? "Uploading & Broadcasting..." : "Send Announcement"}
            </button>
          </div>
        )}

        {error && <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg">{error}</div>}
        {success && <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-lg">{success}</div>}
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
        <h3 className="font-bold text-royal-950 font-serif">
          Previous Voice Announcements ({voiceList.length})
        </h3>
        {voiceList.length === 0 ? (
          <p className="text-sm text-slate-500">No voice announcements recorded yet.</p>
        ) : (
          voiceList.map((v) => (
            <div key={v.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-semibold text-sm text-royal-950">{v.title}</div>
                <div className="text-xs text-slate-500">
                  Duration: {formatDuration(v.voice?.duration_seconds || 0)} •{" "}
                  {new Date(v.created_at).toLocaleString()}
                </div>
              </div>
              <audio
                controls
                src={getApiUrl(`${v.voice?.audio_url}?token=${encodeURIComponent(orgToken)}`)}
                className="w-full"
              />
              <div className="text-xs bg-white p-2.5 rounded border border-slate-200">
                <span className="font-semibold text-royal-900">
                  Transcript ({v.voice?.is_demo_transcript ? "DEMO" : "AWS"}):{" "}
                </span>
                {v.voice?.transcript}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export function WeatherAlertsSection({ event, onRefresh }: { event: WeddingEvent; onRefresh: () => void }) {
  const [condition, setCondition] = useState(event.weather_status || "Heavy Rain");
  const [tempC, setTempC] = useState(String(event.weather_temp_c ?? 26));
  const [suggestion, setSuggestion] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [advisory, setAdvisory] = useState<any>(null);
  const [cityQuery, setCityQuery] = useState("Chennai");
  const [history, setHistory] = useState<any[]>([]);

  useEffect(() => {
    orgApi
      .weatherHistory(event.id)
      .then((res) => setHistory(res.advisories || []))
      .catch(() => {});
  }, [event.id, event.weather_updated_at]);

  async function handleUpdateManual() {
    setError("");
    setStatusMsg("");
    try {
      const res = await orgApi.updateWeather(event.id, condition, tempC ? Number(tempC) : null);
      setSuggestion(res.suggested_announcement);
      setMessage(res.suggested_announcement);
      setAdvisory(res.winter_advisory || null);
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleFetchLive() {
    setError("");
    setStatusMsg("");
    try {
      const res = await orgApi.fetchLiveWeather(event.id, cityQuery.trim() || "Chennai");
      setCondition(res.condition);
      setTempC(String(res.temperature_c));
      setSuggestion(res.suggested_announcement);
      setMessage(res.suggested_announcement);
      setAdvisory(res.winter_advisory || null);
      if (res.resolved_location) {
        setStatusMsg(`Live Open-Meteo weather loaded for ${res.resolved_location}: ${res.condition} (${res.temperature_c}°C).`);
      }
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleApproveBroadcast() {
    if (!message.trim()) return;
    setError("");
    try {
      const res = await orgApi.broadcastAnnouncement(event.id, {
        title: `Weather Alert: ${condition}`,
        message_template: message,
        category: "WEATHER",
        weather_approved: true,
      });
      setStatusMsg(`Approved weather alert broadcast to ${res.stats.total_recipients} guest(s).`);
      onRefresh();
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-royal-950 flex items-center gap-2">
            <CloudRain className="w-5 h-5 text-royal-900" />
            Weather-Based Intelligence &amp; Alerts
          </h2>
          <p className="text-sm text-slate-600">
            Weather advisories are NEVER sent automatically — Organizer review and approval is required.
          </p>
        </div>
        <div className="text-right text-xs text-slate-600 bg-ivory px-3 py-2 rounded-lg border border-slate-200">
          <div>
            Current: <strong>{event.weather_status}</strong>{" "}
            {event.weather_temp_c !== null && `(${event.weather_temp_c}°C)`}
          </div>
          <div className="text-[11px] text-slate-500">
            Source: {event.weather_source}
            {event.weather_updated_at &&
              ` • ${new Date(event.weather_updated_at).toLocaleTimeString()}`}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        <select
          value={condition}
          onChange={(e) => setCondition(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        >
          <option value="Clear">Clear</option>
          <option value="Heavy Rain">Heavy Rain</option>
          <option value="Rain">Light Rain</option>
          <option value="High Temperature">High Temperature</option>
          <option value="Strong Wind">Strong Wind</option>
          <option value="Cold Weather">Cold Weather</option>
        </select>
        <input
          type="number"
          value={tempC}
          onChange={(e) => setTempC(e.target.value)}
          placeholder="Temperature (°C)"
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        />
        <input
          type="text"
          value={cityQuery}
          onChange={(e) => setCityQuery(e.target.value)}
          placeholder="City for Live Open-Meteo (e.g. Ooty)"
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        />
        <div className="flex gap-2">
          <button
            onClick={handleUpdateManual}
            className="flex-1 px-3 py-2 bg-royal-900 text-white text-xs font-semibold rounded-lg"
          >
            Generate Suggestion
          </button>
          <button
            onClick={handleFetchLive}
            className="px-3 py-2 border border-slate-300 text-slate-700 text-xs font-semibold rounded-lg hover:bg-slate-50"
          >
            Live Open-Meteo
          </button>
        </div>
      </div>

      {advisory && (
        <div className="p-4 rounded-xl bg-sky-50/70 border border-sky-200 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase text-royal-900">
              AWS SAM {advisory.function} ({advisory.execution_mode})
            </span>
            <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-white border border-sky-300 text-royal-900">
              Severity: {advisory.severity} • Outdoor Uncomfortable: {advisory.uncomfortable_outdoor ? "Yes" : "No"}
            </span>
          </div>
          <ul className="list-disc pl-5 text-xs text-slate-700 space-y-1">
            {(advisory.recommendations || []).map((rec: string, idx: number) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>
      )}

      {suggestion && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 space-y-3">
          <div className="text-xs font-bold uppercase text-amber-900">
            Suggested Announcement (Edit &amp; Approve Before Sending)
          </div>
          <textarea
            rows={2}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            className="w-full px-3 py-2 border border-amber-300 rounded-lg text-sm bg-white"
          />
          <button
            onClick={handleApproveBroadcast}
            className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-sm font-semibold rounded-lg"
          >
            Approve &amp; Broadcast Weather Alert
          </button>
        </div>
      )}

      {error && <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg">{error}</div>}
      {statusMsg && <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm rounded-lg">{statusMsg}</div>}

      {history.length > 0 && (
        <div className="pt-4 border-t border-slate-200 space-y-2">
          <div className="text-xs font-bold uppercase text-slate-600">
            Weather Advisory History ({history.length})
          </div>
          <div className="space-y-1.5 max-h-48 overflow-y-auto">
            {history.map((h) => (
              <div key={h.id} className="p-2.5 rounded-lg bg-ivory border border-slate-200 text-xs flex flex-wrap items-center justify-between gap-2">
                <div>
                  <strong>{h.condition}</strong>
                  {h.temperature_c !== null && ` (${h.temperature_c}°C)`}
                  {h.resolved_location && ` — ${h.resolved_location}`} • Severity: <strong>{h.severity}</strong>
                </div>
                <span className="text-slate-500">{new Date(h.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
