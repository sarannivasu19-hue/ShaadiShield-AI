import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, QrCode, Users, Mic, CloudRain, ShieldCheck, ArrowRight } from "lucide-react";
import { getApiUrl } from "../services/api";

export default function LandingPage() {
  const [appMode, setAppMode] = useState<string>("production");

  useEffect(() => {
    fetch(getApiUrl("/api/health"))
      .then((r) => r.json())
      .then((d) => {
        if (d?.app_mode) setAppMode(d.app_mode);
      })
      .catch(() => {});
  }, []);

  const isDemo = appMode === "local_demo";
  return (
    <div className="min-h-screen bg-ivory flex flex-col">
      <header className="bg-royal-900 text-white border-b border-royal-800">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gold-500/20 border border-gold-400/50 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-gold-400" />
            </div>
            <div>
              <div className="text-lg font-bold tracking-tight">ShaadiShield AI</div>
              <div className="text-[11px] text-gold-400/90">Smart Wedding Guest Platform</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {isDemo && (
              <Link
                to="/register/EVT1001?token=evt1001-arun-priya-demo"
                className="hidden sm:inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-gold-400/40 text-gold-400 hover:bg-royal-800 text-sm font-medium transition"
              >
                <QrCode className="w-4 h-4" />
                Try Guest QR Registration (Demo)
              </Link>
            )}
            <Link
              to="/organizer/login"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gold-500 hover:bg-gold-400 text-royal-950 text-sm font-semibold transition"
            >
              Organizer Login
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto px-6 py-16">
        <div className="text-center max-w-3xl mx-auto space-y-5">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-royal-900/5 border border-royal-900/15 text-royal-900 text-xs font-semibold">
            <ShieldCheck className="w-3.5 h-3.5 text-gold-600" />
            {isDemo ? "Local Demo Mode Active • Winter & Festive Wedding Platform" : "Production Platform • Winter & Festive Wedding Management"}
          </span>
          <h1 className="text-4xl sm:text-5xl font-bold text-royal-950 tracking-tight leading-tight">
            One Event QR. Automatic Seating.{" "}
            <span className="text-gold-600">Instant Broadcasts.</span>
          </h1>
          <p className="text-base sm:text-lg text-slate-600">
            ShaadiShield AI lets one wedding organizer coordinate hundreds of guests simultaneously with single-QR registration, atomic individual seat allocation, personalized welcome broadcasts, voice announcements, multilingual translation, and weather alerts.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <Link
              to="/organizer/login"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-royal-900 hover:bg-royal-800 text-white font-semibold shadow-sm transition"
            >
              Open Organizer Dashboard
              <ArrowRight className="w-4 h-4" />
            </Link>
            {isDemo && (
              <Link
                to="/register/EVT1001?token=evt1001-arun-priya-demo"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-white hover:bg-slate-50 border border-slate-300 text-royal-900 font-semibold shadow-sm transition"
              >
                <QrCode className="w-4 h-4 text-gold-600" />
                Preview Guest QR Page (Arun &amp; Priya Demo)
              </Link>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 mt-16">
          {[
            {
              icon: QrCode,
              title: "Single Event QR Code",
              desc: "Generate one unique QR code for the entire wedding. Guests scan once, register attendees, and get their personal token.",
            },
            {
              icon: Users,
              title: "Automatic Seat Allocation",
              desc: "Concurrency-safe algorithm assigns consecutive individual seats at the same table with zero double bookings.",
            },
            {
              icon: Mic,
              title: "Voice & Live Broadcasts",
              desc: "Record browser audio announcements, edit transcripts, translate to Tamil/Hindi, and push live via WebSockets.",
            },
            {
              icon: CloudRain,
              title: "Weather Alerts & Check-In",
              desc: "Approve weather-triggered indoor hall advisories and track invited, confirmed, and checked-in attendance live.",
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm">
                <div className="w-10 h-10 rounded-xl bg-royal-900/5 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5 text-royal-900" />
                </div>
                <h3 className="font-bold text-royal-950 mb-1.5">{f.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
