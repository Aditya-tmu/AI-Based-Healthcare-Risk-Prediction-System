import React from "react";
import { LayoutGrid, FilePlus2, History, BookOpen, Settings, LogOut, Sun, Moon } from "lucide-react";
import { SparkersMark } from "./OrganGlyphs";
import { useI18n } from "../i18n/I18nContext";

export function AppShell({
  route,
  navigate,
  user,
  onSignOut,
  theme,
  onToggleTheme,
  isOffline,
  backendReachable,
  children,
}) {
  const { lang, setLang, t } = useI18n();

  const navItems = [
    { key: "dashboard", label: t.nav.dashboard, icon: LayoutGrid },
    { key: "check", label: t.nav.newCheck, icon: FilePlus2 },
    { key: "history", label: t.nav.history, icon: History },
    { key: "facts", label: t.nav.modelFacts, icon: BookOpen },
    { key: "settings", label: t.nav.settings, icon: Settings },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      {/* Offline or backend unreachable banners */}
      {isOffline && (
        <div
          role="status"
          className="no-print bg-[var(--paper-2)] hairline-b px-4 py-2 text-xs text-center font-mono-num"
          style={{ color: "var(--risk-mid)" }}
        >
          {t.states.offlineBanner}
        </div>
      )}
      {!backendReachable && (
        <div
          role="status"
          className="no-print bg-[var(--paper-2)] hairline-b px-4 py-2 text-xs text-center font-mono-num"
          style={{ color: "var(--risk-high)" }}
        >
          {t.states.backendDown}
        </div>
      )}

      {/* Desktop / Tablet Top Navigation */}
      <header className="no-print sticky top-0 z-30 bg-[var(--paper)]/95 backdrop-blur-xs hairline-b">
        <div className="max-w-[1200px] mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <button
            type="button"
            onClick={() => navigate("landing")}
            className="flex items-center gap-2 text-left cursor-pointer"
          >
            <SparkersMark className="w-7 h-5 text-[var(--brand)]" />
            <span className="font-display text-lg font-semibold text-[var(--ink)]">{t.brand}</span>
          </button>

          <nav className="hidden sm:flex items-center gap-1" aria-label="Primary">
            {navItems.map((item) => {
              const active = route === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => navigate(item.key)}
                  className={`px-3 py-1.5 text-sm rounded transition-colors cursor-pointer ${
                    active
                      ? "text-[var(--brand)] font-medium underline underline-offset-8 decoration-2"
                      : "text-[var(--ink-2)] hover:text-[var(--ink)]"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="font-mono-num text-xs px-2 py-1 border border-[var(--rule)] rounded-sm hover:border-[var(--brand)] cursor-pointer min-h-[36px]"
              aria-label="Toggle language between English and Hindi"
            >
              <span className={lang === "en" ? "font-semibold text-[var(--brand)]" : "text-[var(--ink-2)]"}>
                EN
              </span>
              <span className="mx-1 text-[var(--rule)]">|</span>
              <span className={lang === "hi" ? "font-semibold text-[var(--brand)]" : "text-[var(--ink-2)]"}>
                हिं
              </span>
            </button>

            <button
              type="button"
              onClick={onToggleTheme}
              aria-label="Toggle colour theme"
              className="p-2 border border-[var(--rule)] rounded-sm text-[var(--ink-2)] hover:text-[var(--ink)] cursor-pointer min-w-[36px] min-h-[36px] flex items-center justify-center"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>

            {user ? (
              <button
                type="button"
                onClick={onSignOut}
                title={t.nav.signOut}
                className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 border border-[var(--rule)] rounded-sm text-[var(--ink-2)] hover:text-[var(--ink)] cursor-pointer min-h-[36px]"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span className="hidden md:inline">{t.nav.signOut}</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={() => navigate("auth")}
                className="text-xs px-3 py-1.5 bg-[var(--brand)] text-white rounded-sm font-medium cursor-pointer min-h-[36px]"
              >
                {t.nav.signIn}
              </button>
            )}
          </div>
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-[1200px] w-full mx-auto px-4 sm:px-6 py-8 pb-24 sm:pb-12">
        {children}
      </main>

      {/* Footer */}
      <footer className="no-print hairline-t bg-[var(--paper-2)] py-6 px-4 sm:px-6 mb-14 sm:mb-0">
        <div className="max-w-[1200px] mx-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs text-[var(--ink-2)]">
          <p>{t.footer.disclaimer}</p>
          <p className="font-mono-num">{t.footer.credits}</p>
        </div>
      </footer>

      {/* Mobile Bottom Navigation */}
      <nav
        className="no-print sm:hidden fixed bottom-0 inset-x-0 z-30 bg-[var(--paper-2)] hairline-t flex justify-around py-1.5"
        aria-label="Mobile Navigation"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = route === item.key;
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => navigate(item.key)}
              className={`flex flex-col items-center justify-center min-w-[56px] min-h-[44px] text-[11px] cursor-pointer ${
                active ? "text-[var(--brand)] font-medium" : "text-[var(--ink-2)]"
              }`}
            >
              <Icon className="w-4 h-4 mb-0.5" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
