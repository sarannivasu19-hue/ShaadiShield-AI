import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import LandingPage from "./pages/LandingPage";
import OrganizerLoginPage from "./pages/OrganizerLoginPage";
import OrganizerDashboard from "./pages/OrganizerDashboard";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import ChangePasswordPage from "./pages/ChangePasswordPage";
import GuestRegisterPage from "./pages/GuestRegisterPage";
import GuestDashboardPage from "./pages/GuestDashboardPage";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/organizer/login" element={<OrganizerLoginPage />} />
      <Route path="/organizer" element={<OrganizerDashboard />} />
      <Route path="/admin" element={<AdminDashboardPage />} />
      <Route path="/change-password" element={<ChangePasswordPage />} />
      <Route path="/register/:eventId" element={<GuestRegisterPage />} />
      <Route path="/guest" element={<GuestDashboardPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
