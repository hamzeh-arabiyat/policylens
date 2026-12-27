import { useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { scaleQuantize } from 'd3-scale'
import { geoPath } from 'd3-geo'
import { feature } from 'topojson-client'
import type { GeometryCollection, Topology } from 'topojson-specification'
import atlas from 'us-atlas/states-albers-10m.json'
import {
  change,
  fullDate,
  int,
  label,
  rawValue,
  uniq,
  type MapMetric,
  type StateYear,
  type WithData,
} from './data'
import { Export, Heading, Note, Panel, Pick, Table } from './ui'
import { Lines } from './charts'

const states = atlas as unknown as Topology<{ states: GeometryCollection }>
const path = geoPath()
const shapes = feature(states, states.objects.states).features.map((f) => ({
  id: Number(f.id),
  path: path(f)!,
  name: String((f.properties as { name: string }).name),
}))
const measures: MapMetric[] = [
  'expand',
  'anycov',
  'medicaid',
  'uninsured',
  'employed',
  'hours',
  'workedhours',
  'unemp',
]
const colors = ['#d3efea', '#95d3c7', '#4faa9e', '#107f7b', '#07525a']
const policy = ['#e0ebf3', '#68b8b0', '#0b6968']
const phase = (v: number) => (v === 0 ? 'No expansion' : v === 1 ? 'Full year' : 'Partial year')
function value(row: StateYear | undefined, k: MapMetric) {
  if (!row || row[k] == null) return 'No data'
  return k === 'expand' ? phase(row.expand) + ' · ' + rawValue(k, row.expand, 1) : rawValue(k, row[k])
}
export default function PolicyMap({ data }: WithData) {
  const [year, setYear] = useState(2019)
  const [k, setK] = useState<MapMetric>('expand')
  const [first, setFirst] = useState('Illinois')
  const [second, setSecond] = useState('Texas')
  const [hover, setHover] = useState<{ row: StateYear; x: number; y: number } | null>(null)
  const visible = data.states.filter((s) => s.year === year).sort((a, b) => a.state.localeCompare(b.state))
  const byId = new Map(visible.map((s) => [s.statefip, s]))
  const names = visible.filter((s) => !s.excluded).map((s) => s.state)
  const selected = [first, second]
  const rows = selected.map((name) => visible.find((s) => s.state === name)!)
  const values = data.states.flatMap((s) => (s.excluded || s[k] == null ? [] : [s[k]]))
  const scale = scaleQuantize<string>()
    .domain([Math.min(...values), Math.max(...values)])
    .range(colors)
  const palette = k === 'expand' ? policy : colors
  const series = selected.map((name) => ({
    name,
    values: data.states
      .filter((r) => r.state === name && r[k] != null)
      .map((r) => ({ x: r.year, y: r[k]! }))
      .sort((a, b) => a.x - b.x),
  }))
  function fill(row?: StateYear) {
    if (row?.excluded) return 'url(#excluded)'
    if (!row || row[k] == null) return '#fbdcab'
    return k === 'expand' ? policy[row.expand === 0 ? 0 : row.expand === 1 ? 2 : 1] : scale(row[k])
  }
  function choose(name: string) {
    if (!names.includes(name)) return
    if (name === second) setSecond(first)
    setFirst(name)
  }
  function comparison(k: MapMetric) {
    const a = rows[0][k],
      b = rows[1][k]
    if (a == null || b == null) return '—'
    return change(k, k === 'unemp' ? (a - b) / 100 : a - b, 1)
  }
  return (
    <>
      <Heading title="Policy map">
        Compare expansion timing and survey-weighted outcomes across states. State differences are descriptive
        and can reflect differences in the people living there.
      </Heading>
      <div className="toolbar map-controls">
        <Pick name="Map measure" values={measures} render={(v) => label[v]} value={k} onChange={setK} />
        <div className="year">
          <span>
            Year <strong>{year}</strong>
          </span>
          <button
            type="button"
            className="icon"
            aria-label="Previous year"
            onClick={() => setYear((y) => y - 1)}
            disabled={year === 2010}
          >
            <ChevronLeft size={17} />
          </button>
          <input
            type="range"
            min="2010"
            max="2019"
            aria-label="Survey year"
            step="1"
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
          />
          <button
            type="button"
            className="icon"
            aria-label="Next year"
            onClick={() => setYear((y) => y + 1)}
            disabled={year === 2019}
          >
            <ChevronRight size={17} />
          </button>
        </div>
      </div>
      <div className="cols geography">
        <Panel
          title={label[k] + ' in ' + year}
          desc="Choose an included state on the map to update the comparison."
          action={<Export name={'states-' + year} rows={visible} />}
        >
          <div className="us-map" onPointerLeave={() => setHover(null)}>
            <svg
              viewBox="-5 -5 990 622"
              role="img"
              aria-label={
                'US state map, ' +
                label[k] +
                ', ' +
                year +
                '. State values can also be selected in the comparison or viewed in the state table.'
              }
            >
              <defs>
                <pattern
                  id="excluded"
                  width="6"
                  height="6"
                  patternUnits="userSpaceOnUse"
                  patternTransform="rotate(45)"
                >
                  <rect width="6" height="6" fill="#f4f6f7" />
                  <path d="M0 0V6" stroke="#b8c6ca" strokeWidth="2.5" />
                </pattern>
              </defs>
              {[...shapes]
                .sort((a, b) => Number(selected.includes(a.name)) - Number(selected.includes(b.name)))
                .map((shape) => {
                  const r = byId.get(shape.id)
                  const pick = selected.indexOf(shape.name)
                  return (
                    <path
                      key={shape.id}
                      d={shape.path}
                      fill={fill(r)}
                      stroke={pick === 0 ? '#172e48' : pick === 1 ? '#3155b0' : '#fff'}
                      strokeWidth={pick >= 0 ? 3.5 : 1.5}
                      strokeDasharray={pick === 1 ? '7 3' : ''}
                      strokeLinejoin="round"
                      className={r && !r.excluded ? 'selectable' : ''}
                      onClick={() => choose(shape.name)}
                      onPointerMove={(e) => {
                        if (!r || e.pointerType === 'touch') return
                        const rect = e.currentTarget.ownerSVGElement!.getBoundingClientRect()
                        const x = e.clientX - rect.left,
                          y = e.clientY - rect.top
                        setHover({
                          row: r,
                          x: Math.max(0, Math.min(rect.width - 210, x > rect.width / 2 ? x - 212 : x + 12)),
                          y: Math.max(0, Math.min(rect.height - 85, y - 30)),
                        })
                      }}
                      onPointerLeave={() => setHover(null)}
                    />
                  )
                })}
            </svg>
            {hover && (
              <div className="tip" role="tooltip" style={{ left: hover.x, top: hover.y, width: 204 }}>
                <b>
                  {hover.row.state} · {year}
                </b>
                {hover.row.excluded ? 'Early expander, excluded' : value(hover.row, k)}
                <div>{fullDate(hover.row.date)}</div>
              </div>
            )}
          </div>
          <div className="map-scale">
            {palette.map((color, i) => {
              const extent = scale.invertExtent(color)
              const caption =
                k === 'expand'
                  ? ['No expansion', 'Partial year', 'Full year'][i]
                  : rawValue(k, extent[0]) + '–' + rawValue(k, extent[1])
              return (
                <span key={color}>
                  <i style={{ background: color }} />
                  {caption}
                </span>
              )
            })}
            <span>
              <i className="excluded" />
              Excluded
            </span>
            <span>
              <i style={{ background: '#fbdcab' }} />
              No data
            </span>
          </div>
          <p className="fine">
            US Census Bureau outlines via US Atlas, 2017. Alaska and Hawaii are inset.{' '}
            {k !== 'expand' ? 'The color scale uses all included state-years.' : ''}
          </p>
        </Panel>
        <Panel title="State comparison" desc={'Selected year · ' + year}>
          {rows.map((row, i) => (
            <div className="state" key={i}>
              <Pick
                name={i ? 'Comparison state' : 'Selected state'}
                values={names.filter((n) => n !== selected[1 - i])}
                value={row.state}
                onChange={i ? setSecond : setFirst}
              />
              <h3>{value(row, k)}</h3>
              <small>
                {row.region} · {int(row.n!)} study observations
              </small>
              <div>
                <span>Expansion date</span>
                <b>{fullDate(row.date)}</b>
              </div>
              <div>
                <span>Policy status</span>
                <b>{phase(row.expand)}</b>
              </div>
            </div>
          ))}
          <div className="state-gap">
            {first} minus {second}
            <strong>{comparison(k)}</strong>
          </div>
        </Panel>
      </div>
      <Panel
        title={label[k] + ' in ' + first + ' and ' + second}
        desc="Annual values for the two selected states"
        action={
          <Export name="state-comparison" rows={data.states.filter((s) => selected.includes(s.state))} />
        }
      >
        <Lines series={series} k={k} caption="State comparison over the decade" highlight={year} />
        <Note>
          Expansion exposure is the fraction of the year in force. Dates after 2019 do not count toward
          exposure. The BLS unemployment rate covers the state labor force. Survey outcomes cover the study
          sample. {k === 'workedhours' && 'The hours measure here is restricted to employed respondents.'}
        </Note>
      </Panel>
      <details className="details">
        <summary>All states and DC · {year}</summary>
        <Table
          caption={'State values in ' + year}
          rows={visible}
          cols={[
            ['State', (r) => r.state],
            ['Sample', (r) => (r.excluded ? 'Excluded' : 'Included')],
            ['Expansion date', (r) => r.date ?? '', (r) => fullDate(r.date)],
            [label[k], (r) => r[k] ?? -1, (r) => (r.excluded ? 'Excluded' : value(r, k))],
            ['N', (r) => r.n ?? -1, (r) => (r.n == null ? '—' : int(r.n))],
          ]}
        />
      </details>
    </>
  )
}
