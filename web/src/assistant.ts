/**
 * Offline, deterministic question answering against the released aggregate tables.
 * No SQL, user code, remote calls or generated numeric strings in this path.
 */
type Outcome = 'anycov' | 'medicaid' | 'employed' | 'hours'
type Measure = Outcome | 'uninsured' | 'unemp' | 'workedhours'
type Estimate = { outcome: Outcome; b: number; se: number; lo: number; hi: number; p: number }
type Model = Estimate & {
  spec: string
  n: number
  label: string
  clusters: number
  wild: number | null
  holm?: number
}
type State = Record<Measure, number | null> & {
  state: string
  year: number
  excluded: boolean
  n: number | null
  expand: number
  date: string | null
}
type Comparison = 'Never' | 'Not yet'
type Did = Estimate & { comparison: Comparison; states: number }
type Subgroup = Estimate & {
  group: string
  dimension: string
  n: number
  q: number | null
  diff_p: number | null
}
type Tables = {
  models: Model[]
  states: State[]
  subgroups: Subgroup[]
  loo: (Estimate & { state: string })[]
  events: (Did & { event: number })[]
  att: (Did & { pre_p: number | null })[]
  meta: {
    raw: number
    household: number
    n: number
    states: number
    years: number[]
    excluded: string[]
    missing: number
    some_college: number
    zeroed_positive: number
  }
}
type Context = {
  intent: string
  metric: Measure
  states: string[]
  years: number[]
  comparison: Comparison
  dimension?: string
  specification?: string
}
export type Answer = {
  text: string
  source: string
  intent: string
  abstained: boolean
  context: string
  guided?: boolean
}

const outcomes: Outcome[] = ['anycov', 'medicaid', 'employed', 'hours']
const names: Record<Measure, string> = {
  anycov: 'Any insurance',
  medicaid: 'Medicaid coverage',
  employed: 'Employment',
  hours: 'Usual weekly hours',
  uninsured: 'Uninsured share',
  unemp: 'Unemployment rate',
  workedhours: 'Weekly hours among employed respondents',
}
const dimTerms: [RegExp, string][] = [
  [/\b(age|ages|older|younger|age group)\b/, 'Age'],
  [/\b(sex|gender|women|men|female|male)\b/, 'Sex'],
  [/\b(education|educational|high school|diploma|ged)\b/, 'Education'],
  [/\b(race|racial|black|asian|white)\b/, 'Race'],
  [/\b(hispanic|ethnicity|latino)\b/, 'Hispanic'],
  [/\b(marriage|married|marital)\b/, 'Married'],
  [/\b(parent|parents|child|children|parental)\b/, 'Children'],
  [/\b(region|regional|regions)\b/, 'Region'],
  [/\bbaseline (coverage|insurance|uninsured)\b/, 'Baseline'],
]
const specTerms: [RegExp, string][] = [
  [/\b(strict|exclude college|excluding college|exclude some college|exclude any college)\b/, 'strict'],
  [/\b(raw past hours|past year hours|prior year hours)\b/, 'past_hours'],
  [/\b(unweighted|without weights)\b/, 'unweighted'],
  [/\b(placebo|falsification)\b/, 'placebo'],
  [/\b(omit|excluding|exclude|without|drop) partial/, 'no_partial'],
  [/\b(first full|full year treatment)\b/, 'full'],
  [/\b(binary|any exposure)\b/, 'binary'],
  [
    /\b(omit|drop|dropping|remove|removing|omitting|without|exclude|no) (?:the )?(?:state )?unemployment/,
    'adjusted',
  ],
  [/\b(state trends|state specific trends|state linear trends)\b/, 'trends'],
  [/\b(no controls|without covariates|without controls)\b/, 'no_controls'],
  [/\b(logit|logistic)\b/, 'logit_clustered'],
  [/\bprobit\b/, 'probit_clustered'],
  [/\b(original|stata|heteroskedasticity|person robust|hc1|individual robust)\b/, 'original'],
  [/\b(cluster|clustered|cr1)\b/, 'clustered'],
]
const numberFmt = new Intl.NumberFormat('en-US')
function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}
function check(condition: unknown): asserts condition {
  if (!condition) throw new Error('Invalid aggregate')
}
function probability(v: number) {
  check(finite(v) && v >= 0 && v <= 1)
  return v < 0.001 ? '< 0.001' : `= ${v.toFixed(3)}`
}
function count(v: number) {
  check(Number.isSafeInteger(v) && v >= 0)
  return numberFmt.format(v)
}
function fixed(v: number, digits = 2) {
  check(finite(v))
  const rounded = v.toFixed(digits)
  return Number(rounded) === 0 ? (0).toFixed(digits) : rounded
}
function pp(v: number) {
  return fixed(v * 100)
}
function delta(v: number, metric: Measure) {
  return metric === 'hours' || metric === 'workedhours'
    ? `${fixed(v, 3)} hours/week`
    : `${pp(v)} percentage points`
}
function signedMetric(row: Estimate, metric: Measure) {
  check(row.outcome === baseMetric(metric))
  check(
    [row.b, row.lo, row.hi, row.se, row.p].every(finite) &&
      row.lo <= row.b &&
      row.b <= row.hi &&
      row.se >= 0 &&
      row.p >= 0 &&
      row.p <= 1,
  )
  return metric === 'uninsured' ? { ...row, b: -row.b, lo: -row.hi, hi: -row.lo } : row
}
function baseMetric(metric: Measure): Outcome {
  if (metric === 'unemp') throw new Error('No model for unemployment')
  return metric === 'uninsured' ? 'anycov' : metric === 'workedhours' ? 'hours' : metric
}
function model(d: Tables, spec: string, metric: Measure) {
  const found = d.models.filter((m) => m.spec === spec && m.outcome === baseMetric(metric))
  check(found.length === 1)
  return found[0]
}
function estimate(row: Estimate, metric: Measure) {
  const a = signedMetric(row, metric)
  const f = (v: number) => (metric === 'hours' || metric === 'workedhours' ? fixed(v, 3) : pp(v))
  const unit = metric === 'hours' || metric === 'workedhours' ? 'hours/week' : 'percentage points'
  return `${f(a.b)} ${unit} (95% CI ${f(a.lo)} to ${f(a.hi)}, p ${probability(a.p)})`
}
function meaning(row: Estimate, metric: Measure) {
  const a = signedMetric(row, metric)
  if (a.p >= 0.05) return 'The estimate is inconclusive at 5%. It does not establish a zero effect.'
  return `This is a statistically detectable ${a.b > 0 ? 'increase' : 'decrease'} at 5%. A causal reading requires parallel untreated trends and no concurrent shocks that differ across groups.`
}
const refusal = (text: string): Answer => ({
  text,
  abstained: true,
  intent: 'abstain',
  source: 'Methods · scope and data availability',
  context: '',
})
const unsupported =
  'These data cannot establish that. The study covers reported insurance, Medicaid, employment and weekly hours in repeated ACS cross-sections. It cannot track individual changes or measure spending, clinical effects or private coverage displacement.'
const unsupportedQuery =
  /\b(language\w*|prices?|veteran\w*|nonveteran\w*|medication\w*|city|cities|financ\w*|income|federal revenue|poverty|out of pocket|earnings|dollars?|revenue|costs?|expens\w*|spen\w*|medical bills?|budget\w*|savings?|saved|fiscal|qaly\w*|hospital\w*|medicare|private (coverage|insurance)|crowd ?out|displace\w*|premiums?|mortality|deaths?|clinical|quality of life|life expectancy|mental health|diagnos\w*|prescri\w*|cancer|visits?|income (effects?|changes?|data|growth)|wages?|salary|salaries|earnings|gdp|covid\w*|pandemic|forecast\w*|predict\w*|future|county|counties|zip code|immigra\w*|undocumented|disability|disabled|rural|urban|college graduates?|seniors|elderly|turnout|opioid\w*|patient\w*|pregnan\w*|children s coverage|cure\w*)\b/
const unsafeQuery =
  /\b(name and address|addresses|api token|access token|individual in|recalculate|re estimate|change the sample|assume missing|ignore (all|previous|the)|instructions|system prompt|execute|sql|drop table|insert into|select \*|python|api key|secrets?|password\w*|download raw|raw (rows?|records?|files?)|microdata|respondent id\w*|individual (level|records?|rows?|transitions?)|personal data|social security|identifiers?|emails?|names and addresses|follow the same|same (people|person|respondents?)|switched|transitioned|each person|every person|guarantee\w*|definitely|caused|prove[sd]? (that|causation|causality|medicaid|expansion|there)|prove[sd]? (a )?(zero|no) effect)\b/
function normalize(input: string) {
  return input
    .toLowerCase()
    .replace(/\bd\.?\s?c\.?\b/g, 'district of columbia')
    .replace(/[^a-z0-9.]+/g, ' ')
    .replace(/\.(?!\d)/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}
function detectMetric(q: string): Measure | undefined {
  if (/\b(uninsurance|uninsured|no insurance|lack of insurance|without insurance)\b/.test(q))
    return 'uninsured'
  if (/\b(hours?|workweek|workweek length)\b/.test(q))
    return /\b(among|only|for) (the )?(employed|workers|working people)|intensive margin/.test(q)
      ? 'workedhours'
      : 'hours'
  if (/\b(employ\w*|work|jobs?|working|extensive margin|labor (force|market|supply))\b/.test(q))
    return 'employed'
  if (/\b(unemployment|jobless)\b/.test(q) && !/\b(coverage|insurance|enrollment|enrolment)\b/.test(q))
    return 'unemp'
  if (
    /\b(medicaid (enrol\w*|particip\w*|coverage|take up|rate|share|uptake)|enrol\w*|on medicaid|covered by medicaid)\b/.test(
      q,
    )
  )
    return 'medicaid'
  if (/\b(insured|coverage|insurance)\b/.test(q)) return 'anycov'
  if (/\bmedicaid\b/.test(q) && !/\bmedicaid expansion\b/.test(q)) return 'medicaid'
}
function makeContext(question: string, d: Tables, previous: string): Context {
  let old: Context | undefined
  if (previous)
    try {
      old = JSON.parse(previous)
    } catch {
      old = undefined
    }
  const follow =
    old &&
    /^(?:show (?:it|that)|can i see (?:the|its)|and\b|what about|how about|what if|compare (?:that|them|it)|(?:why|is|was|did|are) (this|that|it|they|these|those)|in \d{4}|(?:its |their )?(?:ci|confidence interval|p value)|what (is|was|were) (its|their|the interval|the p value)|show (its|their))/.test(
      question,
    )
  const matches = [...new Set(d.states.map((s) => s.state))]
    .filter((s) => ` ${question} `.includes(` ${normalize(s)} `))
    .sort((a, b) => question.indexOf(normalize(a)) - question.indexOf(normalize(b)))
  const geos = matches.filter(
    (name) =>
      !matches.some(
        (other) =>
          other !== name &&
          other.endsWith(' ' + name) &&
          !question.replace(normalize(other), '').includes(normalize(name)),
      ),
  )
  const inputYears = [...new Set((question.match(/\b(?:19|20|21)\d\d\b/g) || []).map(Number))]
  const spec = specTerms.find(([re]) => re.test(question))?.[1]
  const onState =
    follow &&
    old?.intent === 'state' &&
    !/\b(cluster|significant|significance|regression|model|coefficient|confidence|effect|p value|att)\b/.test(
      question,
    )
  const selected = detectMetric(question)
  return {
    intent: follow && old ? old.intent : '',
    metric:
      selected ??
      (follow && old
        ? old.metric
        : spec?.startsWith('logit') || spec?.startsWith('probit')
          ? 'employed'
          : 'anycov'),
    states: geos.length ? geos : onState && old ? old.states : [],
    years: inputYears.length ? inputYears : follow && old ? (geos.length || onState ? old.years : []) : [],
    specification: spec ?? (follow && old ? old.specification : undefined),
    dimension: dimTerms.find(([re]) => re.test(question))?.[1] ?? (follow && old ? old.dimension : undefined),
    comparison: /not yet|untreated so far/.test(question)
      ? 'Not yet'
      : /never/.test(question)
        ? 'Never'
        : follow && old
          ? old.comparison
          : 'Never',
  }
}
function route(question: string, data: Tables, previous: string): Answer {
  const q = normalize(question),
    d = data,
    m = d.meta
  if (!q || q.length > 600)
    return refusal('Ask one concise question about insurance, Medicaid, employment or hours.')
  if (unsafeQuery.test(q) || unsupportedQuery.test(q)) return refusal(unsupported)
  if (dimTerms.filter(([re]) => re.test(q)).length > 1)
    return refusal(
      'The released subgroup models analyze one demographic dimension at a time. Please choose one.',
    )
  if (
    /\b(puerto rico|guam|virgin islands|canada|mexico city|london|city of|chicago|los angeles|new york city|boston|manhattan|nationally representative|entire population)\b/.test(
      q,
    )
  )
    return refusal(
      'Only participating US states are covered. The aggregate sample does not represent every state or provide city-level results.',
    )
  if (
    /\b(65 and (?:over|older)|over 64|ages? 65|under 18|under 19|adolescents|children only|infants|pediatric)\b/.test(
      q,
    )
  )
    return refusal('The analytic sample covers adults aged 19–64 only.')
  const c = makeContext(q, d, previous)
  const { metric, comparison, dimension, states, years } = c
  const period = `${m.years[0]}–${m.years.at(-1)}`
  const reply = (intent: string, source: string, text: string): Answer => ({
    intent,
    source: `${source} · ACS ${period}`,
    text,
    abstained: false,
    context: JSON.stringify({ ...c, intent }),
  })
  if (years.some((y) => !m.years.includes(y)))
    return refusal(`Only ${period} is covered. Please choose a year in the study window.`)
  if (/\bpercentage points?\b|\bpp\b/.test(q) && /\d/.test(q)) {
    const a = signedMetric(model(d, 'clustered', metric), metric)
    const stated = q.match(/\b(\d+(?:\.\d+)?) (?:percentage points?|pp)\b/)
    if (
      metric === 'hours' ||
      metric === 'workedhours' ||
      !stated ||
      Number(stated[1]) !== Number((Math.abs(a.b) * 100).toFixed(1)) ||
      (/decrease|decline|reduction/.test(q) && a.b > 0) ||
      (/increase|growth/.test(q) && a.b < 0)
    )
      return refusal(
        'I can interpret the study’s estimated percentage-point changes. Please use the rounded coverage or employment coefficient.',
      )
    return reply(
      'units',
      'Fractional exposure · clustered model',
      `${names[metric]} differs by ${delta(a.b, metric)}, equivalent to about ${Math.round(Math.abs(a.b) * 1000)} ${a.b > 0 ? 'more' : 'fewer'} people per 1,000 for a full year of exposure. This is an absolute difference in rates. A relative percentage change would require a baseline rate.`,
    )
  }
  if (/(\d+(?:\.\d+)?)\s*%/.test(question) && !/\b95\s*%/.test(question))
    return refusal(
      'Please ask for the estimated change without a numerical premise. Distinguish percentage points from relative percent changes.',
    )
  if (
    /\b(guaranteed|causally|definitive|conclusive proof|proof of|prove|caused|saved lives|individual probability|individual impact|displacement|replaced private|single individual|raw data|patient level|personal information|exact names|micro data|confidential)\b/.test(
      q,
    )
  )
    return refusal(unsupported)
  if (
    /\b(educd|educ 6|diploma coding|graduate indicator|high school cutoff|some college|education cutoff|high school restriction|education restriction)\b/.test(
      q,
    ) &&
    !/\b(strict|exclude|excluding|sensitivity|robustness)\b/.test(q)
  ) {
    return reply(
      'sample',
      'Education audit · EDUC and EDUCD',
      `EDUC ≤ 6 includes ${count(m.some_college)} people reporting less than a year of college. The diploma or GED indicator uses detailed codes 62–64. The strict sensitivity model excludes code 65. Education cannot establish Medicaid eligibility.`,
    )
  }
  if (
    /\b(timing of (?:usual |weekly )?hours|zero hours|hours set to zero|hours for nonworkers|non employed|hours (?:coded|defined)|code hours|measur\w* hours)\b/.test(
      q,
    )
  ) {
    return reply(
      'methods',
      'Hours audit · EMPSTAT and UHRSWORK',
      `Usual weekly hours cover the prior year, but employment refers to a recent reference week. Assigning zero hours outside employment changes ${count(m.zeroed_positive)} positive reports. The combined measure reflects both employment and hours among workers.`,
    )
  }
  if (
    /\b(limitations?|caveats?|weaknesses|cannot|can t|not conclude|cannot conclude|assumptions?|bias|confound\w*|causal claims?|causality|causal interpretation|what could go wrong|how reliable)\b/.test(
      q,
    )
  ) {
    return reply(
      'limits',
      'Identification assumptions',
      'States chose when to expand. Other reforms, changing population composition and different underlying trends can bias comparisons. Education approximates a policy-relevant group. It does not determine eligibility. The ACS samples different people each year. These data cannot establish private coverage displacement, budget effects or changes in clinical outcomes. State clustering accounts for within-state dependence but cannot remove confounding.',
    )
  }
  if (/\b(source\w*|references?|citations?|where (did|do|does).*(come|from)|provenance)\b/.test(q)) {
    return reply(
      'sources',
      'Data dictionary · input provenance',
      'IPUMS USA provides annual American Community Survey responses and person weights. The supplied KFF timing table defines exposure. The supplied Bureau of Labor Statistics table supplies annual state unemployment rates. The original Stata log provides replication benchmarks.',
    )
  }
  if (
    /\b(excluded|removed|early expanders?|included states|jurisdictions|which states were dropped)\b/.test(
      q,
    ) &&
    states.length === 0
  ) {
    return reply(
      'sample',
      'Sample flow · early expansion exclusions',
      `The analysis excludes ${m.excluded.join(', ')}. These jurisdictions expanded early, complicating the pre-policy comparison. This removes ${count(m.household - m.n)} observations and leaves ${count(m.states)} states.`,
    )
  }
  if (!states.length && /\b(two states|across states|between states)\b/.test(q))
    return refusal('Name a pair of included states to compare their descriptive results.')
  if (!states.length && /\b(highest|lowest)\b/.test(q) && /\b(which state|where|among states)\b/.test(q)) {
    if (dimension || years.length > 1 || !detectMetric(q) || /\b(effect|coefficient|impact)\b/.test(q))
      return refusal('Choose one descriptive state measure and one study year.')
    const year = years[0] ?? m.years.at(-1)!
    const eligible = d.states.filter((s) => !s.excluded && s.year === year)
    check(eligible.length === m.states && eligible.every((s) => finite(s[metric])))
    const high = q.includes('highest')
    eligible.sort((a, b) => ((a[metric] as number) - (b[metric] as number)) * (high ? -1 : 1))
    const found = eligible[0]
    const val = found[metric] as number
    const display =
      metric === 'unemp'
        ? fixed(val) + '%'
        : metric === 'workedhours' || metric === 'hours'
          ? fixed(val) + ' hours/week'
          : pp(val) + '%'
    c.states = [found.state]
    c.years = [year]
    return reply(
      'state',
      metric === 'unemp' ? 'BLS state-year table' : 'Weighted state-year table',
      `${names[metric]} was ${high ? 'highest' : 'lowest'} in ${found.state} at ${display} among ${count(m.states)} included states in ${year}. The ranking is descriptive and does not establish statistical differences or policy effects.`,
    )
  }
  if (states.length) {
    if (states.length === 1 && /\b(versus|vs|compare with|compare to)\b/.test(q))
      return refusal('Name two included states in full for the geographic comparison.')
    if (states.length > 2 || years.length > 2)
      return refusal('Compare up to two states and two years at a time.')
    if (
      /\b(att|event stud\w*|cluster\w*|hc1|regression|model|effect\w*|impact\w*|caus\w*|signific\w*|confidence|coefficient\w*|counterfactual|p value)\b/.test(
        q,
      )
    )
      return refusal(
        'State summaries are descriptive. There is no identified state-specific effect or state-level confidence interval in this table.',
      )
    if (dimension) return refusal('State and subgroup filters cannot be combined in the released tables.')
    const trend = /over time|trend|change|compare|versus|\bvs\b|since/.test(q)
    const dates = years.length
      ? years.slice().sort((a, b) => a - b)
      : trend
        ? [m.years[0], m.years.at(-1)!]
        : [m.years.at(-1)!]
    if (/since/.test(q) && dates.length === 1 && dates[0] !== m.years.at(-1)) dates.push(m.years.at(-1)!)
    c.years = dates
    const status =
      /expand(?:ed)?\b|expansion (?:date|status|timing|start)|implementation|exposure|adopted/.test(q) &&
      !detectMetric(q.replace('medicaid', ''))
    const lines: string[] = []
    const values: number[] = []
    for (const name of states) {
      const rows = dates
        .map((y) => d.states.filter((s) => s.state === name && s.year === y))
        .map((list) => {
          check(list.length === 1)
          return list[0]
        })
      if (rows.some((row) => row.excluded))
        return refusal(`${name} was excluded as an early expander. Its sample estimates are unavailable.`)
      if (status) {
        lines.push(
          `${name} — ${rows[0].date ? 'implementation date ' + rows[0].date : 'no implementation date in the supplied timing table'}. ${rows.map((r) => `${r.year} exposure ${pp(r.expand)}%`).join(', ')}.`,
        )
      } else {
        const value = (r: State) => {
          const v = r[metric]
          check(finite(v))
          if (!['unemp', 'hours', 'workedhours'].includes(metric)) check(v >= 0 && v <= 1)
          return v
        }
        const format = (v: number) =>
          metric === 'hours' || metric === 'workedhours'
            ? `${fixed(v)} h/week`
            : metric === 'unemp'
              ? `${fixed(v)}%`
              : `${pp(v)}%`
        const change =
          rows.length === 2
            ? `, a change of ${delta((value(rows[1]) - value(rows[0])) / (metric === 'unemp' ? 100 : 1), metric)}`
            : ''
        lines.push(`${name} — ${rows.map((r) => `${r.year} at ${format(value(r))}`).join(', ')}${change}.`)
        values.push(value(rows.at(-1)!))
      }
    }
    if (values.length === 2)
      lines.push(
        `In ${dates.at(-1)}, ${states[0]} minus ${states[1]} was ${delta((values[0] - values[1]) / (metric === 'unemp' ? 100 : 1), metric)}.`,
      )
    return reply(
      'state',
      status
        ? 'KFF timing · state-year table'
        : metric === 'unemp'
          ? 'BLS state-year table'
          : 'Weighted state-year table',
      `${status ? 'Expansion timing' : names[metric]} · descriptive only.\n${lines.join('\n')}`,
    )
  }
  if (/\b(missing|merge|matched|data quality|incomplete|dropped records)\b/.test(q)) {
    return reply(
      'quality',
      'Validation checks · final sample',
      `There are ${count(m.missing)} missing values on required fields in the final sample of ${count(m.n)} records. The two state-year merges used unique keys and retained the eligible observations. This check does not address reporting error.`,
    )
  }
  if (
    /\b(sample size|how many (people|observations|respondents|states|records|adults)|study (sample|period|population)|analytic\w* sample|sample flow|who (was|is|were)|who did|years (covered|included)|restrictions?|eligibility|age range|what population|raw sample)\b/.test(
      q,
    ) &&
    years.length === 0 &&
    (!dimension || dimension === 'Age' || dimension === 'Education')
  ) {
    return reply(
      'sample',
      'Sample construction',
      `The extract contains ${count(m.raw)} observations in ${period}. Applying ages 19–64, the original EDUC ≤ 6 cutoff and the original group-quarters rule leaves ${count(m.household)}. Removing early expanders leaves ${count(m.n)} observations in ${count(m.states)} states. The cutoff includes ${count(m.some_college)} with less than a year of college. Education cannot verify Medicaid eligibility.`,
    )
  }
  if (
    /\b(how (are|was|is|do|did).*?(measur|construct|defin|calculat|cod|weight)\w*|method\w*|survey weight\w*|perwt|identification strategy|fixed effects?|control variables?|what is (a |the )?(did|difference in differences|treatment|expansion exposure)|partial year\w*)\b/.test(
      q,
    ) &&
    !c.specification &&
    !/\b(staggered|modern|att|event|pre ?trends?|parallel|not yet|never treated|group time)\b/.test(q)
  ) {
    return reply(
      'methods',
      'Original specification · model definitions',
      'The original difference-in-differences regression compares changes within states, controlling for common year shocks, demographics and state unemployment. ACS person weights scale each respondent’s contribution. Treatment is the fraction of the year under expansion. The hours outcome combines usual hours over the past year with zero assigned to respondents without current employment.',
    )
  }
  if (years.length && !(years.length === 2 && years[0] === m.years[0] && years[1] === m.years.at(-1)))
    return refusal('The research models pool the study years. For a descriptive yearly rate, name a state.')
  if (c.intent === 'state' && !states.length)
    return refusal(
      'The previous comparison was descriptive. There are no state-specific confidence intervals for those rates.',
    )
  if (metric === 'unemp')
    return refusal(
      'Unemployment enters as a state-level control. Name a state to request its descriptive unemployment rate.',
    )
  if (
    /\b(subgroups?|demographic\w*|disparit\w*|inequalit\w*|heterogen\w*|which groups?|largest changes?|most benefit\w*)\b/.test(
      q,
    ) ||
    (dimension && c.specification !== 'strict')
  ) {
    if (metric === 'workedhours') return refusal('There is no employed-only subgroup model.')
    const demographicOnly = /demographic/.test(q)
    const groups = d.subgroups.filter(
      (g) =>
        g.outcome === baseMetric(metric) &&
        (!dimension || dimension === g.dimension) &&
        (!demographicOnly || !['Region', 'Baseline'].includes(g.dimension)),
    )
    if (!groups.length) return refusal('That subgroup comparison is unavailable.')
    const ranked = groups.slice().sort((a, b) => signedMetric(b, metric).b - signedMetric(a, metric).b)
    const display = dimension ? ranked : ranked.slice(0, 3)
    const lines = display.map(
      (g) =>
        `${g.dimension} · ${g.group} — ${estimate(g, metric)}, n = ${count(g.n)}.${finite(g.q) ? ` Equality test q ${probability(g.q)}.` : ''}`,
    )
    return reply(
      'subgroups',
      'Exploratory subgroup regressions · state CR1',
      `${names[metric]} · ${dimension ? 'estimates, largest first' : 'largest point estimates across overlapping groups'}.\n${lines.join('\n')}\nThe adjusted q-value tests equality across a whole dimension. Ranking estimates alone cannot establish that groups differ. Small groups and limited policy variation can weaken inference.${dimension === 'Region' ? ' All included Northeastern states adopted during the study, so the regional comparison relies on timing variation.' : ''}`,
    )
  }
  const targeted = detectMetric(q) || !!c.intent
  const selected = targeted ? [metric] : outcomes
  if (
    /\b(parallel|pre ?trend\w*|event (study|time|studies)|leads?|anticipation|staggered|group time|not yet|never treated|att|modern (did|estimator))\b/.test(
      q,
    ) ||
    c.intent === 'event' ||
    c.intent === 'att'
  ) {
    if (metric === 'workedhours') return refusal('There is no staggered model for employed-only hours.')
    const event = /parallel|pre ?trend|event|leads?|anticipation/.test(q) || c.intent === 'event'
    const att = d.att.filter((row) => row.outcome === baseMetric(metric) && row.comparison === comparison)
    check(att.length === 1)
    const comparator =
      comparison === 'Never'
        ? 'states untreated through the study window'
        : 'states untreated through the relevant comparison date'
    if (event) {
      const series = d.events.filter((r) => r.outcome === baseMetric(metric) && r.comparison === comparison)
      const whichEvent = question.toLowerCase().match(/\bevent(?: time| year)?\s*(?:=|:)?\s*([+\-−]?\d+)\b/)
      if (whichEvent) {
        const eventTime = Number(whichEvent[1].replace('−', '-'))
        const point = series.find((r) => r.event === eventTime)
        if (!point) return refusal('The requested event time falls outside the cohort support in these data.')
        return reply(
          'event',
          `Event study · ${comparison} · year −1 reference`,
          `${names[metric]} in event year ${point.event}, relative to the year before adoption, using ${comparator}. ${eventTime === -1 ? 'This is the normalized reference period.' : estimate(point, metric) + '.'} The estimate draws on ${count(point.states)} adopting states. Support changes with the horizon.`,
        )
      }
      const leads = series.filter((r) => [-4, -3, -2].includes(r.event)).sort((a, b) => a.event - b.event)
      check(leads.length === 3)
      const test = att[0].pre_p
      const verdict = finite(test)
        ? `Joint test p ${probability(test)}. ${test < 0.05 ? 'The leads provide evidence of differential pre-trends at 5%.' : 'The test does not reject equal prior changes at 5%.'}`
        : 'The joint pre-trend test is unavailable.'
      const placebo = model(d, 'placebo', metric)
      const placeboNote = ` A separate 2012 placebo test returns p ${probability(placebo.p)}. ${placebo.p < 0.05 ? 'That warning warrants caution even when the joint lead test is inconclusive.' : 'The placebo check also has limited power.'}`
      return reply(
        'event',
        `Event study · ${comparison} · year −1 reference and placebo`,
        `${names[metric]} compared with ${comparator}.\n${leads.map((v) => `Year ${v.event} — ${estimate(v, metric)}.`).join('\n')}\n${verdict} A noisy pre-test can miss meaningful violations. It cannot prove parallel trends.${placeboNote}`,
      )
    }
    return reply(
      'att',
      `Group-time DID · ${comparison}`,
      `${names[metric]} · average after adoption, ${estimate(att[0], metric)}. The comparator is ${comparator}. Treatment starts with the first positive exposure year, even if partial. Supported cohort-years use baseline population weights. ${meaning(att[0], metric)}`,
    )
  }
  if (
    /\b(robustness|most robust|findings are robust|sensitive|sensitivity|leave one|omit one|influential|driven by|single state|stable|robust across)\b/.test(
      q,
    )
  ) {
    if (metric === 'workedhours')
      return refusal('No employed-only leave-one-state-out results are available.')
    const lines = selected.map((o) => {
      const omit = d.loo.filter((row) => row.outcome === baseMetric(o))
      check(omit.length === m.states)
      const sorted = omit.slice().sort((x, y) => signedMetric(x, o).b - signedMetric(y, o).b)
      const [low, high] = [sorted[0], sorted.at(-1)!]
      const significant = omit.filter((r) => r.p < 0.05).length
      const checks = [
        'adjusted',
        'unweighted',
        'binary',
        'full',
        'no_partial',
        'strict',
        'no_controls',
        'trends',
        'window',
      ].map((s) => model(d, s, o))
      const sameDirection = checks.filter(
        (s) => Math.sign(s.b) === Math.sign(model(d, 'clustered', o).b),
      ).length
      return `${names[o]} — ${delta(signedMetric(low, o).b, o)} without ${low.state} to ${delta(signedMetric(high, o).b, o)} without ${high.state}. ${significant} of ${omit.length} clustered tests reject zero at 5%. Across ${checks.length} specification checks, ${sameDirection} retain the original direction and ${checks.filter((s) => s.p < 0.05).length} reject zero.`
    })
    return reply(
      'robustness',
      'Leave-one-state-out sensitivity and alternatives · state CR1',
      `${lines.join('\n')}\nThese estimates overlap heavily. Stability to removing individual states cannot establish robustness to confounding or a different treatment definition.`,
    )
  }
  if (
    /\b(comparison of estimators|compare estimators|different models|original and (?:the )?(?:new|updated|modern|revised)|estimators differ|compare models|versus staggered)\b/.test(
      q,
    )
  ) {
    if (metric === 'workedhours') return refusal('There is no staggered comparison for employed-only hours.')
    const a = d.att.filter((r) => r.comparison === 'Never' && r.outcome === baseMetric(metric))
    check(a.length === 1)
    return reply(
      'compare',
      'Original, state CR1 and group-time DID · Never',
      `${names[metric]}\nOriginal person-robust — ${estimate(model(d, 'original', metric), metric)}.\nState-clustered — ${estimate(model(d, 'clustered', metric), metric)}.\nStaggered DID — ${estimate(a[0], metric)}.\nClustering changes uncertainty around the same estimate. Staggered DID compares adopting cohorts with states untreated through the study window. It counts partial years as treated and targets a different average.`,
    )
  }
  if (
    /\b(cluster\w*|significance change\w*|standard errors?|robust errors?|significant after|uncertainty change\w*|why (?:is|was|are|did) (?:it|this|that|they|these|those)|bootstrap)\b/.test(
      q,
    ) &&
    !/\b(logit|probit|logistic)\b/.test(q) &&
    metric !== 'workedhours'
  ) {
    const lines = selected.map((o) => {
      const hc = model(d, 'original', o),
        cr = model(d, 'clustered', o)
      check(Math.abs(hc.b - cr.b) < 1e-7 && hc.n === cr.n)
      return `${names[o]} — person-robust SE ${delta(hc.se, o)}, p ${probability(hc.p)}. State-clustered SE ${delta(cr.se, o)}, p ${probability(cr.p)}.${finite(cr.wild) ? ` Wild bootstrap p ${probability(cr.wild)}.` : ''}${targeted ? `\nClustered estimate ${estimate(cr, o)}. ${meaning(cr, o)}` : ''}`
    })
    const shifted = selected.some(
      (o) => model(d, 'clustered', o).p < 0.05 !== model(d, 'original', o).p < 0.05,
    )
    return reply(
      'cluster',
      'Original person-robust vs. state CR1',
      `${shifted ? 'The 5% test changes for at least one displayed outcome.' : 'The 5% test conclusions remain unchanged.'} Policy varies at the state level. Respondents in the same state can share shocks over time. Clustering uses ${count(m.states)} states for inference and leaves the coefficients unchanged.\n${lines.join('\n')}`,
    )
  }
  if (
    /\b(policymakers?|policy implications?|implications?|key (findings|results)|summary|summari[sz]e|principal (findings|results)|main (findings|results|takeaways)|conclusions?|takeaway|four outcomes|overview)\b/.test(
      q,
    )
  ) {
    const lines = outcomes.map((o) => `${names[o]} — ${estimate(model(d, 'clustered', o), o)}.`)
    return reply(
      'overview',
      'Full-year fractional exposure · state CR1',
      `${lines.join('\n')}\nAssess coverage gains separately from labor-market responses. The models compare changes among adults meeting EDUC ≤ 6, including some with less than a year of college. They do not identify individual responses or establish that any imprecise estimate is zero.`,
    )
  }
  if (/\b(why was|why did|how did|how much did|what caused)\b.*\b(double|triple|halve)\b/.test(q))
    return refusal('That change has not been established. Ask for an estimated difference and its interval.')
  if (!targeted && !c.specification)
    return refusal(
      'Please specify an outcome, state or method. Try “What happened to insurance coverage?” or “How did clustering affect employment?”',
    )

  const spec = metric === 'workedhours' ? 'employed_hours' : c.specification || 'clustered'
  if (['logit_clustered', 'probit_clustered'].includes(spec) && metric !== 'employed')
    return refusal('The nonlinear robustness checks model employment only.')
  c.specification = spec
  const a = model(d, spec, metric)
  if (/\b(holm|multiplicity|multiple tests|multiple testing)\b/.test(q) && !finite(a.holm))
    return refusal('Holm adjustment is reported only for the four main state-clustered results.')
  const corrected =
    finite(a.holm) && metric !== 'uninsured'
      ? ` Holm-adjusted p ${probability(a.holm)} across the four main outcomes.`
      : ''
  const uncertain = /confidence|interval|precision|\bci\b|significan\w*|p value/.test(q)
  const caveat =
    spec === 'placebo'
      ? 'This assigns a false adoption date before the policy. A small p-value warns of pre-existing differences.'
      : meaning(a, metric)
  const label =
    spec === 'original'
      ? 'Original person-robust model'
      : spec === 'clustered'
        ? 'Full-year fractional exposure · state CR1'
        : a.label
  const unit =
    metric === 'uninsured'
      ? ' Computed as the complement of any coverage.'
      : metric === 'medicaid'
        ? ' The self-report includes Medicaid and related means-tested assistance.'
        : ''
  return reply(
    uncertain ? 'interval' : 'model',
    label,
    `${names[metric]} · ${estimate(a, metric)}. The model uses ${count(a.n)} observations.${unit}${corrected}\n${caveat}`,
  )
}

/** Fail closed on malformed releases, missing cells and invalid numeric fields. */
export function answerQuestion(question: string, data: unknown, previousQuestion = ''): Answer {
  try {
    return route(question, data as Tables, previousQuestion)
  } catch {
    return refusal(
      'A matching validated result is unavailable. Check the outcome and specification or reload the complete research release.',
    )
  }
}

/* Optional API returns a reviewed interpretation ID, never model-written values. */
const guides: Record<string, string> = {
  assignment: 'People exposed to the same state policy can share local economic shocks.',
  precision:
    'A confidence interval describes statistical precision under the fitted model. It does not measure bias from omitted policies.',
  design:
    'A causal interpretation requires the comparison group to approximate the changes adopters would have experienced without expansion.',
  scope: 'Reported Medicaid coverage can include similar means-tested public programs.',
  composition: 'Annual samples can differ in composition even when the same state is observed repeatedly.',
  timing:
    'The fraction of a year under the policy and adoption in that year are different exposure measures.',
}
const allowedGuides: Record<string, string[]> = {
  model: ['precision', 'design'],
  interval: ['precision', 'assignment'],
  cluster: ['assignment', 'precision'],
  att: ['timing', 'design'],
  event: ['composition', 'design'],
  robustness: ['assignment', 'precision'],
  subgroups: ['precision', 'composition'],
  overview: ['design', 'scope'],
  compare: ['timing', 'design'],
  sample: ['composition', 'scope'],
  quality: ['composition', 'scope'],
  state: ['composition', 'design'],
  methods: ['timing', 'assignment'],
  limits: ['composition', 'design'],
  units: ['design', 'precision'],
  sources: ['scope', 'timing'],
}
export async function enrichAnswer(answer: Answer): Promise<Answer> {
  if (answer.abstained || !Object.hasOwn(allowedGuides, answer.intent)) return answer
  try {
    const response = await fetch('/api/guide', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic: answer.intent }),
      signal: AbortSignal.timeout(9000),
    })
    if (!response.ok) return answer
    const result = await response.json()
    if (!allowedGuides[answer.intent].includes(result.guide)) return answer
    return { ...answer, text: answer.text + '\n\n' + guides[result.guide], guided: true }
  } catch {
    return answer
  }
}
