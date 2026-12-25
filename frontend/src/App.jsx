/**
 * App — root component with ErrorBoundary, lazy-loaded routes, and auth guards.
 */

import { Suspense, lazy } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext.jsx";
import ErrorBoundary from "./components/ErrorBoundary.jsx";
import MainLayout from "./components/layout/MainLayout.jsx";

const LoginPage = lazy(() => import("./pages/LoginPage.jsx"));
const RegisterPage = lazy(() => import("./pages/RegisterPage.jsx"));
const ForgotPasswordPage = lazy(() => import("./pages/ForgotPasswordPage.jsx"));
const ResetPasswordPage = lazy(() => import("./pages/ResetPasswordPage.jsx"));
const PrivacyPage = lazy(() => import("./pages/PrivacyPage.jsx"));
const DashboardPage = lazy(() => import("./pages/DashboardPage.jsx"));
const TasksPage = lazy(() => import("./pages/TasksPage.jsx"));
const GoalsPage = lazy(() => import("./pages/GoalsPage.jsx"));
const SchedulePage = lazy(() => import("./pages/SchedulePage.jsx"));
const AssistantPage = lazy(() => import("./pages/AssistantPage.jsx"));
const ToolsPage = lazy(() => import("./pages/ToolsPage.jsx"));
const SettingsPage = lazy(() => import("./pages/SettingsPage.jsx"));

function RouteFallback() {
  return (
    <div className="loading-screen">
      <img src="/assets/icons/tomato.png" className="px px-lg loading-spin" alt="" />
      <p>Loading...</p>
    </div>
  );
}

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <RouteFallback />;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function PublicRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (user) return <Navigate to="/" replace />;
  return children;
}

const VALID_SCENES = new Set(["ramen_shop", "cozy_study_room", "moonlit_garden", "rainy_rooftop"]);

function AppContent() {
  const storedScene = localStorage.getItem("scene");
  const scene = VALID_SCENES.has(storedScene) ? storedScene : "ramen_shop";

  return (
    <>
      <div
        className="scene-bg"
        style={{
          backgroundImage: `url(/assets/backgrounds/${scene}.webp)`,
        }}
      />
      <Suspense fallback={<RouteFallback />}>
        <Routes>
          <Route
            path="/login"
            element={
              <PublicRoute>
                <LoginPage />
              </PublicRoute>
            }
          />
          <Route
            path="/register"
            element={
              <PublicRoute>
                <RegisterPage />
              </PublicRoute>
            }
          />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/privacy" element={<PrivacyPage />} />

          <Route
            element={
              <ProtectedRoute>
                <MainLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="tasks" element={<TasksPage />} />
            <Route path="goals" element={<GoalsPage />} />
            <Route path="schedule" element={<SchedulePage />} />
            <Route path="assistant" element={<AssistantPage />} />
            <Route path="tools" element={<ToolsPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <AppContent />
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
