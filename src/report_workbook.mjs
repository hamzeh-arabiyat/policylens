/** Build the published XLSX from the same reviewed aggregates as the dashboard. */
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { SpreadsheetFile, Workbook, FileBlob } from '@oai/artifact-tool'
import assert from 'node:assert/strict'

const [source, destination, preview] = process.argv.slice(2)
const data = JSON.parse(await readFile(source, 'utf8'))
const font = 'Helvetica Neue',
  navy = '#112D44',
  muted = '#485F70',
  teal = '#006D68'
const blue = '#315998',
  tint = '#E4F3F1',
  line = '#CFDFE4',
  gray = '#F2F2F2'
const book = Workbook.create({ defaultFont: font })
const sheets = Object.fromEntries(
  [
    'Overview',
    'Coverage',
    'Employment',
    'Assumptions',
    'Models',
    'Replication',
    'Staggered',
    'Event study',
    'Subgroups',
    'Robustness',
    'Omissions',
    'Statistics',
    'Sample',
    'States',
    'Cohorts',
    'Dictionary',
    'Checks',
  ].map((name) => [name, book.worksheets.add(name)]),
)
const labels = {
  anycov: 'Any insurance',
  medicaid: 'Medicaid',
  employed: 'Employment',
  hours: 'Weekly hours',
}
const outcomes = Object.keys(labels)
const ct = '#,##0',
  pct = '0.00%',
  precise = '0.0000000',
  stat = '0.0000',
  shown = '0.000'
const prob = '[<0.001]"<0.001";0.000'
const nl = (value) => value ?? null
const col = (i) => String.fromCharCode(66 + i) // B onward
const rng = (s, ref) => s.getRange(ref)
const write = (s, ref, val) => {
  rng(s, ref).values = [[val]]
}
const formula = (s, ref, expr) => {
  rng(s, ref).formulas = [[expr]]
}
const cols = (s, firstRow, widths) =>
  widths.forEach((w, i) => {
    rng(s, `${col(i)}${firstRow}`).format.columnWidth = w
  })
function style(r, options = {}) {
  r.format.font = { name: font, size: 10, color: navy, ...options }
  r.format.verticalAlignment = 'center'
}
function heading(name, description, widths, rows) {
  const sheet = sheets[name],
    last = col(widths.length - 1)
  sheet.showGridLines = false
  rng(sheet, 'A1').format.columnWidth = 2
  cols(sheet, 2, widths)
  const body = rng(sheet, `B2:${last}${rows}`)
  style(body)
  body.format.rowHeight = 17
  write(sheet, 'B2', description)
  write(sheet, 'B3', name)
  style(rng(sheet, 'B2'), { size: 14, bold: true })
  rng(sheet, 'B2').format.rowHeight = 28
  rng(sheet, `B2:${last}2`).format.borders = { bottom: { color: line, style: 'thin' } }
  style(rng(sheet, 'B3'), { color: teal, bold: true })
  rng(sheet, 'B4').format.rowHeight = 8
  return sheet
}
function subhead(sheet, row, end, name) {
  write(sheet, `A${row}`, 'x')
  style(rng(sheet, `A${row}`), { color: '#9CAFB9' })
  write(sheet, `B${row}`, name)
  const range = rng(sheet, `B${row}:${end}${row}`)
  range.format.fill = tint
  range.format.rowHeight = 21
  style(range, { bold: true })
  rng(sheet, `B${row + 1}`).format.rowHeight = 6
}
function header(sheet, row, captions, dark = false) {
  const range = rng(sheet, `B${row}:${col(captions.length - 1)}${row}`)
  range.values = [captions]
  range.format.fill = dark ? navy : gray
  range.format.horizontalAlignment = 'center'
  range.format.rowHeight = 26
  range.format.wrapText = true
  if (dark) range.format.borders = { insideVertical: { style: 'thin', color: '#FFFFFF' } }
  style(range, { bold: true, color: dark ? '#FFFFFF' : navy })
}
function note(sheet, n, text) {
  write(sheet, `B${n}`, text)
  style(rng(sheet, `B${n}`), { italic: true, color: muted })
  rng(sheet, `B${n}`).format.rowHeight = 21
}
function flat(name, title, scope, fields, rows, freeze = 2) {
  const last = col(fields.length - 1),
    end = rows.length + 6
  const sheet = heading(
    name,
    title,
    fields.map((f) => f[1]),
    end,
  )
  note(sheet, 5, scope)
  header(
    sheet,
    6,
    fields.map((f) => f[0]),
    true,
  )
  const area = rng(sheet, `B7:${last}${end}`)
  assert.ok(rows.length > 0)
  assert.ok(rows.every((row) => row.length === fields.length))
  area.values = rows.map((row) => row.map(nl))
  const table = sheet.tables.add(`B6:${last}${end}`, true, `Tab${name.replaceAll(' ', '')}`)
  table.style = 'TableStyleLight1'
  table.showFilterButton = true
  fields.forEach(([, w, fmt], i) => {
    const section = rng(sheet, `${col(i)}7:${col(i)}${end}`)
    section.format.horizontalAlignment = fmt ? 'right' : 'left'
    if (fmt) section.setNumberFormat(fmt)
    if (!fmt && rows.some((r) => String(r[i]).length > w - 2)) section.format.wrapText = true
  })
  for (let i = 0; i < rows.length; i++) {
    const lines = Math.max(
      ...rows[i].map((s, j) =>
        fields[j][2] ? 1 : Math.ceil(String(s).length / ((fields[j][1] - 2) * 0.86)),
      ),
    )
    if (lines > 1) rng(sheet, `B${7 + i}`).format.rowHeight = 16 * lines + 4
  }
  rng(sheet, 'B6').format.rowHeight = 34
  sheet.freezePanes.freezeRows(6)
  sheet.freezePanes.freezeColumns(freeze)
  return sheet
}
const key = ['Outcome', 21],
  size = ['Sample size', 17, ct],
  group = ['Comparison', 19]
const infer = [
  ['Estimate', 16, precise],
  ['Std. error', 16, precise],
  ['Lower 95%', 16, precise],
  ['Upper 95%', 16, precise],
  ['p value', 14, prob],
]
const est = (r) => [r.b, r.se, r.lo, r.hi, r.p]
const params =
  'Coefficients and intervals in probability units or hours per week. Multiply probability differences by 100 for percentage points.'
const yr = ['Year', 12, '0'],
  k = ['States', 12, '0']
const ms = data.models.map((r) => [
  r.spec,
  labels[r.outcome],
  ...est(r),
  r.n,
  r.clusters,
  r.wild,
  r.holm,
  r.label,
])
const models = flat(
  'Models',
  'Expansion estimates by specification',
  params,
  [
    ['Model', 24],
    key,
    ...infer,
    size,
    k,
    ['Bootstrap p', 17, prob],
    ['Holm p', 14, prob],
    ['Specification', 47],
  ],
  ms,
  3,
)
const ref = flat(
  'Replication',
  'Reproduction of the original linear estimates',
  'Compare the person-robust specification against the printed Stata log in original units.',
  [
    key,
    ['Logged b', 16, precise],
    ['Python b', 16, precise],
    ['Absolute gap', 16, '0.00E+00'],
    ['Logged SE', 16, precise],
    ['Python SE', 16, precise],
    ['SE gap', 16, '0.00E+00'],
    ['Status', 22],
    size,
    ['Logged p', 15, prob],
    ['Python p', 15, prob],
    ['Lower 95%', 16, precise],
    ['Upper 95%', 16, precise],
  ],
  data.replication.map((r) => [
    labels[r.outcome],
    r.ref_b,
    r.b,
    null,
    r.ref_se,
    r.se,
    null,
    r.status,
    r.n,
    r.ref_p,
    r.p,
    r.lo,
    r.hi,
  ]),
)
for (let j = 7; j <= 10; j++) {
  formula(ref, 'E' + j, `=IF(COUNT(C${j}:D${j})=2,ABS(D${j}-C${j}),"n.a.")`)
  formula(ref, 'H' + j, `=IF(COUNT(F${j}:G${j})=2,ABS(G${j}-F${j}),"n.a.")`)
}
rng(ref, 'I7:I10').format.horizontalAlignment = 'right'
const alert = { fill: '#FCE9DF', font: { bold: true, color: '#943016' } }
for (const c of ['E', 'H'])
  rng(ref, `${c}7:${c}10`).conditionalFormats.add('cellIs', {
    operator: 'greaterThan',
    formula: 0.000001,
    format: alert,
  })
flat(
  'Staggered',
  'Average post-adoption contrasts',
  'Changes from the pre-adoption year, pooled with 2010 weights. Lead tests cover years –4 to –2. Units match Models.',
  [key, group, ...infer, ['Lead test p', 16, prob], k],
  data.att.map((r) => [labels[r.outcome], r.comparison, ...est(r), r.pre_p, r.states]),
  3,
)
flat(
  'Event study',
  'Outcomes by years relative to adoption',
  'Year 0 includes partial adoption. Year –1 is the reference. Confidence intervals are pointwise. Units match Models.',
  [key, group, ['Event year', 15, '0'], ...infer, k],
  data.events.map((r) => [labels[r.outcome], r.comparison, r.event, ...est(r), r.states]),
  3,
)
flat(
  'Cohorts',
  'Group-time comparisons by first year of adoption',
  'One row per supported cohort, calendar year, comparison and outcome. Small cohorts can give unstable estimates.',
  [key, group, ['Cohort', 14, '0'], yr, ['Event year', 15, '0'], ...infer, k],
  data.cohorts.map((r) => [labels[r.outcome], r.comparison, r.cohort, r.year, r.event, ...est(r), r.states]),
  3,
)
flat(
  'Subgroups',
  'Exploratory estimates by population group',
  'Equality tests compare groups within each dimension and outcome. The q values adjust those joint tests for multiple comparisons.',
  [
    ['Dimension', 18],
    ['Group', 31],
    key,
    size,
    k,
    ...infer,
    ['Equality p', 16, prob],
    ['Adjusted q', 16, prob],
  ],
  data.subgroups.map((r) => [
    r.dimension,
    r.group,
    labels[r.outcome],
    r.n,
    r.clusters,
    ...est(r),
    r.diff_p,
    r.q,
  ]),
  3,
)
flat(
  'Omissions',
  'Which states carry the most influence?',
  'Each row removes one state from the weighted linear model and recalculates state-clustered uncertainty. Units match Models.',
  [['Omitted state', 24], key, ...infer, size],
  data.loo.map((r) => [r.state, labels[r.outcome], ...est(r), r.n]),
  3,
)
flat(
  'Statistics',
  'Descriptive statistics for the analytical sample',
  'Unweighted summaries follow the original paper. Binary averages are shares. Unemployment is in percent.',
  [
    ['Variable', 24],
    size,
    ['Mean', 17, stat],
    ['Std. deviation', 18, stat],
    ['Minimum', 15, stat],
    ['Median', 15, stat],
    ['Maximum', 15, stat],
  ],
  data.summary.map((r) => [r.variable, r.n, r.mean, r.sd, r.min, r.median, r.max]),
)
flat(
  'Sample',
  'Sample attrition',
  'Unweighted records in the supplied extract. The age and education screens already hold at intake.',
  [
    ['Restriction', 65],
    ['Removed', 19, ct],
    ['Remaining', 20, ct],
  ],
  data.flow.map((r) => [r.stage, r.removed, r.n]),
)
flat(
  'States',
  'State-year coverage and labor supply',
  'Rates use person weights. Excluded states have blank outcomes. A cohort code of 0 indicates no observed expansion by 2019.',
  [
    ['State', 25],
    yr,
    ['Included', 15],
    ['FIPS', 12, '00'],
    ['Region', 20],
    ['Expansion date', 21, 'yyyy-mm-dd'],
    ['Cohort', 14, '0'],
    ['Exposure', 16, pct],
    ['Jobless rate', 17, pct],
    size,
    ['Sum of weights', 20, ct],
    ['Insured', 15, pct],
    ['Medicaid', 16, pct],
    ['Uninsured', 16, pct],
    ['Employed', 16, pct],
    ['Hours', 14, shown],
    ['Employed hours', 19, shown],
  ],
  data.states.map((r) => [
    r.state,
    r.year,
    r.excluded ? 'No' : 'Yes',
    r.statefip,
    r.region,
    r.date ? new Date(r.date) : null,
    r.cohort,
    r.expand,
    r.unemp / 100,
    r.n,
    r.weight,
    r.anycov,
    r.medicaid,
    r.uninsured,
    r.employed,
    r.hours,
    r.workedhours,
  ]),
  3,
)
flat(
  'Dictionary',
  'Variable definitions for replication',
  'IPUMS USA coding and derived measures in the PolicyLens analysis.',
  [
    ['Variable', 25],
    ['Definition', 103],
  ],
  data.dictionary.map((r) => [r.variable, r.definition]),
)

for (const letter of ['C', 'D', 'E'])
  rng(sheets.States, letter + '7:' + letter + (6 + data.states.length)).format.horizontalAlignment = 'center'
rng(models, 'M7:M' + (ms.length + 6)).format.horizontalAlignment = 'center'
const chartSheets = [
  ['Coverage', 'Insurance coverage by adoption status', 'anycov', 'medicaid', 'Any insurance', 'Medicaid'],
  ['Employment', 'Labor supply by adoption status', 'employed', 'hours', 'Employment', 'Weekly hours'],
]
const years = [...data.meta.years].sort()
const adopters = ['Adopters', 'Comparison']
const totals = years.flatMap((year) =>
  adopters.map((cohort) => {
    const rows = data.groups.filter((r) => r.dimension === 'All' && r.year === year && r.cohort === cohort)
    assert.equal(rows.length, 1)
    return rows[0]
  }),
)
const annual = []
for (const [name, title, left, right, lname, rname] of chartSheets) {
  const sh = heading(name, title, [15, 17, 17, 17, 17, 17, 17, 17, 17], 39)
  note(
    sh,
    5,
    'Adopters expanded by 2019. Other states did not. Estimates are descriptive and survey-weighted.',
  )
  header(sh, 6, [
    'Year',
    lname + ' adopters',
    lname + ' other',
    'Gap (pts)',
    rname + ' adopters',
    rname + ' other',
    right === 'hours' ? 'Gap (hours)' : 'Gap (pts)',
    'Adopter records',
    'Other records',
  ])
  rng(sh, 'B6').format.rowHeight = 42
  const rows = years.map((y, i) => {
    const [a, b] = totals.slice(2 * i, 2 * i + 2)
    return [y, a[left], b[left], null, a[right], b[right], null, a.n, b.n]
  })
  rng(sh, 'B7:J16').values = rows
  rng(sh, 'B7:J16').format.horizontalAlignment = 'right'
  rng(sh, 'B7:B16').format.horizontalAlignment = 'center'
  for (let j = 7; j <= 16; j++) {
    formula(sh, 'E' + j, `=IF(COUNT(C${j}:D${j})=2,(C${j}-D${j})*100,"n.a.")`)
    formula(sh, 'H' + j, `=IF(COUNT(F${j}:G${j})=2,(F${j}-G${j})${right === 'hours' ? '' : '*100'},"n.a.")`)
  }
  rng(sh, 'C7:D16').setNumberFormat(pct)
  rng(sh, 'E7:E16').setNumberFormat(shown)
  rng(sh, 'F7:G16').setNumberFormat(right === 'hours' ? shown : pct)
  rng(sh, 'H7:H16').setNumberFormat(shown)
  rng(sh, 'I7:J16').setNumberFormat(ct)
  sh.freezePanes.freezeRows(6)
  subhead(sh, 18, 'J', 'Annual trends by adoption status')
  for (const [label, a, b, first, last, fmt] of [
    [lname, 'C', 'D', 'B20', 'E34', '0%'],
    [rname, 'F', 'G', 'F20', 'J34', right === 'hours' ? '0.0' : '0%'],
  ]) {
    const chart = sh.charts.add('line', {})
    chart.setPosition(first, last)
    chart.title = label + (fmt === '0%' ? ' (%)' : ' per adult')
    chart.titleTextStyle.fontSize = 12
    chart.titleTextStyle.typeface = font
    chart.hasLegend = true
    chart.legend = { position: 'top', textStyle: { typeface: font, fontSize: 11 } }
    for (const [seriesName, c, color, styleName] of [
      ['Adopters', a, teal, 'solid'],
      ['Other states', b, blue, 'dashed'],
    ]) {
      const line = chart.series.add(seriesName)
      line.categoryFormula = `'${name}'!$B$7:$B$16`
      line.formula = `'${name}'!$${c}$7:$${c}$16`
      line.fill = color
      line.line = { fill: color, style: styleName, width: 2.2 }
    }
    const textStyle = { typeface: font, fontSize: 10 }
    chart.xAxis = { axisType: 'textAxis', textStyle, majorGridlines: null, minorGridlines: null }
    chart.yAxis = {
      numberFormatCode: fmt,
      numberFormatSourceLinked: false,
      textStyle,
      majorGridlines: { fill: '#E2E8EC', width: 1 },
    }
  }
  note(sh, 36, 'IPUMS USA, ACS 2010–2019 and supplied KFF timing. Gaps equal adopters minus other states.')
  note(
    sh,
    37,
    name === 'Coverage'
      ? 'Medicaid includes related public assistance plans. Individuals can report several types of coverage.'
      : 'Hours combine usual hours over the preceding 12 months with zeros for respondents currently outside employment.',
  )
  annual.push(sh)
}
const assumptions = heading('Assumptions', 'Design choices and interpretation', [30, 100], 31)
const rules = [
  [
    'Population',
    'Adults aged 19–64 in 44 states who satisfy EDUC ≤ 6. This definition also captures some college under one year.',
  ],
  [
    'Sample',
    'The main analysis excludes seven early expansion jurisdictions. The States sheet keeps them for geographic context.',
  ],
  [
    'Time',
    'Annual cross-sections span 2010–2019. Exposure is the fraction of each calendar year covered by Medicaid expansion.',
  ],
  [
    'Primary estimate',
    'Compare a full year of exposure with no exposure. Include state and year effects, demographics and state unemployment.',
  ],
  [
    'Weighting',
    'Person weights represent population shares. Standard errors allow dependence within a state across years.',
  ],
  [
    'Inference',
    'The original model uses heteroskedasticity-robust person errors. The primary revision clusters by state with a finite-sample correction.',
  ],
  [
    'Multiplicity',
    'Holm adjustment covers four primary outcomes. Benjamini–Hochberg adjustment covers subgroup equality tests.',
  ],
  [
    'Group-time contrasts',
    'Compare before-to-after changes in each cohort with changes among states that did not expand by 2019 or had yet to expand.',
  ],
  [
    'Timing',
    'The first year with any expansion is event year 0. The preceding year is the baseline. A partially exposed year counts as treated.',
  ],
  [
    'Assumptions',
    'A causal reading requires parallel untreated trends, no anticipation, stable composition and no cross-state spillovers.',
  ],
  [
    'Labor supply',
    'Survey-week employment differs from usual hours over the past year. The original hours measure sets nonworkers to zero.',
  ],
  [
    'Coverage',
    'HINSCAID includes Medicaid and related government assistance plans. The survey cannot identify verified enrollment or individual transitions.',
  ],
  [
    'Missing measures',
    'Blank statistics indicate an inapplicable test, omitted period or excluded population. Cohort 0 denotes no adoption by 2019.',
  ],
  [
    'Replication',
    'Hamzeh Arabiyat conducted the original ECON 330 study at Lake Forest College. AI-assisted work extended the research and built the software.',
  ],
]
header(assumptions, 5, ['Research choice', 'Interpretation'])
rng(assumptions, 'B6:C19').values = rules
rng(assumptions, 'B6:B19').format.font.bold = true
rng(assumptions, 'B6:C19').format.wrapText = true
rng(assumptions, 'B6:C19').format.rowHeight = 33
subhead(assumptions, 21, 'C', 'Data documentation')
const citations = [
  ['Survey', 'IPUMS USA, version 16.0 as cited in the original paper', 'https://doi.org/10.18128/D010.V16.0'],
  [
    'Unemployment',
    'Bureau of Labor Statistics, Local Area Unemployment Statistics',
    'https://www.bls.gov/lau/',
  ],
  [
    'Expansion',
    'KFF, state Medicaid expansion decisions',
    'https://www.kff.org/medicaid/status-of-state-medicaid-expansion-decisions/',
  ],
  ['Education', 'IPUMS USA, educational attainment codes', 'https://usa.ipums.org/usa-action/variables/EDUC'],
  ['Hours', 'IPUMS USA, usual hours worked per week', 'https://usa.ipums.org/usa-action/variables/UHRSWORK'],
  [
    'Medicaid',
    'IPUMS USA, Medicaid and related public coverage',
    'https://usa.ipums.org/usa-action/variables/HINSCAID',
  ],
]
citations.forEach(([label, title, url], i) => {
  write(assumptions, `B${i + 23}`, label)
  formula(assumptions, `C${i + 23}`, `=HYPERLINK("${url}","${title}")`)
})
style(rng(assumptions, 'C23:C28'), { underline: 'single', color: blue })
note(
  assumptions,
  30,
  'The historical KFF and BLS extracts supplied with the paper determine this analysis. Current online figures can differ.',
)
const modelEnd = 6 + ms.length
const setModel = (spec, out, c) => {
  const block = (c) => `Models!$${c}$7:$${c}$${modelEnd}`
  const by = `${block('B')},"${spec}",${block('C')},"${out}"`
  return `=IF(COUNTIFS(${by},${block(c)},"<>")=1,SUMIFS(${block(c)},${by}),"n.a.")`
}
const specs = [...new Set(data.models.filter((r) => r.outcome === 'anycov').map((r) => r.spec))]
const robustness = heading(
  'Robustness',
  'How estimates vary across specifications',
  [27, 18, 18, 18, 16, 47],
  specs.length + 9,
)
note(
  robustness,
  5,
  'Insurance, Medicaid and employment use percentage points. Hours use hours per week. See Models for the intervals.',
)
header(robustness, 6, ['Model', 'Any insurance', 'Medicaid', 'Employment', 'Hours', 'Specification'])
for (const [idx, spec] of specs.entries()) {
  const j = idx + 7
  write(robustness, 'B' + j, spec)
  write(robustness, 'G' + j, data.models.find((r) => r.spec === spec).label)
  for (const [i, key] of outcomes.entries()) {
    const link = setModel(spec, labels[key], 'D')
    formula(
      robustness,
      col(i + 1) + j,
      link.replace('),"n.a.")', `)${key === 'hours' ? '' : '*100'},"n.a.")`),
    )
  }
}
rng(robustness, `C7:F${6 + specs.length}`).setNumberFormat(shown)
rng(robustness, `G7:G${6 + specs.length}`).format.wrapText = true
rng(robustness, `B7:G${6 + specs.length}`).format.rowHeight = 32
rng(robustness, 'G7:G' + (6 + specs.length)).format.horizontalAlignment = 'center'
robustness.freezePanes.freezeRows(6)
robustness.freezePanes.freezeColumns(2)
const overview = heading(
  'Overview',
  'Medicaid expansion, health coverage and work',
  [25, 17, 15, 15, 15, 15, 15, 15],
  30,
)
overview.tabColor = navy
note(
  overview,
  5,
  'PolicyLens   /   Adults aged 19–64 with EDUC ≤ 6 in 44 states, 2010–2019. The sample includes some college under one year.',
)
subhead(overview, 7, 'I', 'Full-year exposure compared with zero exposure')
header(overview, 9, [
  'Outcome',
  'Unit',
  'Estimate',
  'Lower 95%',
  'Upper 95%',
  'State p',
  'SE ratio',
  'Sample size',
])
for (const [idx, key] of outcomes.entries()) {
  const j = 10 + idx
  write(overview, 'B' + j, labels[key])
  write(overview, 'C' + j, key === 'hours' ? 'Hours/week' : 'Pts')
  for (const [target, source] of [
    ['D', 'D'],
    ['E', 'F'],
    ['F', 'G'],
    ['G', 'H'],
    ['I', 'I'],
  ]) {
    const f = setModel('clustered', labels[key], source)
    formula(
      overview,
      target + j,
      key === 'hours' || target === 'G' || target === 'I' ? f : f.replace('),"n.a.")', ')*100,"n.a.")'),
    )
  }
  const a = setModel('clustered', labels[key], 'E').slice(1)
  const b = setModel('original', labels[key], 'E').slice(1)
  formula(overview, 'H' + j, `=IF(OR(${a}="n.a.",${b}="n.a.",${b}=0),"n.a.",${a}/${b})`)
}
rng(overview, 'D10:I13').format.horizontalAlignment = 'right'
rng(overview, 'D10:F13').setNumberFormat(shown)
rng(overview, 'G10:G13').setNumberFormat(prob)
rng(overview, 'H10:H13').setNumberFormat('0.00"x"')
rng(overview, 'I10:I13').setNumberFormat(ct)
rng(overview, 'B10:I13').format.rowHeight = 23
style(rng(overview, 'D10:D13'), { color: teal, bold: true })
note(
  overview,
  15,
  'Pts means percentage points. SE ratio divides the state-clustered standard error by the original person-robust standard error.',
)
note(
  overview,
  16,
  'Confidence intervals are pointwise. The Models sheet reports Holm-adjusted and wild cluster bootstrap p values.',
)
subhead(overview, 18, 'I', 'How to read the evidence')
for (const [i, [title, context]] of [
  ['Coverage', 'Compare reported insurance with Medicaid and related assistance. The two outcomes overlap.'],
  ['Employment', 'Check the range of plausible labor responses before interpreting a small point estimate.'],
  [
    'Identification',
    'Use the Staggered and Event study sheets to check timing and inspect differences before adoption.',
  ],
  ['Equity', 'Use adjusted equality tests in Subgroups to evaluate evidence of different responses.'],
  ['Verification', 'Compare the printed study with Replication and inspect the sample and model checks.'],
  [
    'Scope',
    'Schooling cannot identify eligibility. A causal reading depends on the assumptions in this workbook.',
  ],
].entries()) {
  write(overview, `B${20 + i}`, title)
  write(overview, `C${20 + i}`, context)
  rng(overview, `B${20 + i}`).format.font.bold = true
  rng(overview, `B${20 + i}`).format.rowHeight = 22
}
const checks = heading('Checks', 'Sample and replication checks', [50, 19, 19, 19, 21], 18)
note(
  checks,
  5,
  'Sample counts should agree exactly. Printed coefficient and error differences have a tolerance of 0.000001.',
)
header(checks, 6, ['Reconciliation', 'Measured', 'Expected', 'Tolerance', 'Result'])
const endStates = 6 + data.states.length,
  endSample = 6 + data.flow.length
const tests = [
  ['Annual counts vs. retained sample', '=SUM(Coverage!I7:J16)', `=MIN(Sample!D7:D${endSample})`, 0],
  ['State totals vs. retained sample', `=SUM(States!K7:K${endStates})`, '=D7', 0],
  ['Included state-year observations', `=COUNT(States!K7:K${endStates})`, data.meta.states * years.length, 0],
  ['Sample flow after exclusions', `=MAX(Sample!D7:D${endSample})-SUM(Sample!C7:C${endSample})`, '=D7', 0],
  ['Maximum coefficient gap', '=MAX(Replication!E7:E10)', 0, 1e-6],
  ['Maximum standard error gap', '=MAX(Replication!H7:H10)', 0, 1e-6],
  ['Nonmissing replicated differences', '=COUNT(Replication!E7:E10,Replication!H7:H10)', 8, 0],
]
for (const [i, [label, actual, target, tol]] of tests.entries()) {
  const j = 7 + i
  write(checks, 'B' + j, label)
  formula(checks, 'C' + j, actual)
  if (typeof target === 'string') formula(checks, 'D' + j, target)
  else write(checks, 'D' + j, target)
  write(checks, 'E' + j, tol)
  formula(checks, 'F' + j, `=IF(AND(COUNT(C${j}:E${j})=3,ABS(C${j}-D${j})<=E${j}),"Matches","Review")`)
}
rng(checks, 'C7:E13').setNumberFormat(ct)
rng(checks, 'C11:E12').setNumberFormat('0.00E+00')
rng(checks, 'F7:F13').conditionalFormats.addCustom('=F7="Review"', alert)
rng(checks, 'F7:F13').format.horizontalAlignment = 'right'
book.recalculate()
const assertNear = (a, b) => {
  assert.ok(Number.isFinite(a) && Math.abs(a - b) < 1e-8, `Expected ${b}, got ${a}`)
}
function verify(workbook) {
  const get = (sheet, address) => workbook.worksheets.getItem(sheet).getRange(address).values
  for (const [i, outcome] of outcomes.entries()) {
    const r = data.models.find((r) => r.spec === 'clustered' && r.outcome === outcome)
    const original = data.models.find((r) => r.spec === 'original' && r.outcome === outcome)
    const values = get('Overview', `D${10 + i}:I${10 + i}`)[0]
    const f = outcome === 'hours' ? 1 : 100
    ;[r.b * f, r.lo * f, r.hi * f, r.p, r.se / original.se, r.n].forEach((v, j) => assertNear(values[j], v))
    for (const [j, spec] of specs.entries()) {
      const candidate = data.models.find((m) => m.spec === spec && m.outcome === outcome)
      if (candidate) assertNear(get('Robustness', col(i + 1) + (7 + j))[0][0], candidate.b * f)
    }
  }
  for (const [idx, sh] of annual.entries()) {
    for (const [i, [a, b, c, d, e, f]] of get(sh.name, 'C7:H16').entries()) {
      assertNear(c, (a - b) * 100)
      assertNear(f, (d - e) * (idx === 1 ? 1 : 100))
      assertNear(a, totals[2 * i][chartSheets[idx][2]])
    }
  }
  for (const [name, s] of Object.entries(sheets)) {
    assert.equal(get(name, 'B3')[0][0], name)
    assert.ok(s.getRange('B2').values[0][0])
  }
  assert.deepEqual(
    get('Checks', 'F7:F13').flat(),
    tests.map(() => 'Matches'),
  )
}
verify(book)
const file = await SpreadsheetFile.exportXlsx(book)
await file.save(destination)
const reopened = await SpreadsheetFile.importXlsx(await FileBlob.load(destination))
verify(reopened)
if (preview) {
  await mkdir(preview, { recursive: true })
  for (const name of Object.keys(sheets)) {
    const range = annual.some((s) => s.name === name)
      ? 'A1:J38'
      : name === 'Overview'
        ? 'A1:I27'
        : name === 'Assumptions'
          ? 'A1:C31'
          : name === 'Checks'
            ? 'A1:F15'
            : 'A1:I12'
    const render = await reopened.render({ sheetName: name, range, scale: 1, format: 'png', headers: false })
    await writeFile(join(preview, `${name}.png`), new Uint8Array(await render.arrayBuffer()))
  }
}
console.log(`Verified ${Object.keys(sheets).length} workbook tabs with ${ms.length} model records.`)
