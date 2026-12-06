import { formatPrice } from '../../../../utils/format.js';
import {
  InstrumentIcon,
  TypeBadge,
} from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';

/**
 * @typedef {{ name: string, type: string, icon: string, currency: string }} Details
 * @typedef {{ row_number: number, trade_date: string, ticker: string, side: string,
 *   no_of_shares: number, price: number, currency: string | null, fx_rate?: number | null,
 *   fx_rate_date?: string | null, average_price?: number }} Trade
 */

/**
 * A plain table of trades, in the order the API sends them (by date).
 *
 * @param {{ trades: Trade[], label: string, currency: string,
 *   details: Record<string, Details> }} props
 */
export function TradeTable({ trades, label, currency, details }) {
  return (
    <table className="screener-table import-table" aria-label={label}>
      <thead>
        <tr>
          <th scope="col">Date</th>
          <th scope="col">Holding</th>
          <th scope="col">Type</th>
          <th scope="col">Side</th>
          <th scope="col" className="num">
            Shares
          </th>
          <th scope="col" className="num">
            Original price
          </th>
          <th scope="col" className="num">
            FX rate
          </th>
          <th scope="col" className="num">
            Average price
          </th>
        </tr>
      </thead>
      <tbody>
        {trades.map((trade) => (
          <tr key={trade.row_number}>
            <td>{trade.trade_date}</td>
            <td>
              <span className="instrument-name">
                <InstrumentIcon
                  url={details[trade.ticker]?.icon}
                  symbol={trade.ticker}
                  type={details[trade.ticker]?.type}
                />
                <strong>{trade.ticker}</strong>
                {details[trade.ticker]?.name && (
                  <span className="muted">{details[trade.ticker].name}</span>
                )}
              </span>
            </td>
            <td>
              <TypeBadge type={details[trade.ticker]?.type} />
            </td>
            <td>
              <span className="chip">{trade.side === 'SELL' ? 'Sell' : 'Buy'}</span>
            </td>
            <td className="num">{trade.no_of_shares}</td>
            <td className="num">{formatPrice(trade.price, trade.currency || currency)}</td>
            <td className="num" title={trade.fx_rate_date ? `Rate on ${trade.fx_rate_date}` : undefined}>
              {trade.fx_rate ?? '–'}
            </td>
            <td className="num">{formatPrice(trade.average_price ?? trade.price, currency)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/**
 * A plain, read-only table of holdings: the symbol, the shares and the average price.
 *
 * @param {{ holdings: { ticker: string, quantity: number, average_price: number }[],
 *   label: string, currency: string, details: Record<string, Details> }} props
 */
export function HoldingTable({ holdings, label, currency, details }) {
  return (
    <table className="screener-table import-table" aria-label={label}>
      <thead>
        <tr>
          <th scope="col">Holding</th>
          <th scope="col">Type</th>
          <th scope="col" className="num">
            Shares
          </th>
          <th scope="col" className="num">
            Average price
          </th>
        </tr>
      </thead>
      <tbody>
        {holdings.map((holding) => (
          <tr key={holding.ticker}>
            <td>
              <span className="instrument-name">
                <InstrumentIcon
                  url={details[holding.ticker]?.icon}
                  symbol={holding.ticker}
                  type={details[holding.ticker]?.type}
                />
                <strong>{holding.ticker}</strong>
                {details[holding.ticker]?.name && (
                  <span className="muted">{details[holding.ticker].name}</span>
                )}
              </span>
            </td>
            <td>
              <TypeBadge type={details[holding.ticker]?.type} />
            </td>
            <td className="num">{holding.quantity}</td>
            <td className="num">{formatPrice(holding.average_price, currency)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
