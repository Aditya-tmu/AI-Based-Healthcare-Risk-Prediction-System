import React, { useEffect, useState } from "react";
import { LazyMotion, domAnimation } from "framer-motion";
import { api } from "./lib/api";
import { isSupabaseConfigured, supabase } from "./lib/supabase";
import { I18nProvider, useI18n } from "./i18n/I18nContext";
import { AppShell } from "./components/AppShell";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { NewCheckPage } from "./pages/NewCheckPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ModelFactsPage } from "./pages/ModelFactsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ResultView } from "./pages/ResultView";

function SparkersAppInner() {
  const { lang, setLang } = useI18n();
  const [route, setRoute] = useState("landing");
  const [session, setSession] = useState(null);
  const [models, setModels] = useState([]);
  const [initialModelKey, setInitialModelKey] = useState(null);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [backendReachable, setBackendReachable] = useState(true);
  const [isOffline, setIsOffline] = useState(
    typeof navigator !== "undefined" ? !navigator.onLine : false
  );
  const [themeChoice, setThemeChoice] = useState(() => {
    return localStorage.getItem("sparkers_theme") || "light";
  });

  // Console signature (UI/UX Section 11)
  useEffect(() => {
    console.log(
      "%cSparkers — built by Aditya Kumar & Akshat Saxena",
      "color:#0B7270;font-weight:600;font-size:12px;"
    );
  }, []);

  // Theme management (light / dark / system)
  const resolvedTheme =
    themeChoice === "system"
      ? typeof window !== "undefined" &&
        window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light"
      : themeChoice;

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", resolvedTheme);
    localStorage.setItem("sparkers_theme", themeChoice);
  }, [themeChoice, resolvedTheme]);

  // Online/offline listener
  useEffect(() => {
    const onOnline = () => setIsOffline(false);
    const onOffline = () => setIsOffline(true);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  // Supabase auth subscription
  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session || null);
    });
    const { data: listener } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession || null);
    });
    return () => listener?.subscription?.unsubscribe();
  }, []);

  // Fetch model cards from backend once
  useEffect(() => {
    api
      .listModels()
      .then((res) => {
        setModels(res.models || []);
        setBackendReachable(true);
      })
      .catch(() => {
        setBackendReachable(false);
      });
  }, []);

  const token = session?.access_token || null;

  const navigate = (nextRoute) => {
    setSelectedAssessment(null);
    if (nextRoute !== "check") setInitialModelKey(null);
    setRoute(nextRoute);
    window.scrollTo({ top: 0, behavior: "auto" });
  };

  const handleStartCheck = (modelKey = null) => {
    setInitialModelKey(modelKey);
    setSelectedAssessment(null);
    setRoute("check");
    window.scrollTo({ top: 0, behavior: "auto" });
  };

  const handleOpenAssessment = (row) => {
    setSelectedAssessment(row);
    setRoute("detail");
    window.scrollTo({ top: 0, behavior: "auto" });
  };

  const handleSignOut = async () => {
    if (supabase) await supabase.auth.signOut();
    setSession(null);
    navigate("landing");
  };

  if (route === "landing") {
    return (
      <LandingPage
        models={models}
        onStartCheck={() => handleStartCheck()}
        onNavigate={navigate}
        lang={lang}
        setLang={setLang}
      />
    );
  }

  return (
    <AppShell
      route={route}
      navigate={navigate}
      user={session?.user || null}
      onSignOut={handleSignOut}
      theme={resolvedTheme}
      onToggleTheme={() => setThemeChoice(resolvedTheme === "dark" ? "light" : "dark")}
      isOffline={isOffline}
      backendReachable={backendReachable}
    >
      {route === "auth" && (
        <AuthPage
          onSuccess={(s) => {
            setSession(s);
            navigate("dashboard");
          }}
          onNavigate={navigate}
        />
      )}

      {route === "dashboard" && (
        <DashboardPage
          token={token}
          onStartCheck={handleStartCheck}
          onOpenAssessment={handleOpenAssessment}
          onNavigate={navigate}
        />
      )}

      {route === "check" && (
        <NewCheckPage
          models={models}
          initialModelKey={initialModelKey}
          token={token}
          onDone={() => navigate("dashboard")}
        />
      )}

      {route === "history" && (
        <HistoryPage
          token={token}
          models={models}
          onOpenAssessment={handleOpenAssessment}
          onRequireAuth={() => navigate("auth")}
        />
      )}

      {route === "detail" && selectedAssessment && (
        <ResultView
          result={{
            ...selectedAssessment,
            assessment_id: selectedAssessment.id,
            top_factors: selectedAssessment.top_factors || [],
            all_factors: selectedAssessment.top_factors || [],
            abnormal_flags: [],
            reliability_reasons: [],
            thresholds:
              models.find((m) => m.model_key === selectedAssessment.model_key)?.thresholds || {
                low_cutoff: 0.3,
                high_cutoff: 0.6,
              },
            saved: true,
          }}
          modelCard={models.find((m) => m.model_key === selectedAssessment.model_key)}
          inputValues={selectedAssessment.input_values || {}}
          token={token}
          onBackToDashboard={() => navigate("history")}
        />
      )}

      {route === "facts" && <ModelFactsPage models={models} />}

      {route === "settings" && (
        <SettingsPage
          token={token}
          themeChoice={themeChoice}
          onChangeTheme={setThemeChoice}
          onAccountErased={handleSignOut}
          onRequireAuth={() => navigate("auth")}
        />
      )}
    </AppShell>
  );
}

export default function App() {
  return (
    <LazyMotion features={domAnimation}>
      <I18nProvider>
        <SparkersAppInner />
      </I18nProvider>
    </LazyMotion>
  );
}
