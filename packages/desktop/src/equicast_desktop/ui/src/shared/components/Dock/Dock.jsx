import './Dock.css';
import { useCallback, useRef, useState } from 'react';
import { BsArrowLeft } from 'react-icons/bs';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  EyeIcon,
  FunnelIcon,
  InfoIcon,
  SearchIcon,
  SettingsIcon,
  SunIcon,
} from '../../../icons/glyphs/glyphs.jsx';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.json';
import { shortcut } from '../../../utils/shortcuts.js';
import legal from '../../../content/legal.json';
import { HoldingSearch } from '../HoldingSearch/HoldingSearch.jsx';
import { LogoMark } from '../Logo/Logo.jsx';
import { Spotlight } from '../Spotlight/Spotlight.jsx';

const { logoSize, routes } = config.dock;
const { defaultCurrency } = config.format;
const searchKeys = shortcut('search');
const screenerKeys = shortcut('screener');
const accountsKeys = shortcut('accounts');
const dashboardKeys = shortcut('dashboard');
const helpKeys = shortcut('help');

/** Ctrl+Shift+A opens all accounts, Ctrl+Shift+H the dashboard and F1 the help, from anywhere. */
function NavShortcuts() {
  const navigate = useNavigate();

  useKeyDown(accountsKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.accounts);
  });
  useKeyDown(dashboardKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.dashboard);
  });
  useKeyDown(helpKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.help);
  });

  return null;
}

/**
 * Arrow icon: returns to the page the holding, pie or import review was opened from. Only on one
 * of those pages, and not when it was opened from the search, which has no page to go back to.
 */
function BackTool() {
  const navigate = useNavigate();
  const { pathname, state } = useLocation();
  const onPie = /^\/accounts\/[^/]+\/pies\/[^/]+/.test(pathname);
  const onReview = pathname === `${routes.import}/review`;
  if (!(pathname.startsWith(`${routes.holdings}/`) || onPie || onReview) || state?.fromSearch)
    return null;

  return (
    <>
      <button
        type="button"
        className="dock-button"
        aria-label="Go back"
        title="Go back"
        onClick={() => navigate(-1)}
      >
        <BsArrowLeft aria-hidden="true" />
      </button>
      <span className="dock-divider" aria-hidden="true" />
    </>
  );
}

function SearchTool() {
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const navigate = useNavigate();

  useKeyDown(searchKeys.matches, (event) => {
    event.preventDefault();
    setOpen((current) => !current);
  });

  return (
    <div className="dock-slot">
      <button
        type="button"
        className="dock-button"
        aria-label="Search tickers"
        aria-keyshortcuts={searchKeys.aria}
        title={`Search tickers (${searchKeys.label})`}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <SearchIcon />
      </button>
      <Spotlight open={open} label="Search tickers" onClose={close}>
        <HoldingSearch
          onSelect={(item) => {
            close();
            navigate(`${routes.holdings}/${encodeURIComponent(item.symbol)}`, {
              state: { fromSearch: true },
            });
          }}
        />
      </Spotlight>
    </div>
  );
}

/** Funnel icon: opens the screener page, or Ctrl+Shift+K anywhere. */
function ScreenerTool() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  useKeyDown(screenerKeys.matches, (event) => {
    event.preventDefault();
    // Already on the Screener: go to its ticker box instead.
    if (pathname === routes.screener) document.getElementById('screener-text')?.focus();
    else navigate(routes.screener);
  });

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Screener"
      aria-keyshortcuts={screenerKeys.aria}
      title={`Screener (${screenerKeys.label})`}
      onClick={() => navigate(routes.screener)}
    >
      <FunnelIcon />
    </button>
  );
}

/** Gear icon: the settings that belong to this computer rather than to an account. */
function AppSettingsTool() {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      className="dock-button"
      aria-label="App settings"
      title="App settings"
      onClick={() => navigate(routes.appSettings)}
    >
      <SettingsIcon />
    </button>
  );
}

/** Info icon: legal links and data disclaimers, shown on hover, focus or click. */
function InfoTool() {
  const [pinned, setPinned] = useState(false);
  const [hovered, setHovered] = useState(false);
  const ref = useRef(null);
  useDismiss(pinned, ref, () => setPinned(false));
  const open = pinned || hovered;

  return (
    <div
      className="dock-slot"
      ref={ref}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        className="dock-button"
        aria-label="About equiCast data"
        aria-expanded={open}
        onClick={() => setPinned(!pinned)}
      >
        <InfoIcon />
      </button>
      {open && (
        <div className="dock-popover info-popover" role="tooltip">
          <p className="info-links">
            <span>© {new Date().getFullYear()} equiCast</span>
            {legal.links.map(({ label, href }) => (
              <a key={href} href={href}>
                {label}
              </a>
            ))}
          </p>
          <p className="disclaimer disclaimer-strong">{legal.disclaimers.strong}</p>
          <p className="disclaimer">{legal.disclaimers.data}</p>
        </div>
      )}
    </div>
  );
}

/**
 * @typedef {{ username?: string, picture?: string | null, currency?: string }} DockUser
 */

/** @param {{ user: DockUser | null, onLogout: () => void }} props */
function AccountTool({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useDismiss(open, ref, () => setOpen(false));

  return (
    <div className="dock-slot" ref={ref}>
      <button
        type="button"
        className="dock-button"
        aria-label="Account menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <span
          className="avatar"
          aria-hidden="true"
          style={user?.picture ? { backgroundImage: `url(${user.picture})` } : undefined}
        />
      </button>
      {open && (
        <div className="dock-popover account-dropdown" role="menu">
          <p className="account-name">
            <span className="muted">Signed in as</span>
            <strong>{user?.username}</strong>
          </p>
          <a
            href={`#${routes.accounts}`}
            role="menuitem"
            className="account-item"
            aria-keyshortcuts={accountsKeys.aria}
            title={`All accounts (${accountsKeys.label})`}
            onClick={() => setOpen(false)}
          >
            Accounts
          </a>
          <a
            href={`#${routes.import}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Import
          </a>
          <hr className="account-divider" />
          <a
            href={`#${routes.profile}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Profile
          </a>
          <a
            href={`#${routes.settings}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Settings
          </a>
          <a
            href={`#${routes.help}`}
            role="menuitem"
            className="account-item"
            aria-keyshortcuts={helpKeys.aria}
            title={`Help (${helpKeys.label})`}
            onClick={() => setOpen(false)}
          >
            Help
          </a>
          <button type="button" role="menuitem" className="account-item" onClick={onLogout}>
            Log out
          </button>
        </div>
      )}
    </div>
  );
}

/**
 * Floating dock: the app's only chrome. Home, search, screener, balances, currency, theme and profile.
 * @param {{
 *   theme: string,
 *   onToggleTheme: () => void,
 *   balancesHidden: boolean,
 *   onToggleBalances: () => void,
 *   user: DockUser | null,
 *   onLogout: () => void,
 *   currency?: string,
 * }} props
 */
export function Dock({
  theme,
  onToggleTheme,
  balancesHidden,
  onToggleBalances,
  user,
  onLogout,
  currency = defaultCurrency,
}) {
  return (
    <nav className="dock" aria-label="equiCast">
      <NavShortcuts />
      <a
        className="dock-home"
        href={`#${routes.dashboard}`}
        aria-label="Dashboard"
        aria-keyshortcuts={dashboardKeys.aria}
        title={`Dashboard (${dashboardKeys.label})`}
      >
        <LogoMark size={logoSize} />
      </a>
      <span className="dock-divider" aria-hidden="true" />
      <BackTool />
      <SearchTool />
      <ScreenerTool />
      <AppSettingsTool />
      <InfoTool />
      <span className="chip" title="Display currency">
        {currency}
      </span>
      <button
        type="button"
        className="dock-button"
        aria-label={balancesHidden ? 'Show balances' : 'Hide balances'}
        aria-pressed={balancesHidden}
        onClick={onToggleBalances}
      >
        <EyeIcon crossed={balancesHidden} />
      </button>
      <button
        type="button"
        className="dock-button"
        aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        onClick={onToggleTheme}
      >
        <SunIcon />
      </button>
      <span className="dock-divider" aria-hidden="true" />
      <AccountTool user={user} onLogout={onLogout} />
    </nav>
  );
}
