import { useState } from 'react'
import {
  change,
  ci,
  cohorts,
  fixed,
  int,
  label,
  labelBy,
  mul,
  pval,
  rawValue,
  sign,
  uniq,
  unit,
  type Comparison,
  type Estimate,
  type Model,
  type Outcome,
  type WithData,
} from './data'
import { Lines, Forest } from './charts'
import {
  Heading,
  Panel,
  Pick,
  Note,
  More,
  Export,
  Table,
  Toggle,
  Denomination,
  ModelTable,
  OutcomePick,
} from './ui'

const specNotes: Record<string, string> = {
  original:
    'Person-level heteroskedasticity-robust inference (HC1) replicates the historical standard errors.',
  clustered: 'CR1 allows errors to correlate within each state. Tests use 43 degrees of freedom.',
  adjusted:
    'Excludes unemployment, a potential channel through which expansion could affect the labor market.',
  unweighted:
    'Every respondent has the same weight. The target population can differ from the weighted model.',
  binary:
    'A state counts as exposed in any year with positive coverage of the policy, including partial years.',
  full: 'Only full implementation years count as treated. Partial years remain in the comparison period.',
  no_partial: 'Drops state-years with partial implementation before fitting the model.',
  younger: 'Ages 19–44 only.',
  older: 'Ages 45–64 only.',
  hs: 'Restricted to detailed education codes for high school diploma or GED.',
  strict: 'Removes respondents with some college but less than one year, detailed education code 65.',
  no_controls: 'Only state and year fixed effects and the policy measure are included.',
  trends:
    'Adds state-specific linear time trends. They can absorb both confounding trends and gradual policy effects.',
  placebo:
    'Assigns a false start in 2012 to eventual adopters and uses 2010–2013, before any included state expanded.',
  window: 'Restricts the panel to 2012–2018.',
  employed_hours:
    'Hours among employed respondents only. Participation in this subset may itself respond to policy.',
  past_hours:
    'Usual weekly hours as recorded over the prior year, including positive hours for some non-employed respondents.',
  logit: 'Logistic average marginal effect for employment with person-level robust uncertainty.',
  probit: 'Probit average marginal effect for employment with person-level robust uncertainty.',
  logit_clustered: 'Logistic average marginal effect for employment with state-clustered uncertainty.',
  probit_clustered: 'Probit average marginal effect for employment with state-clustered uncertainty.',
}
function estimateTitle(m: Model) {
  return m.spec === 'clustered' ? 'State clustering' : m.spec === 'original' ? 'Original HC1' : m.label
}
function comparisonRows(m: Model[]) {
  return m.map((row) => ({ ...row, k: row.outcome, name: estimateTitle(row) }))
}
function EventStudy({
  data,
  k,
  group,
  setGroup,
}: {
  data: WithData['data']
  k: Outcome
  group: Comparison
  setGroup: (v: Comparison) => void
}) {
  const [cohort, setCohort] = useState('All cohorts')
  const [trend, setTrend] = useState('Observed')
  const eligible = (r: { outcome: string; comparison: string }) => r.outcome === k && r.comparison === group
  const att = data.att.find(eligible)!
  const all = data.cohorts.filter(eligible)
  const years = uniq(all.map((r) => String(r.cohort))).sort()
  const cells = (
    cohort === 'All cohorts' ? data.events.filter(eligible) : all.filter((r) => String(r.cohort) === cohort)
  ).sort((a, b) => a.event - b.event)
  const points = cells.map((r) => ({
    x: r.event,
    y: r.b,
    lo: r.lo,
    hi: r.hi,
    note: r.event === -1 ? 'Reference year' : r.states + ' treated states',
  }))
  if (!points.some((p) => p.x === -1)) points.push({ x: -1, y: 0, lo: 0, hi: 0, note: 'Reference year' })
  const trendLines = cohorts.map((name) => ({
    name,
    values: data.trends
      .filter((r) => r.outcome === k && r.cohort === name && r.year < 2014)
      .sort((a, b) => a.year - b.year)
      .map((r) => ({ x: r.year, y: trend === 'Observed' ? r.raw : r.adjusted })),
  }))
  return (
    <>
      <Panel
        title="Event study"
        desc={'Group-time differences relative to first expansion · ' + label[k] + ' · ' + unit(k)}
        action={<Export rows={cells} name={'event-study-' + k} />}
      >
        <div className="toolbar inset">
          <Pick
            name="Comparison group"
            values={['Never', 'Not yet'] as const}
            value={group}
            onChange={setGroup}
            render={(v) => (v === 'Never' ? 'No expansion through 2019' : 'Untreated through comparison')}
          />
          <Pick
            name="First exposure"
            values={['All cohorts', ...years]}
            value={cohort}
            onChange={setCohort}
          />
        </div>
        <Lines
          k={k}
          event
          series={[{ name: cohort, values: points }]}
          caption="Group-time estimates relative to year minus one"
        />
        <p className="fine">
          Year −1 is the reference. Shading begins at exposure, including any partial first year. Support
          changes across horizons. Hover or focus on a point to check the number of contributing states.
        </p>
        {cohort !== 'All cohorts' && (
          <Note>
            The {cohort} cohort includes {cells[0].states} treated states.{' '}
            {cells[0].states < 5 ? 'With so few adopting states, interval estimates can be fragile. ' : ''}The
            selected cohort changes the chart and event table only. The two summaries below pool all cohorts.
          </Note>
        )}
        <div className="reading dual">
          <div>
            <h3>All cohorts · average after expansion</h3>
            <strong className="readout">{change(k, att.b)}</strong>
            <p>
              95% CI {ci(k, att)} {unit(k)} · p {pval(att.p)}. A weighted average of supported post-adoption
              comparisons, including partial years.
            </p>
          </div>
          <div>
            <h3>All cohorts · joint pre-trend test</h3>
            <strong className="readout">p {pval(att.pre_p)}</strong>
            <p>
              Years −4 through −2 vs. −1.{' '}
              {att.pre_p < 0.05
                ? 'These leads raise concerns about parallel trends.'
                : 'The test does not rule out meaningful differences in earlier trends.'}{' '}
              Small cohorts limit precision.
            </p>
          </div>
        </div>
        <Note>
          Comparisons use state averages from repeated cross-sections.{' '}
          {group === 'Never'
            ? 'Controls remained unexposed through 2019.'
            : 'Controls must remain untreated through the later of the cohort adoption year and the comparison year.'}{' '}
          Fixed 2010 population weights keep the state mix stable within cohorts. Large cohorts and more
          observed post years receive more aggregate weight. Timing contrasts and full-year exposure slopes
          answer different questions.
        </Note>
        <details>
          <summary>Compare cohorts at first exposure</summary>
          <Table
            caption="First exposure contrasts"
            rows={all.filter((r) => r.event === 0)}
            cols={[
              ['Cohort', (r) => r.cohort],
              ['Treated states', (r) => r.states],
              ['Estimate', (r) => r.b, (r) => change(k, r.b, 3)],
              ['95% CI', (r) => r.lo, (r) => ci(k, r, 3)],
              ['p', (r) => r.p, (r) => pval(r.p)],
            ]}
          />
          <p className="fine">
            The joint test of equal first-year effects has p {pval(data.cohort_tests.find(eligible)?.p)}.
            Cohorts differ in partial-year exposure and composition. A few treated states can dominate the
            smaller cohorts.
          </p>
        </details>
        <details>
          <summary>Sensitivity to a different untreated trend</summary>
          <p>
            If untreated changes for adopters differed from comparisons by ±
            {(att.annual_drift * mul(k)).toFixed(2)} {unit(k)} each year, the all-cohort point estimate would
            range from {change(k, att.drift_low)} to {change(k, att.drift_high)}. This hypothetical
            calculation uses {att.average_duration.toFixed(2)} years of weighted average exposure since
            baseline. The range is a scenario, separate from statistical uncertainty.
          </p>
        </details>
        <details>
          <summary>Event estimates and uncertainty</summary>
          <Table
            caption="Event time effects"
            rows={cells}
            cols={[
              ['Event year', (r) => r.event],
              ['Estimate', (r) => r.b, (r) => change(k, r.b, 3)],
              ['95% CI', (r) => r.lo, (r) => ci(k, r, 3)],
              ['p', (r) => r.p, (r) => (r.event === -1 ? '—' : pval(r.p))],
              ['Treated states', (r) => r.states],
            ]}
          />
        </details>
      </Panel>
      <Panel
        title="Before the first adoption"
        desc={label[k] + ' · 2010–2013 · States grouped by adoption through 2019'}
        action={
          <Toggle
            name="Trend adjustment"
            values={['Observed', 'Adjusted']}
            value={trend}
            onChange={setTrend}
          />
        }
      >
        <Lines series={trendLines} k={k} caption="Pre-period trends by adoption through 2019" height={212} />
        <p className="fine">
          {trend === 'Observed'
            ? 'Annual person-weighted averages.'
            : 'Demographic adjustment removes fitted differences in composition and adds back the overall mean.'}{' '}
          This diagnostic uses a common pre-period and a fixed grouping, regardless of the event-study
          controls selected above.
        </p>
      </Panel>
    </>
  )
}
export function Inference({ data }: WithData) {
  const [k, setK] = useState<Outcome>('anycov')
  const [alternative, setAlternative] = useState('att_never')
  const [comparison, setComparison] = useState<Comparison>('Never')
  function updateChoice(value: string) {
    setAlternative(value)
    if (value.startsWith('att_')) setComparison(value === 'att_never' ? 'Never' : 'Not yet')
  }
  const core = fixed(data.models, k)
  const original = fixed(data.models, k, 'original')
  const candidates = data.models.filter((m) => m.outcome === k && !['original', 'clustered'].includes(m.spec))
  const choices = [
    ...data.att
      .filter((r) => r.outcome === k)
      .map((r) => ({
        ...r,
        k,
        name: r.comparison === 'Never' ? 'Group-time ATT · never' : 'Group-time ATT · not yet',
        spec: r.comparison === 'Never' ? 'att_never' : 'att_later',
        explain:
          'Average change after adoption, including partial years. Controls ' +
          (r.comparison === 'Never'
            ? 'remain unexposed through 2019.'
            : 'remain unexposed through the comparison.') +
          ' This target differs from a full-year exposure slope.',
      })),
    ...comparisonRows(candidates).map((m) => ({ ...m, explain: specNotes[m.spec] })),
  ]
  const other = choices.find((m) => m.spec === alternative) ?? choices[0]
  const rows = [...comparisonRows([original, core]), other]
  return (
    <>
      <Heading title="Causal inference explorer">
        Compare model choices and uncertainty for one outcome. Each estimate uses a fixed, precomputed
        specification.
      </Heading>
      <div className="toolbar">
        <OutcomePick
          value={k}
          onChange={(v) => {
            setK(v)
            updateChoice('att_never')
          }}
        />
        <Pick
          name="Alternative specification"
          value={other.spec}
          values={choices.map((m) => m.spec)}
          onChange={updateChoice}
          render={(spec) => choices.find((m) => m.spec === spec)!.name}
        />
      </div>
      <Panel
        title={label[k] + ' across models'}
        desc={
          <>
            Nominal 95% intervals · <Denomination k={k} />
          </>
        }
        action={<Export name={'comparison-' + k} rows={rows} />}
      >
        <Forest rows={rows} caption="Compare original, clustered and alternative models" />
        <div className="reading dual">
          <div>
            <h3>What changes with clustering?</h3>
            <p>
              The point estimate stays fixed. The state-clustered standard error is{' '}
              <b>{(core.se / original.se).toFixed(1)} times</b> the original. People in a state share policy
              changes and economic shocks. The test treats {data.meta.states} state clusters as independent.
            </p>
          </div>
          <div>
            <h3>{other.name}</h3>
            <p>
              {other.explain}{' '}
              {!other.spec.startsWith('att_') && (
                <>
                  The estimate is {change(k, other.b)} with a 95% interval from {ci(k, other)} {unit(k)}.
                </>
              )}
            </p>
          </div>
        </div>
        <Note>
          Primary model · Person weights, state and year fixed effects, demographic controls and unemployment.
          Exposure is the share of a calendar year under expansion. {specNotes.clustered} Without stable
          untreated trends, concurrent reforms can bias these comparisons.
        </Note>
        <details>
          <summary>Model table and statistical tests</summary>
          <ModelTable rows={rows} />
          <p className="fine">
            Primary p {pval(core.p)} · Holm-adjusted p {pval(core.holm)} for four primary outcomes · wild
            cluster bootstrap p {pval(core.wild)}. Intervals are pointwise.{' '}
            {other.spec.startsWith('att_') &&
              'The group-time estimate uses state means, so a single regression N does not apply. '}
            <More to="methods">Model equations</More>
          </p>
        </details>
      </Panel>
      <EventStudy
        data={data}
        k={k}
        group={comparison}
        setGroup={(v) => {
          setComparison(v)
          if (alternative.startsWith('att_')) setAlternative(v === 'Never' ? 'att_never' : 'att_later')
        }}
      />
    </>
  )
}

export function Equity({ data }: WithData) {
  const [k, setK] = useState<Outcome>('anycov')
  const [d, setD] = useState('Age')
  const dims = uniq(data.subgroups.map((r) => r.dimension))
  const rows = data.subgroups.filter((r) => r.dimension === d && r.outcome === k).sort((a, b) => b.b - a.b)
  const differences = data.groups.filter((r) => r.dimension === d)
  const rate = (g: string, t: number) => {
    const sectors = differences.filter((r) => r.group === g && r.year === t)
    const denominator = sectors.reduce((s, r) => s + r.weight, 0)
    return denominator ? sectors.reduce((s, r) => s + r[k] * r.weight, 0) / denominator : null
  }
  const short = rows.find((r) => r.clusters < 20)
  return (
    <>
      <Heading title="Health equity and subgroups">
        Compare within-group estimates and test whether they differ. These exploratory analyses can reflect
        changing group composition.
      </Heading>
      <div className="toolbar">
        <OutcomePick value={k} onChange={setK} />
        <Pick name="Breakdown" values={dims} value={d} onChange={setD} render={labelBy} />
      </div>
      <div className="cols wide">
        <Panel
          title={label[k] + ' by ' + labelBy(d).toLowerCase()}
          desc={
            <>
              State-clustered 95% intervals · <Denomination k={k} />
            </>
          }
          action={<Export rows={rows} name={'equity-' + d + '-' + k} />}
        >
          <Forest
            rows={rows.map((r) => ({
              ...r,
              k,
              name: r.group,
              note: 'N = ' + int(r.n) + ' · ' + r.clusters + ' states',
            }))}
            caption="Model estimates by group"
          />
        </Panel>
        <Panel title="Do the estimates differ?" desc="Joint test of equal expansion coefficients">
          <dl className="stats">
            <div>
              <dt>Omnibus p</dt>
              <dd>{pval(rows[0]?.diff_p)}</dd>
            </div>
            <div>
              <dt>Adjusted q</dt>
              <dd>{pval(rows[0]?.q)}</dd>
            </div>
          </dl>
          <p>
            {rows[0]?.q == null
              ? 'This comparison cannot be reliably estimated.'
              : rows[0].q < 0.05
                ? 'Evidence of differences survives the 5% false discovery rate adjustment.'
                : 'Differences are inconclusive after adjustment. The test cannot establish equal responses.'}
          </p>
          <p className="fine">
            Benjamini–Hochberg adjustment across outcome and dimension tests. Intervals are for individual
            groups. Use the joint test to compare them.
          </p>
        </Panel>
      </div>
      <Panel
        title="Observed differences and model estimates"
        desc="Weighted levels across both state groups. The final columns report adjusted policy contrasts."
      >
        <Table
          caption="Descriptive changes versus estimated exposure effects"
          rows={rows}
          cols={[
            ['Group', (r) => r.group],
            ['2010', (r) => rate(r.group, 2010) ?? -1, (r) => rawValue(k, rate(r.group, 2010))],
            ['2019', (r) => rate(r.group, 2019) ?? -1, (r) => rawValue(k, rate(r.group, 2019))],
            ['Estimate', (r) => r.b, (r) => change(k, r.b, 3)],
            ['95% CI', (r) => r.lo, (r) => ci(k, r, 3)],
            ['p', (r) => r.p, (r) => pval(r.p)],
            ['N', (r) => r.n, (r) => int(r.n)],
          ]}
        />
        <Note>
          {short
            ? 'One or more groups contain fewer than 20 states. Inference with few clusters is especially fragile. '
            : ''}
          Policy variation depends on the number and timing of adopting states. Small groups can be unstable
          even with many respondents.{' '}
          {d === 'Baseline'
            ? 'Baseline strata split states by the median 2010 state coverage rate. Grouping on initial coverage can induce regression to the mean. This measure cannot track a person’s prior insurance.'
            : d === 'Region'
              ? 'The Northeast has no non-adopter states in this sample. Its estimate relies on differences in timing.'
              : 'Groups are defined at interview. Different people respond each year.'}
        </Note>
      </Panel>
    </>
  )
}
export function Robustness({ data }: WithData) {
  const [k, setK] = useState<Outcome>('anycov')
  const [section, setSection] = useState('All models')
  const families: Record<string, string[]> = {
    'All models': [],
    Timing: ['binary', 'full', 'no_partial', 'window', 'placebo'],
    Population: ['younger', 'older', 'strict', 'hs', 'employed_hours', 'past_hours'],
    Model: [
      'original',
      'adjusted',
      'unweighted',
      'no_controls',
      'trends',
      'logit',
      'probit',
      'logit_clustered',
      'probit_clustered',
    ],
  }
  const rows = data.models.filter(
    (m) =>
      m.outcome === k &&
      (section === 'All models' || m.spec === 'clustered' || families[section].includes(m.spec)),
  )
  const main = fixed(data.models, k),
    raw = fixed(data.models, k, 'original')
  const loo = data.loo
    .filter((m) => m.outcome === k)
    .sort((a, b) => Math.abs(b.b - main.b) - Math.abs(a.b - main.b))
  const lower = Math.min(...loo.map((m) => m.b)),
    upper = Math.max(...loo.map((m) => m.b))
  const conclusion = (m: Estimate) => (m.lo > 0 ? 'above' : m.hi < 0 ? 'below' : 'crosses')
  return (
    <>
      <Heading title="Robustness and model comparison">
        Inspect how the estimate moves when timing, controls, weights or the population change. The results
        include null and placebo estimates.
      </Heading>
      <div className="toolbar">
        <OutcomePick value={k} onChange={setK} />
        <Pick
          name="Specification family"
          values={Object.keys(families)}
          value={section}
          onChange={setSection}
        />
      </div>
      <Panel
        title={label[k] + ' sensitivity'}
        desc={
          <>
            <Denomination k={k} /> · Nominal 95% intervals · The placebo is a pre-period diagnostic.
          </>
        }
        action={<Export name={'robustness-' + k} rows={rows} />}
      >
        <Note>
          The original interval {conclusion(raw) === 'crosses' ? 'crosses' : 'lies ' + conclusion(raw)} zero.
          The state-clustered interval{' '}
          {conclusion(main) === 'crosses' ? 'crosses' : 'lies ' + conclusion(main)} zero. Alternative samples
          and exposure definitions can change the target of estimation.{' '}
          {k === 'employed' && (
            <>
              The 2012 placebo is {change(k, fixed(data.models, k, 'placebo').b, 3)} (p{' '}
              {pval(fixed(data.models, k, 'placebo').p)}), a warning about pre-existing differences.
            </>
          )}
        </Note>
        <Forest rows={comparisonRows(rows)} caption="Specification comparison" />
        <details open>
          <summary>Estimates, uncertainty and sample sizes</summary>
          <ModelTable rows={comparisonRows(rows)} />
        </details>
        <details>
          <summary>How the specifications differ</summary>
          <dl className="dictionary">
            {rows.map((r) => (
              <div key={r.spec}>
                <dt>{r.label}</dt>
                <dd>{specNotes[r.spec]}</dd>
              </div>
            ))}
          </dl>
        </details>
      </Panel>
      <Panel
        title="Leave one state out"
        desc="Five largest absolute shifts from the primary estimate"
        action={<Export rows={loo} name={'leave-one-out-' + k} />}
      >
        <p>
          Estimates range from <b>{change(k, lower, 3)}</b> to <b>{change(k, upper, 3)}</b> when dropping a
          single state. The largest shift follows omission of <b>{loo[0].state}</b>.
        </p>
        <Forest
          rows={loo.slice(0, 5).map((m) => ({ ...m, k, name: 'Omit ' + m.state }))}
          caption="Estimates after omitting each influential state"
        />
        <details>
          <summary>All {loo.length} omissions</summary>
          <Table
            caption="Leave-one-out analysis"
            rows={loo}
            cols={[
              ['Omitted state', (r) => r.state],
              ['Estimate', (r) => r.b, (r) => change(k, r.b, 3)],
              ['Shift', (r) => r.b - main.b, (r) => change(k, r.b - main.b, 3)],
              ['95% CI', (r) => r.lo, (r) => ci(k, r, 3)],
              ['p', (r) => r.p, (r) => pval(r.p)],
              ['N', (r) => r.n, (r) => int(r.n)],
            ]}
          />
        </details>
      </Panel>
    </>
  )
}
