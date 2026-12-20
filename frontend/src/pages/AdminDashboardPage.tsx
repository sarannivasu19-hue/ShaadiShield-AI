import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Activity, Cloud, LogOut, ShieldCheck, Sparkles, Users } from "lucide-react";
import { adminApi, getOrgToken, orgApi, setOrgToken } from "../services/api";

export default function AdminDashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");

  const loadOverview = useCallback(async () => {
    try {
      const res = await adminApi.overview();
      setData(res);
    } catch (err: any) {
      if (err.message?.includes("Password change required")) {
        navigate("/change-password");
        return;
      }
      setError(err.message || "Administrator access required");
    }
  }, [navigate]);

  useEffect(() => {
    if (!getOrgToken()) {
      navigate("/organizer/login");
      return;
    }
    loadOverview();
  }, [loadOverview, navigate]);

  async function toggleStatus(orgId: string, nextActive: boolean) {
    setError("");
    try {
      await adminApi.updateAccountStatus(orgId, nextActive);
      loadOverview();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleSignOut() {
    try {
      await orgApi.logout();
    } catch {
      // ignore
    }
    setOrgToken("");
    navigate("/organizer/login");
  }

  return (
    <div className="min-h-screen bg-ivory">
      <header className="bg-royal-950 text-white px-6 py-4 flex items-center justify-between border-b border-gold-500/30">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-gold-500/20 border border-gold-400/50 flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-gold-400" />
          </div>
          <div>
            <h1 className="font-bold text-base font-serif">ShaadiShield AI — Platform Administration</h1>
            <p className="text-xs text-slate-300">Users, Events, System Health &amp; AWS Adapter Status</p>
          </div>
        </div>
        <button
          onClick={handleSignOut}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold"
        >
          <LogOut className="w-3.5 h-3.5" /> Sign Out
        </button>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {error && (
          <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
            {error}
          </div>
        )}

        {data && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
              {[
                { label: "Total Users", val: data.stats.total_users },
                { label: "Organizers", val: data.stats.total_organizers },
                { label: "Events", val: data.stats.total_events },
                { label: "Total Guests", val: data.stats.total_guests },
                { label: "Announcements", val: data.stats.total_announcements },
                { label: "System Health", val: data.system_health.status.toUpperCase() },
              ].map((c) => (
                <div key={c.label} className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-xs text-slate-500">{c.label}</div>
                  <div className="text-2xl font-bold text-royal-950 mt-1">{c.val}</div>
                </div>
              ))}
            </div>

            {/* AWS Integration Status */}
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h2 className="text-base font-bold text-royal-950 font-serif flex items-center gap-2">
                <Cloud className="w-4 h-4 text-sky-600" /> AWS Adapter &amp; Infrastructure Status
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                {[
                  { label: "Cognito Auth", item: data.aws_status.cognito },
                  { label: "DynamoDB", item: data.aws_status.dynamodb },
                  { label: "S3 Storage", item: data.aws_status.s3_storage },
                  { label: "Lambda WinterAdvisory", item: data.aws_status.lambda_winter_advisory },
                  { label: "SQS Queue", item: data.aws_status.sqs_queue },
                  { label: "SNS Notifications", item: data.aws_status.sns_notifications },
                  { label: "CloudWatch Logs", item: data.aws_status.cloudwatch },
                ].map((svc) => (
                  <div key={svc.label} className="p-3 rounded-xl bg-ivory border space-y-1">
                    <div className="flex items-center justify-between">
                      <strong>{svc.label}</strong>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          svc.item?.connected
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-slate-200 text-slate-700"
                        }`}
                      >
                        {svc.item?.connected ? "AWS CONNECTED" : "LOCAL MODE"}
                      </span>
                    </div>
                    <div className="text-slate-600">{svc.item?.provider || svc.item?.mode}</div>
                    {svc.item?.reason && (
                      <div className="text-[11px] text-slate-500">{svc.item.reason}</div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Organizers & Account Management */}
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3 overflow-x-auto">
              <h2 className="text-base font-bold text-royal-950 font-serif flex items-center gap-2">
                <Users className="w-4 h-4 text-royal-900" /> Registered Organizers &amp; Administrators
              </h2>
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
                  <tr>
                    <th className="py-2 px-3">ID</th>
                    <th className="py-2 px-3">Name</th>
                    <th className="py-2 px-3">Email</th>
                    <th className="py-2 px-3">Role</th>
                    <th className="py-2 px-3">Status</th>
                    <th className="py-2 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {data.organizers.map((o: any) => (
                    <tr key={o.id}>
                      <td className="py-2 px-3 font-mono text-xs">{o.id}</td>
                      <td className="py-2 px-3 font-medium">{o.full_name}</td>
                      <td className="py-2 px-3 text-slate-600">{o.email}</td>
                      <td className="py-2 px-3 text-xs font-bold">{o.role}</td>
                      <td className="py-2 px-3 text-xs">
                        <span className={o.is_active ? "text-emerald-700 font-semibold" : "text-rose-700 font-semibold"}>
                          {o.is_active ? "ACTIVE" : "DEACTIVATED"}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-right">
                        {o.role !== "ADMIN" && (
                          <button
                            onClick={() => toggleStatus(o.id, !o.is_active)}
                            className={`px-3 py-1 rounded text-xs font-semibold ${
                              o.is_active
                                ? "bg-rose-50 text-rose-700 border border-rose-200"
                                : "bg-emerald-50 text-emerald-700 border border-emerald-200"
                            }`}
                          >
                            {o.is_active ? "Deactivate" : "Activate"}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Events & Recent Activity */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                <h2 className="text-base font-bold text-royal-950 font-serif flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-gold-600" /> Platform Events ({data.events.length})
                </h2>
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {data.events.map((e: any) => (
                    <div key={e.id} className="p-3 rounded-xl bg-ivory border text-xs">
                      <div className="font-bold text-royal-950">{e.name} ({e.id})</div>
                      <div className="text-slate-600">{e.event_date} • {e.venue_name} • Capacity: {e.total_capacity}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
                <h2 className="text-base font-bold text-royal-950 font-serif flex items-center gap-2">
                  <Activity className="w-4 h-4 text-royal-900" /> Recent Platform Activity
                </h2>
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {data.recent_activity.map((l: any) => (
                    <div key={l.id} className="p-2.5 rounded-lg bg-slate-50 border text-xs">
                      <strong className="text-royal-900">{l.action}</strong> ({l.actor_type}) — {l.details}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
