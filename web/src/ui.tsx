import { useMemo, useState, type ReactNode } from 'react'
import { ArrowUpDown, ArrowDownToLine, ArrowRight, ChevronDown, Info } from 'lucide-react'
import {
  change,
  ci,
  download,
  int,
  label,
  mul,
  outcomes,
  pval,
  unit,
  type Metric,
  type Outcome,
  type RecordRow,
  type Stat,
} from './data'

export function Heading({
  title,
  children,
  action,
}: {
  title: string
  children?: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        {children && <div className="lead">{children}</div>}
      </div>
      {action}
    </div>
  )
}

export function Panel({
  title,
  desc,
  children,
  action,
  className = '',
}: {
  title: string
  desc?: ReactNode
  children: ReactNode
  action?: ReactNode
  className?: string
}) {
  return (
    <section className={'panel ' + className}>
      <header className="panel-top">
        <div>
          <h2>{title}</h2>
          {desc && <div className="desc">{desc}</div>}
        </div>
        {action}
      </header>
      {children}
    </section>
  )
}
export function Note({ children }: { children: ReactNode }) {
  return (
    <div className="note">
      <Info size={17} aria-hidden />
      <div>{children}</div>
    </div>
  )
}
export function More({ to, children }: { to: string; children: ReactNode }) {
  return (
    <a className="more" href={'#' + to}>
      {children}
      <ArrowRight size={15} aria-hidden />
    </a>
  )
}
export function Export({
  rows,
  name,
  children = 'CSV',
}: {
  rows: RecordRow[]
  name: string
  children?: ReactNode
}) {
  return (
    <button
      className="export"
      type="button"
      disabled={!rows.length}
      onClick={() => download(rows, name)}
      title={'Export ' + name + ' as CSV'}
    >
      <ArrowDownToLine size={15} aria-hidden />
      {children}
    </button>
  )
}
export function Pick<T extends string>({
  name,
  values,
  value,
  onChange,
  render,
}: {
  name: string
  values: readonly T[]
  value: T
  onChange: (v: T) => void
  render?: (v: T) => string
}) {
  return (
    <label className="pick">
      <span>{name}</span>
      <span className="select">
        <select value={value} onChange={(e) => onChange(e.target.value as T)}>
          {values.map((v) => (
            <option key={v} value={v}>
              {render ? render(v) : v}
            </option>
          ))}
        </select>
        <ChevronDown aria-hidden size={15} />
      </span>
    </label>
  )
}
export function Toggle<T extends string>({
  name,
  values,
  value,
  onChange,
  render,
}: {
  name: string
  values: readonly T[]
  value: T
  onChange: (v: T) => void
  render?: (v: T) => string
}) {
  return (
    <div className="toggle" role="group" aria-label={name}>
      {values.map((v) => (
        <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>
          {render ? render(v) : v}
        </button>
      ))}
    </div>
  )
}
export function OutcomePick({ value, onChange }: { value: Outcome; onChange: (v: Outcome) => void }) {
  return <Pick name="Outcome" values={outcomes} value={value} onChange={onChange} render={(x) => label[x]} />
}
export function Denomination({ k }: { k: Metric }) {
  return <>{unit(k) === 'pp' ? 'pp = percentage points' : 'h = hours per week'}</>
}
type Col<T> = [string, (row: T) => string | number, ((row: T) => ReactNode)?]
/** Sort on raw values, not the displayed string. */
export function Table<T>({ caption, rows, cols }: { caption: string; rows: T[]; cols: Col<T>[] }) {
  const [sort, setSort] = useState<[number, number] | null>(null)
  const sorted = useMemo(() => {
    if (!sort || !cols[sort[0]]) return rows
    const key = cols[sort[0]][1]
    return [...rows].sort((a, b) => {
      const x = key(a),
        y = key(b)
      if (x === y) return 0
      return sort[1] * (x > y ? 1 : -1)
    })
  }, [sort, rows, cols])
  if (!rows.length) return <p className="desc empty">No comparable rows for this selection.</p>
  return (
    <>
      <small className="scroll-hint">Scroll sideways to see every column.</small>
      <div className="table-scroll" role="region" aria-label={caption} tabIndex={0}>
        <table>
          <caption className="sr-only">{caption}</caption>
          <thead>
            <tr>
              {cols.map(([name], i) => (
                <th
                  key={i}
                  scope="col"
                  aria-sort={sort?.[0] === i ? (sort[1] > 0 ? 'ascending' : 'descending') : 'none'}
                >
                  <button type="button" onClick={() => setSort([i, sort?.[0] === i ? -sort[1] : 1])}>
                    {name}
                    <ArrowUpDown size={12} aria-hidden />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sorted.map((row, i) => (
              <tr key={i}>
                {cols.map(([, value, format], j) => (
                  <td key={j}>{format ? format(row) : value(row)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

type ComparisonRow = PickStat & { name: string; n?: number; wild?: number | null }
type PickStat = Omit<Stat, 'n'>
export function ModelTable({ rows }: { rows: ComparisonRow[] }) {
  return (
    <Table
      caption="Estimates with 95% intervals"
      rows={rows}
      cols={[
        ['Specification', (r) => r.name],
        ['Estimate', (r) => r.b, (r) => change(r.outcome, r.b, 3)],
        ['95% CI', (r) => r.lo, (r) => ci(r.outcome, r, 3)],
        ['SE', (r) => r.se, (r) => (r.se * mul(r.outcome)).toFixed(3)],
        ['p', (r) => r.p, (r) => pval(r.p)],
        ['N', (r) => r.n || 0, (r) => (r.n ? int(r.n) : '—')],
      ]}
    />
  )
}
