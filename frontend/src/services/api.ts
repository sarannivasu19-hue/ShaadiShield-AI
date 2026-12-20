const TOKEN_ORG_KEY = "ss_org_token";
const TOKEN_GUEST_KEY = "ss_guest_token";
const API_BASE = ((import.meta as any).env?.VITE_API_BASE_URL || "")
  .trim()
  .replace(/\/+$/, "")
  .replace(/\/api$/, "");
const WS_BASE = ((import.meta as any).env?.VITE_WS_BASE_URL || "")
  .trim()
  .replace(/\/+$/, "");

export function getApiUrl(path: string) {
  if (
    !API_BASE ||
    path.startsWith("http://") ||
    path.startsWith("https://") ||
    path.startsWith("data:")
  ) {
    return path;
  }
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

export function getWsUrl(path: string): string | null {
  if (WS_BASE) {
    return `${WS_BASE}${path.startsWith("/") ? path : `/${path}`}`;
  }
  if (API_BASE) {
    // Vercel serverless functions do not support persistent WebSockets; use polling fallback.
    if (API_BASE.includes(".vercel.app")) {
      return null;
    }
    const wsBase = API_BASE.replace(/^http:/, "ws:").replace(/^https:/, "wss:");
    return `${wsBase}${path.startsWith("/") ? path : `/${path}`}`;
  }
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}${path.startsWith("/") ? path : `/${path}`}`;
}

export function getOrgToken() {
  return localStorage.getItem(TOKEN_ORG_KEY) || "";
}
export function setOrgToken(token: string) {
  if (token) localStorage.setItem(TOKEN_ORG_KEY, token);
  else localStorage.removeItem(TOKEN_ORG_KEY);
}

export function getGuestToken() {
  return localStorage.getItem(TOKEN_GUEST_KEY) || "";
}
export function setGuestToken(token: string) {
  if (token) localStorage.setItem(TOKEN_GUEST_KEY, token);
  else localStorage.removeItem(TOKEN_GUEST_KEY);
}

async function req<T = any>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
  }
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(getApiUrl(path), { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const orgApi = {
  login: (email: string, password: string) =>
    req("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    organization_name: string;
    phone?: string;
  }) => req("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  logout: () => req("/api/auth/logout", { method: "POST" }, getOrgToken()),
  forgotPassword: (email: string) =>
    req("/api/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) }),
  resetPassword: (token: string, new_password: string) =>
    req("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password }) }),
  changePassword: (current_password: string, new_password: string) =>
    req(
      "/api/auth/change-password",
      { method: "POST", body: JSON.stringify({ current_password, new_password }) },
      getOrgToken()
    ),
  me: () => req("/api/auth/me", {}, getOrgToken()),
  listEvents: () => req("/api/events", {}, getOrgToken()),
  createEvent: (payload: any) =>
    req("/api/events", { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  updateEvent: (id: string, payload: any) =>
    req(`/api/events/${id}`, { method: "PUT", body: JSON.stringify(payload) }, getOrgToken()),
  deleteEvent: (id: string) =>
    req(`/api/events/${id}`, { method: "DELETE" }, getOrgToken()),
  eventSummary: (id: string) => req(`/api/events/${id}/summary`, {}, getOrgToken()),
  fetchQrBlob: async (id: string) => {
    const res = await fetch(getApiUrl(`/api/events/${id}/qr`), {
      headers: { Authorization: `Bearer ${getOrgToken()}` },
    });
    if (!res.ok) throw new Error("Unable to generate QR code");
    return res.blob();
  },
  listInvitations: (id: string) => req(`/api/events/${id}/invitations`, {}, getOrgToken()),
  addInvitation: (id: string, payload: any) =>
    req(`/api/events/${id}/invitations`, { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  listGuests: (id: string, search = "") =>
    req(`/api/events/${id}/guests?search=${encodeURIComponent(search)}`, {}, getOrgToken()),
  updateGuest: (eventId: string, guestId: string, payload: any) =>
    req(`/api/events/${eventId}/guests/${guestId}`, { method: "PUT", body: JSON.stringify(payload) }, getOrgToken()),
  deleteGuest: (eventId: string, guestId: string) =>
    req(`/api/events/${eventId}/guests/${guestId}`, { method: "DELETE" }, getOrgToken()),
  cancelGuest: (eventId: string, guestId: string) =>
    req(`/api/events/${eventId}/guests/${guestId}/cancel`, { method: "POST" }, getOrgToken()),
  seatingMap: (id: string) => req(`/api/events/${id}/seating`, {}, getOrgToken()),
  reassignSeat: (eventId: string, assignmentId: string, targetSeatId: string) =>
    req(
      `/api/events/${eventId}/seating/reassign`,
      {
        method: "POST",
        body: JSON.stringify({ assignment_id: assignmentId, target_seat_id: targetSeatId }),
      },
      getOrgToken()
    ),
  listAnnouncements: (id: string) => req(`/api/events/${id}/announcements`, {}, getOrgToken()),
  previewAnnouncement: (id: string, message_template: string) =>
    req(
      `/api/events/${id}/announcements/preview`,
      { method: "POST", body: JSON.stringify({ message_template }) },
      getOrgToken()
    ),
  broadcastAnnouncement: (id: string, payload: any) =>
    req(`/api/events/${id}/announcements`, { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  uploadVoice: (eventId: string, formData: FormData) =>
    req(`/api/events/${eventId}/voice-announcements`, { method: "POST", body: formData }, getOrgToken()),
  translateAnnouncement: (eventId: string, annId: string, target_language: string, manual_translation?: string) =>
    req(
      `/api/events/${eventId}/announcements/${annId}/translate`,
      { method: "POST", body: JSON.stringify({ target_language, manual_translation }) },
      getOrgToken()
    ),
  weatherHistory: (eventId: string) =>
    req(`/api/events/${eventId}/weather/history`, {}, getOrgToken()),
  updateWeather: (eventId: string, condition: string, temperature_c: number | null) =>
    req(
      `/api/events/${eventId}/weather`,
      { method: "POST", body: JSON.stringify({ condition, temperature_c, source: "manual_entry" }) },
      getOrgToken()
    ),
  fetchLiveWeather: (eventId: string, cityOrLat: string | number, lon?: number) =>
    req(
      `/api/events/${eventId}/weather/live`,
      {
        method: "POST",
        body: JSON.stringify(
          typeof cityOrLat === "string"
            ? { city: cityOrLat }
            : { latitude: cityOrLat, longitude: lon }
        ),
      },
      getOrgToken()
    ),
  attendance: (eventId: string, search = "") =>
    req(`/api/events/${eventId}/attendance?search=${encodeURIComponent(search)}`, {}, getOrgToken()),
  checkIn: (eventId: string, guestId: string) =>
    req(`/api/events/${eventId}/attendance/${guestId}/checkin`, { method: "POST", body: JSON.stringify({}) }, getOrgToken()),
  auditLogs: (eventId: string) => req(`/api/events/${eventId}/audit-logs`, {}, getOrgToken()),
  updateWelcomeConfig: (eventId: string, auto_welcome_enabled: boolean, common_welcome_message: string) =>
    req(
      `/api/events/${eventId}/welcome-config`,
      {
        method: "PUT",
        body: JSON.stringify({ auto_welcome_enabled, common_welcome_message }),
      },
      getOrgToken()
    ),
  listInbox: (eventId: string) => req(`/api/events/${eventId}/messages`, {}, getOrgToken()),
  getConversation: (eventId: string, conversationId: string) =>
    req(`/api/events/${eventId}/messages/${conversationId}`, {}, getOrgToken()),
  replyConversation: (eventId: string, conversationId: string, message_text: string) =>
    req(
      `/api/events/${eventId}/messages/${conversationId}/reply`,
      { method: "POST", body: JSON.stringify({ message_text }) },
      getOrgToken()
    ),
  markConversationRead: (eventId: string, conversationId: string) =>
    req(`/api/events/${eventId}/messages/${conversationId}/read`, { method: "POST" }, getOrgToken()),

  // Thank You & Winter Experience Recommendations
  getThankYouWinter: (eventId: string) =>
    req(`/api/events/${eventId}/thank-you-winter`, {}, getOrgToken()),
  createThankYou: (eventId: string, payload: any) =>
    req(`/api/events/${eventId}/thank-you`, { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  updateThankYou: (eventId: string, messageId: string, payload: any) =>
    req(`/api/events/${eventId}/thank-you/${messageId}`, { method: "PUT", body: JSON.stringify(payload) }, getOrgToken()),
  sendThankYou: (eventId: string, messageId: string, payload: { send_now: boolean; scheduled_for?: string | null }) =>
    req(`/api/events/${eventId}/thank-you/${messageId}/send`, { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  uploadThankYouWinterPhoto: (eventId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<{ photo_url: string; filename: string }>(
      `/api/events/${eventId}/thank-you-winter/upload-photo`,
      { method: "POST", body: fd },
      getOrgToken()
    );
  },
  createWinterRecommendation: (eventId: string, payload: any) =>
    req(`/api/events/${eventId}/winter-recommendations`, { method: "POST", body: JSON.stringify(payload) }, getOrgToken()),
  updateWinterRecommendation: (eventId: string, recId: string, payload: any) =>
    req(`/api/events/${eventId}/winter-recommendations/${recId}`, { method: "PUT", body: JSON.stringify(payload) }, getOrgToken()),
  deleteWinterRecommendation: (eventId: string, recId: string) =>
    req(`/api/events/${eventId}/winter-recommendations/${recId}`, { method: "DELETE" }, getOrgToken()),
};

export const adminApi = {
  overview: () => req("/api/admin/overview", {}, getOrgToken()),
  updateAccountStatus: (orgId: string, is_active: boolean) =>
    req(
      `/api/admin/organizers/${orgId}/status`,
      { method: "PATCH", body: JSON.stringify({ is_active }) },
      getOrgToken()
    ),
};

export const guestApi = {
  eventInfo: (eventId: string, token: string) =>
    req(`/api/public/events/${eventId}?token=${encodeURIComponent(token)}`),
  register: (eventId: string, token: string, payload: any) =>
    req(`/api/public/events/${eventId}/register?token=${encodeURIComponent(token)}`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  dashboard: () => req("/api/guest/dashboard", {}, getGuestToken()),
  announcements: () => req("/api/guest/announcements", {}, getGuestToken()),
  markRead: (notificationId: string) =>
    req(`/api/guest/notifications/${notificationId}/read`, { method: "POST" }, getGuestToken()),
  getChat: () => req("/api/guest/chat", {}, getGuestToken()),
  sendChat: (message_text: string) =>
    req("/api/guest/chat", { method: "POST", body: JSON.stringify({ message_text }) }, getGuestToken()),
  thankYouWinter: () => req("/api/guest/thank-you-winter", {}, getGuestToken()),
  markThankYouRead: (deliveryId: string) =>
    req(`/api/guest/thank-you/${deliveryId}/read`, { method: "POST" }, getGuestToken()),
};
