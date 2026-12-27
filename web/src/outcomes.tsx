import { useState } from 'react'
import { CalendarDays, LandPlot, Users } from 'lucide-react'
import {
  change,
  ci,
  cohorts,
  fixed,
  int,
  isHours,
  label,
  labelBy,
  mul,
  outcomes,
  pval,
  rawValue,
  sign,
  uniq,
  weightFor,
  type Metric,
  type Outcome,
  type WithData,
} from './data'
import { Lines, Forest } from './charts'
import { Heading, Panel, Pick, Note, More, Export, Table, Toggle, Denomination } from './ui'

function Placebo({ data }: WithData) {
  const result = fixed(data.models, 'employed', 'placebo')
  return (
    <>
      A false 2012 start also predicts employment ({change('employed', result.b, 3)}, p {pval(result.p)}).
      Earlier differences weaken a causal reading.
    </>
  )
}
const proxy =
  'Medicaid coverage includes other public plans for low-income people or people with disabilities. It is self-reported, so administrative enrollment can differ.'
const laborPeriod =
  'Employment refers to the prior week. Usual hours refer to weeks worked over the prior 12 months. The original study assigns zero hours to respondents classified as non-employed.'
export function Overview({ data }: WithData) {
  const { meta, models, groups } = data
  const [metric, setMetric] = useState<Outcome>('anycov')
  const states = data.states.filter((row) => row.year === 2019 && !row.excluded)
  const adopters = states.filter((row) => row.cohort).length
  const rows = outcomes.map((k) => ({ ...fixed(models, k), k, name: label[k] }))
  const series = cohorts.map((name) => ({
    name,
    values: groups
      .filter((g) => g.dimension === 'All' && g.cohort === name)
      .map((g) => ({ x: g.year, y: g[metric] }))
      .sort((a, b) => a.x - b.x),
  }))
  return (
    <>
      <Heading title="Medicaid expansion, coverage and work">
        How did the Affordable Care Act’s Medicaid expansion affect insurance and labor supply for adults aged
        19–64 in the study’s high-school-or-less category?
      </Heading>
      <div className="scope">
        <span>
          <Users size={17} aria-hidden />
          <b>{int(meta.n)}</b> observations
        </span>
        <span>
          <LandPlot size={17} aria-hidden />
          <b>{meta.states}</b> states
        </span>
        <span>
          <CalendarDays size={17} aria-hidden />
          <b>2010–2019</b> American Community Survey
        </span>
      </div>
      <div className="cols overview">
        <Panel
          title="Estimated change after expansion"
          desc="Full-year exposure · State-clustered 95% confidence intervals"
          action={<Export name="main-estimates" rows={rows.map(({ name, k, ...row }) => row)} />}
        >
          <Forest rows={rows} caption="Four expansion estimates in percentage points and weekly hours" />
          <div className="panel-end">
            <span>pp = percentage points &nbsp; · &nbsp; h = hours</span>
            <More to="inference">Compare methods</More>
          </div>
        </Panel>
        <Panel title="Trends by state group" desc="Survey-weighted annual averages">
          <div className="inline-control">
            <Pick
              name="Series"
              values={outcomes}
              value={metric}
              onChange={setMetric}
              render={(v) => label[v]}
            />
          </div>
          <Lines
            series={series}
            k={metric}
            caption={label[metric] + ' for adopters and comparison states'}
            height={233}
          />
          <div className="panel-end">
            <span>
              {adopters} adopters by 2019 · {states.length - adopters} comparison states
            </span>
            <More to="map">Policy map</More>
          </div>
        </Panel>
      </div>
      <Panel
        title="Coverage rose while labor estimates remain uncertain"
        desc="Adjusted differences for a change from zero to full-year expansion, holding the model’s controls fixed."
      >
        <div className="reading">
          <div>
            <h3>Insurance coverage</h3>
            <p>
              For every 1,000 adults, the model estimates about{' '}
              <b>{Math.round(rows[0].b * 1000)} more with any insurance</b> and{' '}
              <b>{Math.round(rows[1].b * 1000)} more reporting Medicaid</b>. These categories overlap. The
              survey cannot trace people switching plans.
            </p>
            <More to="coverage">Explore coverage</More>
          </div>
          <div>
            <h3>Employment and hours</h3>
            <p>
              Employment changed by an estimated <b>{change('employed', rows[2].b)}</b>. Average hours shifted
              by <b>{sign(rows[3].b * 60, 1)} minutes a week</b>. Both intervals span zero, so modest gains or
              losses remain plausible.
            </p>
            <More to="labor">Explore labor supply</More>
          </div>
          <div>
            <h3>Interpreting the evidence</h3>
            <p>
              The study compares changes across states. Causal interpretation requires comparable untreated
              trends. <Placebo data={data} />
            </p>
            <More to="methods">Review assumptions</More>
          </div>
        </div>
      </Panel>
      <p className="fine">
        The broad education code also includes {int(meta.some_college)} adults reporting less than one year of
        college. {proxy} {laborPeriod}
      </p>
    </>
  )
}

export function Outcomes({ data, kind }: WithData & { kind: 'coverage' | 'labor' }) {
  const insurance = kind === 'coverage'
  const metrics: Metric[] = insurance
    ? ['anycov', 'medicaid', 'uninsured']
    : ['employed', 'hours', 'workedhours']
  const key = insurance ? 'Insurance coverage' : 'Labor market outcomes'
  const [metric, setMetric] = useState<Metric>(metrics[0])
  const [dimension, setDimension] = useState('All')
  const [sub, setSub] = useState('All')
  const { groups, models } = data
  const dims = uniq(groups.map((g) => g.dimension))
  const levels = (d: string) => uniq(groups.filter((g) => g.dimension === d).map((g) => g.group))
  const [bands, setBands] = useState(false)
  const records = groups
    .filter((g) => g.dimension === dimension && g.group === sub)
    .sort((a, b) => a.year - b.year)
  const series = cohorts
    .map((name) => ({
      name,
      values: records
        .filter((g) => g.cohort === name)
        .map((g) => ({
          x: g.year,
          y: g[metric],
          note: int(weightFor(metric, g)) + ' weighted adults',
          lo: bands ? g[`${metric}_lo`] : undefined,
          hi: bands ? g[`${metric}_hi`] : undefined,
        })),
    }))
    .filter((s) => s.values.length)
  const endpoints = series.flatMap((s) => {
    if (!s.values.length) return []
    const a = s.values[0].y,
      b = s.values.at(-1)!.y
    const last = records.find((g) => g.cohort === s.name && g.year === 2019)!
    return [
      { group: s.name, a, b, d: b - a, r: a === 0 ? null : (b - a) / a, denom: weightFor(metric, last) },
    ]
  })
  const specs = insurance ? (['anycov', 'medicaid'] as const) : (['employed', 'hours'] as const)
  const rows = specs.map((k) => ({ ...fixed(models, k), k, name: label[k] }))
  const conditional = models.find((m) => m.spec === 'employed_hours')
  return (
    <>
      <Heading title={key}>
        {insurance
          ? 'Compare annual coverage in states that expanded by 2019 and states without expansion during the study.'
          : 'Explore employment, average weekly hours and hours among workers in each group of states.'}
      </Heading>
      <div className="toolbar">
        <Pick name="Measure" values={metrics} value={metric} onChange={setMetric} render={(k) => label[k]} />
        <Pick
          name="Breakdown"
          values={dims}
          value={dimension}
          onChange={(d) => {
            setDimension(d)
            setSub(levels(d)[0])
          }}
          render={labelBy}
        />
        {dimension !== 'All' && (
          <Pick name="Group" values={levels(dimension)} value={sub} onChange={setSub} />
        )}
      </div>
      <div className="cols wide">
        <Panel
          title={label[metric] + ' over time'}
          desc={'Descriptive · ' + (sub === 'All' ? 'All adults in the study' : sub) + ' · Person-weighted'}
          action={<Export name={kind + '-series'} rows={records} />}
        >
          <Lines series={series} k={metric} caption={label[metric] + ' by adoption status'} height={260} />
          <label className="checks">
            <input type="checkbox" checked={bands} onChange={(e) => setBands(e.target.checked)} />
            Show 95% intervals across states
          </label>
          {bands && (
            <p className="fine">
              Intervals use a t reference and dispersion across states, separate from ACS sampling error.
              Fewer than three states leaves the interval unavailable.
            </p>
          )}
          {series.length < 2 && <Note>No comparison states are represented in this group.</Note>}
          <p className="fine">
            The denominator is the sum of person weights for{' '}
            {metric === 'workedhours' ? 'employed respondents' : 'eligible respondents'} in the selected group
            and year. Each year samples different people.
          </p>
        </Panel>
        <Panel title="Change over the decade" desc="2010 to 2019 · Descriptive, before adjustment">
          {endpoints.map((x) => (
            <div className="snapshot" key={x.group}>
              <h3>{x.group}</h3>
              <strong>{change(metric, x.d)}</strong>
              <span>
                {rawValue(metric, x.a)} → {rawValue(metric, x.b)}
              </span>
              <div>
                Relative change <b>{x.r == null ? '—' : sign(x.r * 100, 1) + '%'}</b>
              </div>
              <div>
                Weighted adults in 2019 <b>{int(x.denom)}</b>
              </div>
              {!isHours(metric) && (
                <div>
                  With this outcome <b>{int(x.denom * x.b)}</b>
                </div>
              )}
            </div>
          ))}
        </Panel>
      </div>
      <Panel
        title="Regression evidence"
        desc="Separate full-sample estimates · State-clustered 95% intervals · Descriptive filters above do not refit these models"
        action={<More to="equity">Subgroup estimates</More>}
      >
        <Forest rows={rows} caption="Adjusted effects across the full sample" />
        {insurance ? (
          <Note>
            {proxy} An increase of {change('anycov', rows[0].b)} in any coverage corresponds to{' '}
            {change('uninsured', -rows[0].b)} uninsured, with the sign and endpoints of the interval reversed.
          </Note>
        ) : (
          <Note>
            {laborPeriod} This zeroed positive past hours for {int(data.meta.zeroed_positive)} respondents. An
            interval spanning zero still permits positive and negative effects. <Placebo data={data} />
            {conditional && (
              <>
                {' '}
                Among employed respondents only, hours changed by {change('hours', conditional.b)} (95% CI{' '}
                {ci('hours', conditional)} h, p {pval(conditional.p)}). This selected group can change with
                policy.
              </>
            )}
          </Note>
        )}
      </Panel>
      <details className="details">
        <summary>Annual denominators and rates</summary>
        <Table
          caption="Annual comparison groups"
          rows={records}
          cols={[
            ['Year', (x) => x.year],
            ['Group', (x) => x.cohort],
            ['Sample N (all)', (x) => x.n, (x) => int(x.n)],
            ['Weighted adults', (x) => weightFor(metric, x), (x) => int(weightFor(metric, x))],
            [label[metric], (x) => x[metric], (x) => rawValue(metric, x[metric], 2)],
            [
              '95% CI across states',
              (x) => x[`${metric}_lo`] ?? -1,
              (x) =>
                x[`${metric}_lo`] == null
                  ? '—'
                  : rawValue(metric, x[`${metric}_lo`]!, 2) +
                    ' to ' +
                    rawValue(metric, x[`${metric}_hi`]!, 2),
            ],
          ]}
        />
      </details>
    </>
  )
}
