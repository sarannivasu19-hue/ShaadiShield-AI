import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Sparkles, Lock, Mail, ArrowLeft, User, Building2, Phone } from "lucide-react";
import { orgApi, setOrgToken } from "../services/api";

export default function OrganizerLoginPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register" | "reset">("login");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [regForm, setRegForm] = useState({
    full_name: "",
    email: "",
    password: "",
    organization_name: "ShaadiShield Events",
    phone: "",
  });

  const [resetEmail, setResetEmail] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [infoMsg, setInfoMsg] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfoMsg("");
    setLoading(true);
    try {
      const res = await orgApi.login(email, password);
      setOrgToken(res.access_token);
      if (res.must_change_password) {
        navigate("/change-password");
      } else {
        navigate(res.role === "ADMIN" ? "/admin" : "/organizer");
      }
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfoMsg("");
    setLoading(true);
    try {
      const res = await orgApi.register(regForm);
      setOrgToken(res.access_token);
      navigate("/organizer");
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleForgot(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfoMsg("");
    try {
      const res = await orgApi.forgotPassword(resetEmail);
      if (res.reset_token) {
        setResetToken(res.reset_token);
        setInfoMsg(`Local demo reset token generated: ${res.reset_token}`);
      } else {
        setInfoMsg(res.message);
      }
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleReset(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfoMsg("");
    try {
      await orgApi.resetPassword(resetToken, newPassword);
      setInfoMsg("Password updated! You can now sign in with your new password.");
      setMode("login");
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <div className="min-h-screen bg-ivory flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
        <div className="bg-royal-900 text-white px-6 py-6 text-center space-y-2">
          <div className="w-12 h-12 rounded-xl bg-gold-500/20 border border-gold-400/50 flex items-center justify-center mx-auto">
            <Sparkles className="w-6 h-6 text-gold-400" />
          </div>
          <h1 className="text-xl font-bold font-serif">ShaadiShield AI</h1>
          <p className="text-xs text-slate-300">Organizer &amp; Platform Portal</p>
        </div>

        <div className="flex border-b border-slate-200 text-xs font-semibold">
          {(
            [
              { id: "login", label: "Sign In" },
              { id: "register", label: "Register" },
              { id: "reset", label: "Reset Password" },
            ] as const
          ).map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => {
                setMode(t.id);
                setError("");
                setInfoMsg("");
              }}
              className={`flex-1 py-2.5 border-b-2 transition ${
                mode === t.id
                  ? "border-royal-900 text-royal-950 bg-ivory/60"
                  : "border-transparent text-slate-500 hover:text-royal-900"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="p-6 space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
              {error}
            </div>
          )}
          {infoMsg && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 break-all">
              {infoMsg}
            </div>
          )}

          {mode === "login" && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email or Username</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="text"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter email or username"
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
                {loading ? "Signing in..." : "Sign In"}
              </button>
            </form>
          )}

          {mode === "register" && (
            <form onSubmit={handleRegister} className="space-y-3">
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  required
                  placeholder="Full Name *"
                  value={regForm.full_name}
                  onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="email"
                  required
                  placeholder="Email Address *"
                  value={regForm.email}
                  onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
              <div className="relative">
                <Building2 className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  required
                  placeholder="Organization / Planner Name"
                  value={regForm.organization_name}
                  onChange={(e) => setRegForm({ ...regForm, organization_name: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
              <div className="relative">
                <Phone className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  placeholder="Phone (optional)"
                  value={regForm.phone}
                  onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="password"
                  required
                  minLength={6}
                  placeholder="Password (min 6 characters) *"
                  value={regForm.password}
                  onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 bg-royal-900 hover:bg-royal-800 text-white font-semibold rounded-lg text-sm"
              >
                {loading ? "Creating Account..." : "Create Organizer Account"}
              </button>
            </form>
          )}

          {mode === "reset" && (
            <div className="space-y-4">
              <form onSubmit={handleForgot} className="space-y-2.5">
                <label className="block text-xs font-semibold text-slate-700">
                  1. Request Password Reset Token
                </label>
                <div className="flex gap-2">
                  <input
                    type="email"
                    required
                    placeholder="Account email"
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                    className="flex-1 px-3 py-2 border rounded-lg text-sm"
                  />
                  <button type="submit" className="px-3 py-2 bg-royal-900 text-white text-xs font-semibold rounded-lg">
                    Request
                  </button>
                </div>
              </form>
              <form onSubmit={handleReset} className="space-y-2.5 pt-2 border-t">
                <label className="block text-xs font-semibold text-slate-700">
                  2. Set New Password
                </label>
                <input
                  required
                  placeholder="Reset Token"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-sm"
                />
                <input
                  type="password"
                  required
                  minLength={6}
                  placeholder="New Password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-sm"
                />
                <button type="submit" className="w-full py-2 bg-gold-500 text-royal-950 font-semibold text-sm rounded-lg">
                  Reset Password
                </button>
              </form>
            </div>
          )}

          <Link
            to="/"
            className="flex items-center justify-center gap-1.5 text-xs text-slate-500 hover:text-royal-900 pt-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Home
          </Link>
        </div>
      </div>
    </div>
  );
}
