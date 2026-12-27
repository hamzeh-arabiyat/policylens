import { useState, useEffect, useRef, type ReactNode } from 'react'
import { scaleLinear } from 'd3-scale'
import { change, ci, rawValue, sign, mul, unit, pval, type Estimate, type MapMetric } from './data'

export const TEAL = '#00776f',
  BLUE = '#4068a3'
function useChart() {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(500)
  useEffect(() => {
    const element = ref.current
    if (!element) return
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.max(150, Math.floor(entry.contentRect.width))),
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [])
  return { width, ref }
}
function Tip({ x, width, children }: { x: number; width: number; children: ReactNode }) {
  const w = Math.min(width, 212)
  return (
    <div
      className="tip"
      style={{ width: w, left: Math.max(0, Math.min(width - w, x + (x > width / 2 ? -w - 10 : 10))) }}
    >
      {children}
    </div>
  )
}

type Point = { x: number; y: number; lo?: number; hi?: number; note?: string }
type Series = { name: string; values: Point[] }
export function Lines({
  series,
  k,
  caption,
  event = false,
  height = 268,
  highlight,
}: {
  series: Series[]
  k: MapMetric
  caption: string
  event?: boolean
  height?: number
  highlight?: number
}) {
  const { ref, width } = useChart()
  const [focus, setFocus] = useState<number | null>(null)
  const pts = series.flatMap((s) => s.values)
  if (!pts.length) return <div className="empty">No data for this selection.</div>
  const xs = [...new Set(pts.map((p) => p.x))].sort((a, b) => a - b)
  const min = Math.min(...pts.map((p) => (p.lo ?? p.y) * mul(k)), event ? 0 : Infinity)
  const max = Math.max(...pts.map((p) => (p.hi ?? p.y) * mul(k)), event ? 0 : -Infinity)
  const pad = Math.max(0.1, (max - min) * 0.09)
  const left = 48,
    right = 20,
    top = 16,
    bottom = height - 30
  const x = scaleLinear()
    .domain([xs[0], xs.at(-1)!])
    .range([left, width - right])
  const y = scaleLinear()
    .domain([min - pad, max + pad])
    .nice(5)
    .range([bottom, top])
  if (k === 'expand') y.domain([0, 100])
  const val = (v: number) => (event ? change(k, v, 2) : rawValue(k, v, 2))
  const fmtX = (t: number) => (event ? sign(t, 0) : String(t))
  const fmtTick = (n: number) =>
    Number(n.toFixed(2)).toString() + (event ? '' : rawValue(k, n / mul(k)).endsWith('%') ? '%' : 'h')
  const step = Math.max(1, Math.ceil((xs.length * (event ? 31 : 40)) / (width - left - right)))
  const spacing = xs.length > 1 ? x(xs[1]) - x(xs[0]) : width - 48
  const hoverIndex = focus != null && xs.includes(focus) ? focus : null
  const hover = hoverIndex ?? highlight
  const colors = [TEAL, BLUE]
  return (
    <div className="lines">
      <div className="legend">
        {series.map((s, i) => (
          <span key={s.name}>
            <i className={'key line' + i} />
            {s.name}
          </span>
        ))}
        {event && (
          <span>
            <i className="whisker" />
            95% CI ({unit(k)})
          </span>
        )}
      </div>
      <div ref={ref} className="chart-frame" onMouseLeave={() => setFocus(null)}>
        <svg
          width={width}
          height={height}
          role="group"
          aria-label={caption}
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              setFocus(null)
            }
          }}
        >
          {event && (
            <>
              <rect
                x={x(-0.5)}
                y={top}
                width={Math.max(0, width - right - x(-0.5))}
                height={bottom - top}
                fill="#eff7f6"
              />
              <path d={'M' + x(-0.5) + ' ' + top + 'V' + bottom} stroke="#84afa7" strokeDasharray="4 3" />
            </>
          )}
          {y.ticks(5).map((t) => (
            <g key={t}>
              <path
                d={'M' + left + ' ' + y(t) + 'H' + (width - right)}
                stroke={event && t === 0 ? '#798d98' : '#dfe6e9'}
                strokeDasharray={event && t === 0 ? '5 3' : ''}
              />
              <text x={left - 9} y={y(t) + 4} textAnchor="end">
                {fmtTick(t)}
              </text>
            </g>
          ))}
          {xs.map((t, i) =>
            i === xs.length - 1 || (i % step === 0 && xs.length - 1 - i >= step) ? (
              <text key={t} x={x(t)} y={height - 7} textAnchor="middle">
                {fmtX(t)}
              </text>
            ) : null,
          )}
          {hover != null && (
            <path d={'M' + x(hover) + ' ' + top + 'V' + bottom} stroke="#5e7382" strokeDasharray="4 3" />
          )}
          {series.map(({ name, values }, i) => (
            <g key={name} stroke={colors[i]}>
              {!event && (
                <path
                  d={values.map((p, j) => (j ? 'L' : 'M') + x(p.x) + ' ' + y(p.y * mul(k))).join(' ')}
                  fill="none"
                  strokeWidth="2.6"
                  strokeDasharray={i ? '6 4' : ''}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
              )}
              {values.map((p) => {
                const cx = x(p.x),
                  cy = y(p.y * mul(k))
                const r = hover === p.x ? 5 : 3.3
                const low = y((p.lo ?? p.y) * mul(k)),
                  high = y((p.hi ?? p.y) * mul(k))
                return (
                  <g key={p.x}>
                    {p.lo != null && (
                      <path
                        strokeOpacity={event ? 1 : 0.58}
                        strokeWidth="1.6"
                        d={['M', cx, low, 'V', high, 'M', cx - 4, low, 'h8M', cx - 4, high, 'h8'].join(' ')}
                      />
                    )}
                    {i === 0 ? (
                      <circle
                        cx={cx}
                        cy={cy}
                        r={r}
                        fill={event && p.x === -1 ? '#fff' : colors[i]}
                        stroke={event && p.x === -1 ? TEAL : '#fff'}
                        strokeWidth="1.3"
                      />
                    ) : (
                      <rect x={cx - r} y={cy - r} width={2 * r} height={2 * r} fill="#fff" strokeWidth="2" />
                    )}
                  </g>
                )
              })}
            </g>
          ))}
          {xs.map((t) => (
            <rect
              key={t}
              x={x(t) - spacing / 2}
              y={top}
              width={spacing}
              height={bottom - top}
              tabIndex={0}
              role="img"
              aria-label={
                fmtX(t) +
                '. ' +
                series
                  .map((s) => {
                    const p = s.values.find((p) => p.x === t)
                    return p
                      ? s.name +
                          ' ' +
                          val(p.y) +
                          (p.lo != null ? ' CI ' + val(p.lo) + ' to ' + val(p.hi!) : '')
                      : ''
                  })
                  .join('. ')
              }
              fill="transparent"
              onMouseEnter={() => setFocus(t)}
              onClick={() => setFocus(t)}
              onFocus={() => setFocus(t)}
              onBlur={() => setFocus(null)}
            />
          ))}
        </svg>
        {hoverIndex != null && (
          <Tip x={x(hoverIndex)} width={width}>
            <b>
              {event ? 'Event year ' : ''}
              {fmtX(hoverIndex)}
            </b>
            {series.map((s) => {
              const p = s.values.find((p) => p.x === hoverIndex)
              return p ? (
                <div key={s.name}>
                  {s.name} · {val(p.y)}
                  {p.lo != null && (
                    <div>
                      CI {val(p.lo)} to {val(p.hi!)}
                    </div>
                  )}
                  {p.note && <div>{p.note}</div>}
                </div>
              ) : null
            })}
          </Tip>
        )}
      </div>
    </div>
  )
}

type ForestEntry = Estimate & { name: string; k: MapMetric; note?: string }
export function Forest({ rows, caption }: { rows: ForestEntry[]; caption: string }) {
  const [active, setActive] = useState<number | null>(null)
  if (!rows.length) return <p>No estimates available.</p>
  const scales = new Map<string, ReturnType<typeof makeScale>>()
  function makeScale(data: ForestEntry[]) {
    return scaleLinear()
      .domain([
        Math.min(0, ...data.map((d) => d.lo * mul(d.k))),
        Math.max(0, ...data.map((d) => d.hi * mul(d.k))),
      ])
      .nice(4)
      .range([6, 94])
  }
  for (const k of new Set(rows.map((r) => unit(r.k))))
    scales.set(k, makeScale(rows.filter((r) => unit(r.k) === k)))
  return (
    <div className="forest" role="group" aria-label={caption}>
      {rows.map((r, i) => {
        const scale = scales.get(unit(r.k))!
        const pos = (n: number) => scale(n * mul(r.k)) + '%'
        const ticks = scale.ticks(4)
        const color = unit(r.k) === 'pp' ? TEAL : BLUE
        const last = i === rows.length - 1 || unit(rows[i + 1].k) !== unit(r.k)
        const pct = (v: number) => scale(v) + '%'
        return (
          <div
            key={r.name}
            className={'forest-row' + (last ? ' last' : '')}
            onMouseEnter={() => setActive(i)}
            onMouseLeave={() => setActive(null)}
            onFocus={() => setActive(i)}
            onBlur={() => setActive(null)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') setActive(null)
            }}
            tabIndex={0}
          >
            <div className="forest-label">
              <strong>{r.name}</strong>
              {r.note && <small>{r.note}</small>}
            </div>
            <div className="forest-band" aria-hidden>
              {ticks.map((t) => (
                <div key={t} className={'gridline' + (t === 0 ? ' zero' : '')} style={{ left: pct(t) }}>
                  {last && <span>{Number(t.toFixed(3))}</span>}
                </div>
              ))}
              <div
                className="range"
                style={{ left: pos(r.lo), right: 'calc(100% - ' + pos(r.hi) + ')', color }}
              />
              <i className="marker" style={{ left: pos(r.b), background: color }} />
            </div>
            <div className="forest-value">
              <strong>{change(r.k, r.b)}</strong>
              <small>{ci(r.k, r)}</small>
            </div>
            {active === i && (
              <div className="forest-tip" role="tooltip">
                SE {(r.se * mul(r.k)).toFixed(3)} {unit(r.k)} · p {pval(r.p)}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
