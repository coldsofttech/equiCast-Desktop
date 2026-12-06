import './PageLoading.css';
import { LogoMark } from '../Logo/Logo.jsx';

/**
 * The logo inside a spinning ring, shown while a page loads its first data.
 *
 * @param {object} props
 * @param {string} props.label What a screen reader says, such as "Loading VWRL.L".
 */
export function PageLoading({ label }) {
  return (
    <section className="profile" aria-busy="true">
      <div className="page-loading" role="status">
        <span className="page-spinner">
          <LogoMark size={48} />
        </span>
        <span className="visually-hidden">{label}</span>
      </div>
    </section>
  );
}
