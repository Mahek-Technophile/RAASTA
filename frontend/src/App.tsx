import { useEffect, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { LogoMark } from "./components/Logo";
import { SessionGate } from "./components/SessionGate";
import { useApp } from "./context/AppContext";
import { AppShell } from "./layouts/AppShell";
import { DemoPage } from "./pages/DemoPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { DraftPage } from "./pages/DraftPage";
import { LandingPage } from "./pages/LandingPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ReadinessPage } from "./pages/ReadinessPage";
import { RoutePage } from "./pages/RoutePage";
import { SourcesPage } from "./pages/SourcesPage";
import { VoiceWorkspacePage } from "./pages/VoiceWorkspacePage";

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" as ScrollBehavior });
  }, [pathname]);
  return null;
}

/** Workspace pages that need an active session/business profile. */
function GatedPage({ children }: { children: ReactNode }) {
  const { detail } = useApp();
  return (
    <AppShell>
      <SessionGate />
      {detail ? children : null}
    </AppShell>
  );
}

export function App() {
  const { booting } = useApp();

  if (booting) {
    return (
      <div className="paper-grid flex min-h-screen flex-col items-center justify-center bg-sand-50 px-6 text-center">
        <div className="animate-float">
          <LogoMark className="h-16 w-16" />
        </div>
        <p className="mt-6 font-display text-3xl font-semibold tracking-tight text-ink-950">RAASTA</p>
        <p className="mt-1.5 text-sm text-ink-500">Opening your regulatory workspace…</p>
        <span className="mt-5 h-1 w-32 overflow-hidden rounded-full bg-ink-200">
          <span className="block h-full w-1/2 animate-route-dash rounded-full bg-teal-500" />
        </span>
      </div>
    );
  }

  return (
    <>
      <ScrollToTop />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/workspace" element={<GatedPage><VoiceWorkspacePage /></GatedPage>} />
        <Route path="/profile" element={<GatedPage><ProfilePage /></GatedPage>} />
        <Route path="/route" element={<GatedPage><RoutePage /></GatedPage>} />
        <Route path="/documents" element={<GatedPage><DocumentsPage /></GatedPage>} />
        <Route path="/draft" element={<GatedPage><DraftPage /></GatedPage>} />
        <Route path="/readiness" element={<GatedPage><ReadinessPage /></GatedPage>} />
        <Route path="/sources" element={<AppShell><SourcesPage /></AppShell>} />
        <Route path="/demo" element={<AppShell><DemoPage /></AppShell>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

export default App;
