import './Settings.css';
import { useEffect, useState } from 'react';
import config from '../../../../config/config.json';
import { settingsOptions } from '../../../../api/settings/index.js';
import { updateSettings } from '../../../../api/users/index.js';

// JSON arrays are typed string[][], so the pairs are asserted here.
const PROVIDERS = /** @type {Option[]} */ (config.settings.providers);

/** @typedef {[string, string]} Option */
/** @typedef {{ id: number, [key: string]: any }} User */

/**
 * @param {{
 *   label: string,
 *   value: string,
 *   options: Option[],
 *   onChange: import('react').ChangeEventHandler<HTMLSelectElement>,
 *   disabled?: boolean,
 * }} props
 */
function Select({ label, value, options, onChange, disabled = false }) {
  return (
    <label>
      {label}
      <span className="login-field">
        <select value={value} onChange={onChange} disabled={disabled}>
          {options.map(([id, text]) => (
            <option key={id} value={id}>
              {text}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

/**
 * Default currency, cost method and tax details, and market data choices.
 * @param {{ user: User, onSaved: (user: User) => void }} props
 */
export function Settings({ user, onSaved }) {
  const [currency, setCurrency] = useState(user.currency);
  const [transactionType, setTransactionType] = useState(user.transaction_type);
  const [taxResidency, setTaxResidency] = useState(user.tax_residency);
  const [incomeTaxBand, setIncomeTaxBand] = useState(user.income_tax_band);
  const [newsDays, setNewsDays] = useState(String(user.news_days ?? 30));
  const [defaultPeriod, setDefaultPeriod] = useState(
    user.default_period ?? config.settings.defaultPeriod,
  );
  const [liveMinutes, setLiveMinutes] = useState(String(user.live_refresh_minutes ?? 5));
  const [provider, setProvider] = useState(user.market_provider ?? PROVIDERS[0][0]);
  const [currencies, setCurrencies] = useState(/** @type {any[]} */ ([]));
  const [taxBands, setTaxBands] = useState(/** @type {any[]} */ ([]));
  const [transactionTypes, setTransactionTypes] = useState(/** @type {any[]} */ ([]));
  const [taxResidencies, setTaxResidencies] = useState(/** @type {any[]} */ ([]));
  const [newsWindows, setNewsWindows] = useState(/** @type {any[]} */ ([]));
  const [periods, setPeriods] = useState(/** @type {any[]} */ ([]));
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    settingsOptions()
      .then((options) => {
        setCurrencies(options.currencies);
        setTaxBands(options.income_tax_bands);
        setTransactionTypes(options.transaction_types);
        setTaxResidencies(options.tax_residencies);
        setNewsWindows(options.news_days);
        setPeriods(options.price_periods);
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)));
  }, []);

  /** @type {Option[]} */
  const currencyOptions = currencies.length
    ? currencies.map(({ code, name, symbol }) => [code, `${symbol} ${code} — ${name}`])
    : [[currency, currency]];

  /**
   * @param {any[]} items
   * @param {string} current
   * @returns {Option[]}
   */
  const choiceOptions = (items, current) =>
    items.length ? items.map(({ code, name }) => [code, name]) : [[current, current]];

  /** @type {Option[]} */
  const newsOptions = newsWindows.length
    ? newsWindows.map(({ days, name }) => [String(days), name])
    : [[newsDays, newsDays]];

  /** @type {Option[]} */
  const taxBandOptions = taxBands.length
    ? taxBands.map(({ code, name, rate }) => [code, `${name} (${rate}%)`])
    : [[incomeTaxBand, incomeTaxBand]];

  /** @param {(value: string) => void} setter */
  const edit =
    (setter) =>
    (/** @type {import('react').ChangeEvent<HTMLSelectElement | HTMLInputElement>} */ event) => {
      setter(event.target.value);
      setSaved(false);
    };

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      const updated = await updateSettings(user.id, {
        currency,
        transaction_type: transactionType,
        tax_residency: taxResidency,
        income_tax_band: incomeTaxBand,
        news_days: Number(newsDays),
        live_refresh_minutes: Number(liveMinutes),
        default_period: defaultPeriod,
        market_provider: provider,
      });
      onSaved(updated);
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile" aria-labelledby="settings-title">
      <h2 id="settings-title" className="eyebrow">
        Settings
      </h2>
      <h1 className="page-title">Your settings</h1>
      <p className="muted">Choose how equiCast shows and works out your numbers.</p>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="settings-layout">
        <form className="settings-main" onSubmit={submit}>
          <div className="settings-pair">
            <div className="profile-card" role="group" aria-labelledby="general-title">
              <h3 id="general-title" className="settings-danger-title">
                General
              </h3>
              <Select
                label="Default currency"
                value={currency}
                options={currencyOptions}
                onChange={edit(setCurrency)}
              />
              <Select
                label="Transaction type"
                value={transactionType}
                options={choiceOptions(transactionTypes, transactionType)}
                onChange={edit(setTransactionType)}
              />
              <div className="profile-row">
                <Select
                  label="Tax residency"
                  value={taxResidency}
                  options={choiceOptions(taxResidencies, taxResidency)}
                  onChange={edit(setTaxResidency)}
                />
                <Select
                  label="Income tax band"
                  value={incomeTaxBand}
                  options={taxBandOptions}
                  onChange={edit(setIncomeTaxBand)}
                />
              </div>
            </div>

            <div className="profile-card" role="group" aria-labelledby="market-title">
              <h3 id="market-title" className="settings-danger-title">
                Market data
              </h3>
              <Select
                label="Provider"
                value={provider}
                options={PROVIDERS}
                onChange={edit(setProvider)}
                disabled={PROVIDERS.length === 1}
              />
              <Select
                label="News shown on holdings"
                value={newsDays}
                options={newsOptions}
                onChange={edit(setNewsDays)}
              />
              <Select
                label="Default prices series"
                value={defaultPeriod}
                options={choiceOptions(periods, defaultPeriod)}
                onChange={edit(setDefaultPeriod)}
              />
              <label>
                Live price refresh (minutes)
                <span className="login-field">
                  <input
                    type="number"
                    min="1"
                    max="60"
                    step="1"
                    required
                    value={liveMinutes}
                    onChange={edit(setLiveMinutes)}
                  />
                </span>
              </label>
            </div>
          </div>
          <div className="profile-actions">
            <button type="submit" className="login-submit profile-save" disabled={busy}>
              Save changes
            </button>
            {saved && (
              <p className="profile-saved" role="status">
                Saved
              </p>
            )}
          </div>
        </form>
      </div>
    </section>
  );
}
