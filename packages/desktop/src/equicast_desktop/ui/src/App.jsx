import { useEffect, useState } from 'react';
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { getRecovery } from './api/users/index.js';
import config from './config/config.json';
import { Dock } from './shared/components/Dock/Dock.jsx';
import { AccountDetail } from './features/accounts/pages/AccountDetail/AccountDetail.jsx';
import { PieDetail } from './features/accounts/pages/PieDetail/PieDetail.jsx';
import { Accounts } from './features/accounts/pages/Accounts/Accounts.jsx';
import { Help } from './features/help/pages/Help/Help.jsx';
import { GlobalSettings } from './features/settings/pages/GlobalSettings/GlobalSettings.jsx';
import { Dashboard } from './features/dashboard/pages/Dashboard/Dashboard.jsx';
import { HoldingDetail } from './features/holdings/pages/HoldingDetail/HoldingDetail.jsx';
import { Login } from './features/auth/pages/Login/Login.jsx';
import { Profile } from './features/profile/pages/Profile/Profile.jsx';
import { Screener } from './features/screener/pages/Screener/Screener.jsx';
import { RecoverySetup } from './features/auth/pages/RecoverySetup/RecoverySetup.jsx';
import { Import } from './features/accounts/pages/Import/Import.jsx';
import { ImportReview } from './features/accounts/pages/ImportReview/ImportReview.jsx';
import { Settings } from './features/settings/pages/Settings/Settings.jsx';

const THEME_KEY = config.theme.storageKey;
const DEFAULT_THEME = config.theme.default;

function initialTheme() {
  try {
    return localStorage.getItem(THEME_KEY) === 'light' ? 'light' : DEFAULT_THEME;
  } catch {
    return DEFAULT_THEME;
  }
}

/** @typedef {import('./features/profile/pages/Profile/Profile.jsx').ProfileUser & { currency: string }} AppUser */

export function App() {
  const [theme, setTheme] = useState(initialTheme);
  // Held in memory only, so the login screen shows on every launch.
  const [user, setUser] = useState(/** @type {AppUser | null} */ (null));
  // null while it is being checked after sign-in.
  const [hasRecovery, setHasRecovery] = useState(/** @type {boolean | null} */ (null));
  const [balancesHidden, setBalancesHidden] = useState(false);
  // The app settings opened from the login screen, before anyone has signed in.
  const [appSettingsOpen, setAppSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      // storage unavailable: the choice lasts for this session only
    }
  }, [theme]);

  // After sign-in, accounts without security questions must set them before anything else.
  /** @param {AppUser} signedInUser */
  function signedIn(signedInUser) {
    // The router reads the URL hash, which outlives a sign-out, so start from the home screen.
    window.location.hash = '';
    setUser(signedInUser);
    setHasRecovery(null);
    getRecovery(signedInUser.id)
      .then((body) => setHasRecovery(body.questions.length > 0))
      .catch(() => setUser(null));
  }

  if (!user && appSettingsOpen) {
    return (
      <main className="page">
        <GlobalSettings onBack={() => setAppSettingsOpen(false)} />
      </main>
    );
  }
  if (!user) {
    return <Login onSignedIn={signedIn} onOpenSettings={() => setAppSettingsOpen(true)} />;
  }
  if (hasRecovery === null) return null;

  return (
    <HashRouter>
      <Dock
        theme={theme}
        onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        balancesHidden={balancesHidden}
        onToggleBalances={() => setBalancesHidden(!balancesHidden)}
        user={user}
        currency={user.currency}
        onLogout={() => setUser(null)}
      />
      <main className="page">
        {!hasRecovery ? (
          <RecoverySetup user={user} onDone={() => setHasRecovery(true)} />
        ) : (
          <Routes>
            <Route
              path="/dashboard"
              element={<Dashboard user={user} balancesHidden={balancesHidden} />}
            />
            <Route
              path="/accounts"
              element={<Accounts user={user} balancesHidden={balancesHidden} />}
            />
            <Route
              path="/accounts/:accountId"
              element={<AccountDetail user={user} balancesHidden={balancesHidden} />}
            />
            <Route
              path="/accounts/:accountId/pies/:pieId"
              element={<PieDetail user={user} balancesHidden={balancesHidden} />}
            />
            <Route path="/holdings/:symbol" element={<HoldingDetail user={user} balancesHidden={balancesHidden} />} />
            <Route path="/screener" element={<Screener user={user} onSaved={setUser} />} />
            <Route path="/app-settings" element={<GlobalSettings />} />
            <Route
              path="/profile"
              element={
                <Profile
                  user={user}
                  onSaved={(updated) => setUser((current) => current && { ...current, ...updated })}
                  onDeleted={() => setUser(null)}
                />
              }
            />
            <Route path="/import" element={<Import user={user} />} />
            <Route path="/import/review" element={<ImportReview user={user} />} />
            <Route path="/settings" element={<Settings user={user} onSaved={setUser} />} />
            <Route path="/help" element={<Help />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        )}
      </main>
    </HashRouter>
  );
}
