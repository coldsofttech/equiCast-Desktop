import './Help.css';
import { shortcuts } from '../../../../utils/shortcuts.js';
import { useOutOfView } from '../../../screener/hooks/useOutOfView.js';

/** @param {{ keys: string[] }} props */
function Keys({ keys }) {
  return (
    <span className="help-keys">
      {keys.map((key, index) => (
        <span key={key}>
          {index > 0 && <span aria-hidden="true"> + </span>}
          <kbd className="help-key">{key}</kbd>
        </span>
      ))}
    </span>
  );
}

/** Help for using equiCast, starting with the keyboard shortcuts. */
export function Help() {
  const [headRef, compact] = useOutOfView();

  return (
    <section className="profile" aria-labelledby="help-title">
      {compact && (
        <div className="help-compact">
          <strong>Help</strong>
        </div>
      )}
      <div ref={headRef}>
        <h2 id="help-title" className="eyebrow">
          Help
        </h2>
        <h1 className="page-title">Help</h1>
        <p className="muted">Ways to get around equiCast faster.</p>
      </div>

      <div className="profile-card">
        <h2 className="help-heading">Keyboard shortcuts</h2>
        <table className="help-table">
          <thead>
            <tr>
              <th scope="col">Shortcut</th>
              <th scope="col">What it does</th>
            </tr>
          </thead>
          <tbody>
            {shortcuts.map(({ id, keys, action, detail }) => (
              <tr key={id}>
                <td>
                  <Keys keys={keys} />
                </td>
                <td>
                  <strong>{action}</strong>
                  <span className="muted help-detail">{detail}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
