import React, { useState } from "react";
import { isSupabaseConfigured, supabase } from "../lib/supabase";
import { useI18n } from "../i18n/I18nContext";

export function AuthPage({ onSuccess, onNavigate }) {
  const { t } = useI18n();
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setInfo("");

    if (!isSupabaseConfigured || !supabase) {
      setError(
        "Supabase credentials are not set in frontend/.env yet. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to enable sign-in."
      );
      return;
    }

    setLoading(true);
    try {
      if (mode === "signin") {
        const { data, error: err } = await supabase.auth.signInWithPassword({ email, password });
        if (err) throw err;
        onSuccess(data.session);
      } else {
        const { data, error: err } = await supabase.auth.signUp({
          email,
          password,
          options: {
            data: displayName ? { display_name: displayName } : undefined,
          },
        });
        if (err) throw err;
        if (data.session) {
          onSuccess(data.session);
        } else {
          setInfo("Account created. Please check your email to confirm, then sign in.");
          setMode("signin");
        }
      }
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-8">
      <div className="surface-card p-6 sm:p-8 space-y-6">
        <div>
          <p className="font-mono-num text-xs text-[var(--ink-2)] uppercase tracking-wider">
            {t.landing.eyebrow}
          </p>
          <h1 className="text-2xl mt-2">
            {mode === "signin" ? t.auth.titleSignIn : t.auth.titleSignUp}
          </h1>
        </div>

        {error && (
          <div
            role="alert"
            className="p-3 text-sm border rounded-sm"
            style={{ borderColor: "var(--risk-high)", color: "var(--risk-high)" }}
          >
            {error}
          </div>
        )}
        {info && (
          <div
            role="status"
            className="p-3 text-sm border rounded-sm"
            style={{ borderColor: "var(--brand)", color: "var(--brand)" }}
          >
            {info}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "signup" && (
            <div>
              <label htmlFor="auth-name" className="block text-sm font-medium mb-1">
                {t.auth.displayName}
              </label>
              <input
                id="auth-name"
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
              />
            </div>
          )}

          <div>
            <label htmlFor="auth-email" className="block text-sm font-medium mb-1">
              {t.auth.email}
            </label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            />
          </div>

          <div>
            <label htmlFor="auth-password" className="block text-sm font-medium mb-1">
              {t.auth.password}
            </label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-[var(--brand)] text-white font-medium rounded-sm cursor-pointer disabled:opacity-60 min-h-[44px]"
          >
            {loading ? "..." : mode === "signin" ? t.auth.submitSignIn : t.auth.submitSignUp}
          </button>
        </form>

        <div className="pt-2 hairline-t flex flex-col gap-2 text-xs text-[var(--ink-2)]">
          <button
            type="button"
            onClick={() => {
              setMode(mode === "signin" ? "signup" : "signin");
              setError("");
            }}
            className="text-left text-[var(--brand)] underline underline-offset-4 cursor-pointer py-1"
          >
            {mode === "signin" ? t.auth.switchToSignUp : t.auth.switchToSignIn}
          </button>
          <p>{t.auth.demoNotice}</p>
          <div className="flex gap-4 pt-1">
            <button
              type="button"
              onClick={() => onNavigate("check")}
              className="underline underline-offset-4 cursor-pointer text-[var(--ink)]"
            >
              Try a check without saving
            </button>
            <button
              type="button"
              onClick={() => onNavigate("facts")}
              className="underline underline-offset-4 cursor-pointer text-[var(--ink)]"
            >
              {t.nav.modelFacts}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
