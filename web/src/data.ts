export const outcomes = ['anycov', 'medicaid', 'employed', 'hours'] as const
export type Outcome = (typeof outcomes)[number]
export type Metric = Outcome | 'uninsured' | 'workedhours'
export type MapMetric = Metric | 'expand' | 'unemp'
export const label: Record<MapMetric, string> = {
  anycov: 'Any insurance',
  medicaid: 'Medicaid coverage',
  employed: 'Employment',
  hours: 'Weekly hours',
  uninsured: 'Uninsured',
  workedhours: 'Hours among employed',
  expand: 'Expansion exposure',
  unemp: 'Unemployment rate',
}
export type Cohort = 'Adopters' | 'Comparison'
export const cohorts: Cohort[] = ['Adopters', 'Comparison']
export type Comparison = 'Never' | 'Not yet'
export type Estimate = { b: number; se: number; lo: number; hi: number; p: number }
export type Stat = Estimate & { outcome: Outcome; n: number }
export type Model = Stat & {
  spec: string
  label: string
  clusters: number | null
  wild: number | null
  holm?: number | null
}
export type EventStat = Estimate & { outcome: Outcome; comparison: Comparison; states: number }
export type ATT = EventStat & {
  pre_p: number
  average_duration: number
  annual_drift: number
  drift_low: number
  drift_high: number
  break_even_drift: number
}
export type EventPoint = EventStat & { event: number }
export type GroupTime = EventPoint & { cohort: number; year: number }
export type Entry = Record<Metric, number> & { year: number; weight: number; n: number; workers: number }
export type StateYear = { [K in keyof Entry]: Entry[K] | null } & {
  year: number
  region: string
  state: string
  statefip: number
  date: string | null
  cohort: number
  expand: number
  excluded: boolean
  unemp: number
}
export type Group = Entry &
  Partial<
    Record<
      | 'anycov_lo'
      | 'anycov_hi'
      | 'medicaid_lo'
      | 'medicaid_hi'
      | 'employed_lo'
      | 'employed_hi'
      | 'hours_lo'
      | 'hours_hi'
      | 'uninsured_lo'
      | 'uninsured_hi'
      | 'workedhours_lo'
      | 'workedhours_hi',
      number
    >
  > & { states: number; group: string; dimension: string; cohort: Cohort }
export type Summary = {
  variable: string
  n: number
  mean: number
  sd: number
  min: number
  median: number
  max: number
}
export type Subgroup = Stat & {
  dimension: string
  group: string
  clusters: number
  diff_p: number | null
  q: number | null
}
export type Results = {
  meta: {
    raw: number
    household: number
    n: number
    states: number
    years: number[]
    excluded: string[]
    missing: number
    weight: number
    some_college: number
    zeroed_positive: number
  }
  states: StateYear[]
  flow: { stage: string; n: number; removed: number }[]
  groups: Group[]
  summary: Summary[]
  models: Model[]
  replication: (Stat & {
    ref_b: number
    ref_se: number
    ref_p: number
    ref_lo: number
    ref_hi: number
    diff: number
    se_diff: number
    status: string
  })[]
  loo: (Stat & { state: string })[]
  subgroups: Subgroup[]
  events: EventPoint[]
  att: ATT[]
  cohorts: GroupTime[]
  cohort_tests: { outcome: Outcome; comparison: Comparison; p: number }[]
  trends: { outcome: Outcome; cohort: Cohort; year: number; raw: number; adjusted: number }[]
  dictionary: { variable: string; definition: string }[]
}
export type WithData = { data: Results }

export function validate(data: Results): Results {
  const { meta, models, states } = data
  const tables = [
    'states',
    'models',
    'replication',
    'loo',
    'groups',
    'events',
    'att',
    'cohorts',
    'cohort_tests',
    'trends',
    'subgroups',
    'dictionary',
    'flow',
    'summary',
  ] as const
  if (!meta?.n || !tables.every((key) => Array.isArray(data[key]) && data[key].length))
    throw Error('Incomplete release.')
  for (const year of meta.years) {
    const records = states.filter((row) => row.year === year)
    if (
      new Set(records.map((row) => row.state)).size !== records.length ||
      records.filter((row) => !row.excluded).length !== meta.states
    )
      throw Error('Invalid state coverage.')
  }
  if (states.reduce((acc, x) => acc + (x.n ?? 0), 0) !== meta.n)
    throw Error('The sample count does not reconcile.')
  for (const key of outcomes) {
    const main = models.filter((m) => m.outcome === key && m.spec === 'clustered')
    if (main.length !== 1 || main[0].n !== meta.n || !(main[0].lo <= main[0].b && main[0].b <= main[0].hi))
      throw Error('Invalid main estimate.')
  }
  return data
}
export const uniq = <T>(a: T[]) => [...new Set(a)]
export const int = (v: number) => v.toLocaleString('en-US', { maximumFractionDigits: 0 })
export const sign = (n: number, dp = 2) => {
  const abs = Math.abs(n).toFixed(dp)
  return (Number(abs) === 0 ? '' : n > 0 ? '+' : '−') + abs
}
export const isHours = (k: MapMetric) => k === 'hours' || k === 'workedhours'
export const unit = (k: MapMetric) => (isHours(k) ? 'h' : 'pp')
export const mul = (k: MapMetric) => (isHours(k) || k === 'unemp' ? 1 : 100)
export const rawValue = (k: MapMetric, v: number | null, d = 1) =>
  v == null ? '—' : (v * mul(k)).toFixed(d) + (isHours(k) ? ' h' : '%')
export const change = (k: MapMetric, v: number, d = 2) => sign(mul(k) * v, d) + ' ' + unit(k)
export const ci = (k: MapMetric, e: Estimate, d = 2) =>
  sign(mul(k) * e.lo, d) + ' to ' + sign(mul(k) * e.hi, d)
export const pval = (v: number | null | undefined) =>
  v == null || !Number.isFinite(v) ? '—' : v < 0.001 ? '<0.001' : v.toFixed(3)
export const fixed = (models: Model[], key: Outcome, spec = 'clustered') =>
  models.find((m) => m.spec === spec && m.outcome === key)!
export const weightFor = (k: Metric, g: Group) => (k === 'workedhours' ? g.workers : g.weight)

export type RecordRow = Record<string, unknown>
export function download(rows: RecordRow[], name: string) {
  if (!rows.length) return
  const keys = uniq(rows.flatMap((row) => Object.keys(row)))
  const encode = (v: unknown) => {
    if (v == null) return ''
    // Export labels as text even when spreadsheets mistake them for formulas.
    const safe = typeof v === 'string' && /^\s*[=+@-]/.test(v) ? "'" + v : String(v)
    return '"' + safe.replaceAll('"', '""') + '"'
  }
  const csv = [keys.join(','), ...rows.map((r) => keys.map((k) => encode(r[k])).join(','))].join('\r\n')
  const href = URL.createObjectURL(new Blob(['\ufeff', csv], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = href
  a.download = 'policylens-' + name + '.csv'
  a.click()
  window.setTimeout(() => URL.revokeObjectURL(href), 1000)
}
export const dimensionLabels: Record<string, string> = {
  All: 'All adults',
  Age: 'Age',
  Sex: 'Sex',
  Education: 'Education',
  Race: 'Race',
  Hispanic: 'Hispanic ethnicity',
  Married: 'Marital status',
  Children: 'Children',
  Region: 'Region',
  Baseline: 'Baseline coverage',
}
export const labelBy = (k: string) => dimensionLabels[k] ?? k
export const fullDate = (d: string | null) =>
  d
    ? new Date(d.slice(0, 10) + 'T00:00:00Z').toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        timeZone: 'UTC',
      })
    : 'No date supplied'
