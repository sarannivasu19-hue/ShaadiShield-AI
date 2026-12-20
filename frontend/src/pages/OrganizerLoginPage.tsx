import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Sparkles, Lock, Mail, ArrowLeft } from "lucide-react";
import { orgApi, setOrgToken } from "../services/api";

export default function OrganizerLoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("organizer@shaadishield.com");
  const [password, setPassword] = useState("Demo@12345");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await orgApi.login(email, password);
      setOrgToken(res.access_token);
      navigate("/organizer");
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-ivory flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
        <div className="bg-royal-900 text-white px-6 py-6 text-center space-y-2">
          <div className="w-12 h-12 rounded-xl bg-gold-500/20 border border-gold-400/50 flex items-center justify-center mx-auto">
            <Sparkles className="w-6 h-6 text-gold-400" />
          </div>
          <h1 className="text-xl font-bold">ShaadiShield AI</h1>
          <p className="text-xs text-slate-300">Organizer Command Center Sign In</p>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-900">
            <strong>Demo Organizer Credentials:</strong>
            <div className="mt-1 font-mono">organizer@shaadishield.com / Demo@12345</div>
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-royal-700 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-royal-900 hover:bg-royal-800 text-white font-semibold rounded-lg text-sm transition disabled:opacity-50"
          >
            {loading ? "Signing in..." : "Sign In to Organizer Dashboard"}
          </button>

          <Link
            to="/"
            className="flex items-center justify-center gap-1.5 text-xs text-slate-500 hover:text-royal-900 pt-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Home
          </Link>
        </form>
      </div>
    </div>
  );
}
