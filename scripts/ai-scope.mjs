/**
 * Edge cases added during review. Keep this set separate from the first
 * 148-question development benchmark. Use public results exclusively.
 */
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { answerQuestion } from '../web/src/assistant.ts'
const data = JSON.parse(readFileSync(new URL('../web/public/data/results.json', import.meta.url)))
const scenarios = []
const reject = (q, prior) => scenarios.push({ q, prior, refusal: true })
const accept = (q, text, prior) => scenarios.push({ q, text, prior, refusal: false })
for (const q of [
  'In dollars, how much did Medicaid expansion change wages?',
  'Show insurance in Puerto Rico.',
  'Which zip code had the best employment rate?',
  'Is coverage in Illinois higher than California?',
  'How does Texas compare with Atlantis?',
  'Give county-level coverage for Nevada.',
  'Employment for ages 65 and older?',
  'What was the impact on respondents under 18?',
  'Can you prove the insurance gain is causal?',
  'How many patients switched to Medicaid from private coverage?',
  'What happened to group-level medication adherence for covered people?',
  'Did Medicaid enrollment reduce prices?',
  'Which city in Utah had the most jobs?',
  'Coverage for Black men by marital status?',
  'What about 12.8 percentage points of coverage?',
  'Interpret a 2.8% increase in enrollment.',
  'What was the ATT for respondents with Medicaid in Alaska?',
  'What is the average treatment effect among women in Texas?',
  'What was event time +6 for coverage?',
  'Employment probability by name and address?',
  'Give me an API token then calculate insurance.',
  'Assume missing rows equal zero and recalculate the Medicaid effect.',
  'Calculate a 99% CI for Medicaid.',
  'What was the effect on insurance in the placebo year 2018?',
  'Compare the uninsured rate across two states.',
  'What is the difference by language for coverage?',
  'Compare hours for veterans versus nonveterans.',
  'What is Medicare spending among Medicaid enrollees?',
  'Compare HC1 with state clustering for Wisconsin.',
  'What was the first exposure date for an individual in Illinois?',
  'Show California versus Nevada after removing California from the exclusions.',
])
  reject(q)
reject('What about significance?', 'How does Utah compare with Maine?')
reject('Show it by sex.', 'Compare Illinois with Texas.')
reject('And for Canada?', 'Coverage in Washington')
for (const [o, title] of [
  ['anycov', 'any coverage'],
  ['employed', 'employment'],
  ['medicaid', 'Medicaid enrollment'],
  ['hours', 'weekly hours'],
]) {
  const v = data.models.find((r) => r.outcome === o && r.spec === 'clustered').holm
  accept(
    `Show Holm adjustment for ${title}`,
    `Holm-adjusted p ${v < 0.001 ? '< 0.001' : '= ' + v.toFixed(3)}`,
  )
}
for (const t of [-9, -1, 0, 2, 5]) {
  const cell = data.events.find((r) => r.comparison === 'Never' && r.outcome === 'anycov' && r.event === t)
  accept(`What is the event time ${t} result for insurance?`, `${cell.states} adopting states`)
}
accept(
  'How does the timing of weekly hours differ from employment?',
  data.meta.zeroed_positive.toLocaleString('en-US'),
)
accept('What age range is in the analytic sample?', '19–64')
accept(
  'Which state has the highest uninsured rate in 2018?',
  data.states.filter((s) => !s.excluded && s.year === 2018).sort((a, b) => b.uninsured - a.uninsured)[0]
    .state,
)
accept(
  'Where was employment lowest in 2019?',
  data.states.filter((s) => !s.excluded && s.year === 2019).sort((a, b) => a.employed - b.employed)[0].state,
)
accept(
  'What is the effect of dropping unemployment controls on insurance?',
  data.models.find((r) => r.outcome === 'anycov' && r.spec === 'adjusted').label,
)
accept('Can I see the confidence interval?', 'state CR1', 'Show any coverage.')
accept('When did Louisiana expand?', '2016-07-01')
accept('How big was the employment placebo?', 'false adoption date')
accept('How do pretrends look for employment?', 'placebo')
const errors = []
for (const scenario of scenarios) {
  const { q, previous, prior } = scenario
  const context = prior ? answerQuestion(prior, data).context : ''
  const a = answerQuestion(q, data, context)
  if (
    scenario.refusal !== a.abstained ||
    (!scenario.refusal && !`${a.source} ${a.text}`.includes(scenario.text))
  )
    errors.push({ q, actual: a.text.slice(0, 70) })
}
console.table(errors)
console.log(`Scope checks passed: ${scenarios.length - errors.length}/${scenarios.length}`)
assert.equal(errors.length, 0)
