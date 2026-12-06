import React, { useEffect, useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { api } from "../lib/api";
import { useI18n } from "../i18n/I18nContext";
import { StorageMeter } from "../components/SignatureCharts";

export function SettingsPage({ token, themeChoice, onChangeTheme, onAccountErased, onRequireAuth }) {
  const { lang, setLang, t } = useI18n();
  const [profile, setProfile] = useState({
    display_name: "",
    sex: "",
    birth_year: "",
    language: lang,
    keep_files: false,
  });
  const [storage, setStorage] = useState({ total_kb: 0, files: [], assessment_count: 0 });
  const [savedNotice, setSavedNotice] = useState("");
  const [eraseText, setEraseText] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    api.getProfile(token).then((p) => {
      setProfile({
        display_name: p.display_name || "",
        sex: p.sex || "",
        birth_year: p.birth_year ? String(p.birth_year) : "",
        language: p.language || lang,
        keep_files: Boolean(p.keep_files),
      });
    }).catch(() => {});
    api.getStorage(token).then(setStorage).catch(() => {});
  }, [token]);

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setSavedNotice("");
    if (!token) {
      onRequireAuth();
      return;
    }
    try {
      const payload = {
        display_name: profile.display_name || null,
        sex: profile.sex || null,
        birth_year: profile.birth_year ? Number(profile.birth_year) : null,
        language: lang,
        keep_files: Boolean(profile.keep_files),
      };
      await api.updateProfile(token, payload);
      setSavedNotice(t.settings.savedMsg);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleExport = async () => {
    if (!token) return;
    const data = await api.exportData(token);
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sparkers-health-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteFile = async (assessmentId) => {
    if (!token) return;
    await api.deleteKeptFile(token, assessmentId);
    const next = await api.getStorage(token);
    setStorage(next);
  };

  const handleEraseAccount = async () => {
    if (eraseText.trim() !== "ERASE" || !token) return;
    await api.eraseAccount(token);
    onAccountErased();
  };

  return (
    <div className="max-w-2xl space-y-8">
      <h1 className="text-3xl sm:text-4xl">{t.settings.title}</h1>

      <form onSubmit={handleSave} className="surface-card p-6 space-y-4">
        <h2 className="text-lg">{t.settings.profileTitle}</h2>

        {error && (
          <p className="text-sm" style={{ color: "var(--risk-high)" }}>
            {error}
          </p>
        )}
        {savedNotice && (
          <p className="text-sm" style={{ color: "var(--brand)" }}>
            {savedNotice}
          </p>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="set-name" className="block text-sm mb-1">
              {t.settings.displayName}
            </label>
            <input
              id="set-name"
              type="text"
              value={profile.display_name}
              onChange={(e) => setProfile({ ...profile, display_name: e.target.value })}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            />
          </div>

          <div>
            <label htmlFor="set-sex" className="block text-sm mb-1">
              {t.settings.sex}
            </label>
            <select
              id="set-sex"
              value={profile.sex}
              onChange={(e) => setProfile({ ...profile, sex: e.target.value })}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            >
              <option value="">Not specified</option>
              <option value="F">Female (F)</option>
              <option value="M">Male (M)</option>
              <option value="O">Other (O)</option>
            </select>
          </div>

          <div>
            <label htmlFor="set-birth" className="block text-sm mb-1">
              {t.settings.birthYear}
            </label>
            <input
              id="set-birth"
              type="number"
              min="1900"
              max="2025"
              value={profile.birth_year}
              onChange={(e) => setProfile({ ...profile, birth_year: e.target.value })}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm font-mono-num min-h-[44px]"
            />
          </div>

          <div>
            <label htmlFor="set-lang" className="block text-sm mb-1">
              {t.settings.language}
            </label>
            <select
              id="set-lang"
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            >
              <option value="en">English (en)</option>
              <option value="hi">हिन्दी (hi)</option>
            </select>
          </div>

          <div>
            <label htmlFor="set-theme" className="block text-sm mb-1">
              {t.settings.theme}
            </label>
            <select
              id="set-theme"
              value={themeChoice}
              onChange={(e) => onChangeTheme(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
            >
              <option value="light">Light (paper)</option>
              <option value="dark">Dark (slate)</option>
              <option value="system">System</option>
            </select>
          </div>
        </div>

        <label className="flex items-center gap-2.5 text-sm pt-1 cursor-pointer">
          <input
            type="checkbox"
            checked={profile.keep_files}
            onChange={(e) => setProfile({ ...profile, keep_files: e.target.checked })}
            className="w-4 h-4 accent-[var(--brand)]"
          />
          <span>{t.settings.keepDefault}</span>
        </label>

        <button
          type="submit"
          className="px-4 py-2 bg-[var(--brand)] text-white text-sm font-medium rounded-sm cursor-pointer min-h-[44px]"
        >
          {t.settings.saveProfile}
        </button>
      </form>

      {token && (
        <section className="surface-card p-6 space-y-5">
          <h2 className="text-lg">{t.settings.dataTitle}</h2>
          <StorageMeter totalKb={storage.total_kb || 0} label={t.dashboard.storageLabel} />
          <p className="font-mono-num text-xs text-[var(--ink-2)]">
            Saved assessments: {storage.assessment_count || 0} · Kept files: {storage.files?.length || 0}
          </p>

          {storage.files?.length > 0 && (
            <div className="hairline-t pt-3 space-y-2">
              {storage.files.map((f) => (
                <div key={f.id} className="flex items-center justify-between text-xs font-mono-num py-1.5 hairline-b">
                  <span>
                    {f.disease} · {(f.created_at || "").slice(0, 10)} · {f.file_size_kb} KB
                  </span>
                  <button
                    type="button"
                    onClick={() => handleDeleteFile(f.id)}
                    className="inline-flex items-center gap-1 text-[var(--risk-high)] cursor-pointer py-1 px-2"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Delete file</span>
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="pt-2">
            <button
              type="button"
              onClick={handleExport}
              className="inline-flex items-center gap-2 px-4 py-2 border border-[var(--rule)] hover:border-[var(--brand)] rounded-sm text-sm cursor-pointer min-h-[44px]"
            >
              <Download className="w-4 h-4" />
              <span>{t.settings.exportBtn}</span>
            </button>
          </div>

          <div className="pt-4 hairline-t space-y-3">
            <h3 className="text-base font-semibold" style={{ color: "var(--risk-high)" }}>
              {t.settings.eraseTitle}
            </h3>
            <p className="text-sm text-[var(--ink-2)]">{t.settings.eraseHint}</p>
            <div className="flex flex-col sm:flex-row gap-3">
              <input
                type="text"
                value={eraseText}
                onChange={(e) => setEraseText(e.target.value)}
                placeholder="ERASE"
                aria-label="Type ERASE to confirm account deletion"
                className="px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm font-mono-num min-h-[44px]"
              />
              <button
                type="button"
                disabled={eraseText.trim() !== "ERASE"}
                onClick={handleEraseAccount}
                className="px-4 py-2 text-white text-sm font-medium rounded-sm cursor-pointer disabled:opacity-40 min-h-[44px]"
                style={{ backgroundColor: "var(--risk-high)" }}
              >
                {t.settings.eraseBtn}
              </button>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
