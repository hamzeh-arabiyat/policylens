import { ArrowDownToLine, ArrowRight, BookOpenText, FileSpreadsheet, FileText } from 'lucide-react'
import { useState } from 'react'
import { ci, int, label, type WithData } from './data'
import { Export, Heading, More, Note, Panel, Table } from './ui'

export function Methods({ data }: WithData) {
  const { meta } = data
  const [term, setTerm] = useState('')
  const rows = data.dictionary.filter((r) =>
    (r.variable + ' ' + r.definition).toLowerCase().includes(term.trim().toLowerCase()),
  )
  return (
    <>
      <Heading title="Data quality and methods">
        Follow the survey records through the analysis and check the assumptions behind the estimates.
      </Heading>
      <Panel
        title="From ACS extract to analytical sample"
        desc="Counts are observations. The extract was already restricted by age and the broad education category."
        action={<Export name="sample-flow" rows={data.flow} />}
      >
        <ol className="flow">
          {data.flow.map((r, i) => (
            <li key={r.stage}>
              <span>{r.stage}</span>
              <b>{int(r.n)}</b>
              <small>{i === 0 ? 'Starting sample' : int(r.removed) + ' removed'}</small>
              {i !== data.flow.length - 1 && <ArrowRight aria-hidden size={18} />}
            </li>
          ))}
        </ol>
        <p className="fine">
          Household codes 1, 2 and 5 are retained. Early-expansion exclusions cover {meta.excluded.join(', ')}
          . Ages range from 19 through 64.
        </p>
        <div className="reading">
          <div>
            <h3>Complete state joins</h3>
            <p>
              Policy timing and BLS rates match all {data.states.length} jurisdiction-year keys, including the
              seven early jurisdictions. The final sample spans {meta.states * meta.years.length} state-years.
            </p>
          </div>
          <div>
            <h3>Valid weights and fields</h3>
            <p>
              The pipeline checks person keys, positive weights, survey years, permitted codes and required
              inputs. The final sample has {int(meta.missing)} missing model fields.
            </p>
          </div>
          <div>
            <h3>Education proxy</h3>
            <p>
              EDUC ≤ 6 includes {int(meta.some_college)} adults with some college under one year. Education
              cannot identify statutory Medicaid eligibility.
            </p>
            <More to="robustness">Check the stricter cutoff</More>
          </div>
        </div>
      </Panel>
      <Panel
        title="Identification and inference"
        desc="Repeated cross-sections · Individual outcomes, state policy assignment"
      >
        <div className="formula" aria-label="Outcome equation">
          Y<sub>ist</sub> = β E<sub>st</sub> + X<sub>ist</sub>′γ + δ U<sub>st</sub> + α<sub>s</sub> + λ
          <sub>t</sub> + ε<sub>ist</sub>
        </div>
        <p>
          The original person-weighted model regresses each outcome on the fraction of the calendar year under
          expansion (E), state unemployment (U), and state and year fixed effects (α, λ). Individual controls
          (X) include age and its square, sex, race, Hispanic origin, marital status, number of own children
          and a high school or GED indicator.
        </p>
        <p>
          PERWT is the number of people represented by a survey response. Linear probability model slopes are
          converted to percentage points. Hours are in hours per week. The primary interval uses a
          finite-sample state-cluster correction with {meta.states - 1} degrees of freedom. This is
          policy-level inference and does not account for every feature of the ACS sampling design.
        </p>
        <div className="formula">
          ATT(g, t) = (Ȳ<sub>g,t</sub> − Ȳ<sub>g,g−1</sub>) − (Ȳ<sub>c,t</sub> − Ȳ<sub>c,g−1</sub>)
        </div>
        <p>
          With staggered adoption, conventional fixed effects can compare later adopters to already-treated
          states. If effects differ by timing, that mix can be misleading. The complementary group-time design
          compares changes for cohort g and eligible controls c from the pre-adoption year to year t. It uses
          fixed 2010 population weights for the state means.
        </p>
        <Note>
          Both designs depend on comparable untreated trends, stable composition and no anticipation or
          spillovers. Unemployment may respond to the policy. Hours combine employment last week with usual
          work in the prior year. Repeated surveys do not reveal individual coverage transitions or changes in
          private plans.
        </Note>
      </Panel>
      <Panel
        title="Replication audit"
        desc="Stata log against the Python person-robust model. Binary coefficients are proportions here. Hours retain their original units."
        action={<Export rows={data.replication} name="replication" />}
      >
        <Table
          caption="Historical coefficient and Python reproduction"
          rows={data.replication}
          cols={[
            ['Outcome', (r) => label[r.outcome]],
            ['Stata', (r) => r.ref_b, (r) => r.ref_b.toFixed(7)],
            ['Python', (r) => r.b, (r) => r.b.toFixed(7)],
            ['Absolute difference', (r) => r.diff, (r) => Math.abs(r.diff).toExponential(2)],
            ['Stata SE', (r) => r.ref_se, (r) => r.ref_se.toFixed(7)],
            ['Python SE', (r) => r.se, (r) => r.se.toFixed(7)],
            ['Status', (r) => r.status],
          ]}
        />
        <details>
          <summary>Unweighted study summary</summary>
          <Table
            caption="Unweighted means and standard deviations"
            rows={data.summary}
            cols={[
              ['Variable', (r) => r.variable],
              ['N', (r) => r.n, (r) => int(r.n)],
              ['Mean', (r) => r.mean, (r) => r.mean.toFixed(4)],
              ['SD', (r) => r.sd, (r) => r.sd.toFixed(4)],
              ['Minimum', (r) => r.min],
              ['Median', (r) => r.median],
              ['Maximum', (r) => r.max],
            ]}
          />
        </details>
      </Panel>
      <Panel title="Variable dictionary" action={<Export name="dictionary" rows={data.dictionary} />}>
        <input
          className="search"
          type="search"
          placeholder="Search variables or definitions"
          aria-label="Find a variable"
          value={term}
          onChange={(e) => setTerm(e.target.value)}
        />
        <dl className="dictionary">
          {rows.map((r) => (
            <div key={r.variable}>
              <dt>{r.variable}</dt>
              <dd>{r.definition}</dd>
            </div>
          ))}
        </dl>
        {!rows.length && <p role="status">No matching variables. Try a shorter term.</p>}
      </Panel>
      <Panel title="Sources and reproducibility">
        <div className="prose">
          <p>
            <a href="https://doi.org/10.18128/D010.V16.0" target="_blank" rel="noopener">
              IPUMS USA, version 16.0
            </a>{' '}
            provides the 2010–2019 one-year ACS files. The study uses the supplied KFF Medicaid expansion
            dates and Bureau of Labor Statistics annual state unemployment rates. See the{' '}
            <a href="./reports/technical.pdf">technical report</a> for full references and limitations.
          </p>
          <p>
            Hamzeh Arabiyat conducted the original undergraduate research at Lake Forest College. The
            software, replication and subsequent extensions were built with extensive AI assistance. The
            extension protocol was written after the original estimates were known.
          </p>
          <p>
            In the repository, run <code>python manage.py demo</code> to open this read-only release.
            Authorized researchers can supply an independently obtained IPUMS extract and run{' '}
            <code>python -m scripts.authorized path/to/extract.dta</code> in the research environment.
            The public release contains aggregate results only.
          </p>
        </div>
      </Panel>
    </>
  )
}
const reports = [
  {
    file: 'brief.pdf',
    title: 'Executive policy brief',
    desc: 'Two pages on coverage, work and policy implications.',
    Icon: FileText,
    type: 'PDF',
  },
  {
    file: 'technical.pdf',
    title: 'Technical research report',
    desc: 'Methods, model specifications, diagnostics and limitations.',
    Icon: BookOpenText,
    type: 'PDF',
  },
  {
    file: 'workbook.xlsx',
    title: 'Analytical workbook',
    desc: 'State-year indicators, estimated effects and sensitivity checks.',
    Icon: FileSpreadsheet,
    type: 'XLSX',
  },
]
const figures = [
  ['forest', 'Four primary estimates'],
  ['events', 'Event time and coverage'],
  ['trends', 'Coverage and employment trends'],
  ['sample', 'Sample selection'],
  ['robustness', 'Alternative coverage models'],
  ['equity', 'Insurance by subgroup'],
]
export function Reports({ data }: WithData) {
  const tables = [
    'states',
    'groups',
    'models',
    'replication',
    'att',
    'cohorts',
    'cohort_tests',
    'events',
    'trends',
    'subgroups',
    'loo',
    'summary',
    'flow',
    'dictionary',
  ] as const
  const names = [
    'State-year indicators',
    'Demographic trends',
    'Model estimates',
    'Replication audit',
    'Post-adoption averages',
    'Cohort-time estimates',
    'First-year equality tests',
    'Event study',
    'Pre-trend series',
    'Subgroup comparisons',
    'State omissions',
    'Summary statistics',
    'Sample selection',
    'Variable dictionary',
  ]
  return (
    <>
      <Heading title="Reports and downloads">
        All files cover the 2010–2019 study. Downloads contain aggregate results and research documentation.
      </Heading>
      <div className="downloads">
        {reports.map(({ file, title, Icon, type, desc }) => (
          <div className="panel document" key={file}>
            <Icon size={27} aria-hidden />
            <h2>{title}</h2>
            <p>{desc}</p>
            <a
              className="btn secondary"
              href={'./reports/' + file}
              download
              aria-label={'Download ' + type + ' · ' + title}
            >
              <ArrowDownToLine size={16} aria-hidden />
              Download {type}
            </a>
          </div>
        ))}
      </div>
      <Panel title="Research figures" desc="Use PNG for slides, SVG for editing or PDF for print.">
        <div className="gallery">
          {figures.map(([file, title]) => (
            <div className="figure" key={file}>
              <a href={'./reports/figures/' + file + '.png'} target="_blank" rel="noopener">
                <img loading="lazy" alt={title} src={'./reports/figures/' + file + '.png'} />
              </a>
              <h3>{title}</h3>
              <div>
                {['png', 'svg', 'pdf'].map((ext) => (
                  <a
                    download
                    key={ext}
                    href={'./reports/figures/' + file + '.' + ext}
                    aria-label={'Download ' + title + ' ' + ext.toUpperCase()}
                  >
                    {ext.toUpperCase()}
                  </a>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Panel>
      <Panel
        title="Aggregate data"
        desc="CSV downloads retain the model scale. Rates are proportions except for BLS unemployment, which is in percent. Hours are weekly."
      >
        <div className="files">
          {tables.map((k, i) => (
            <div key={k}>
              <span>
                {names[i]}
                <small>{int(data[k].length)} rows</small>
              </span>
              <Export name={k} rows={data[k]} />
            </div>
          ))}
        </div>
        <Note>
          These exports do not include survey records or the original academic documents. Credit the cited
          data providers and study when using results. <More to="methods">View documentation</More>
        </Note>
      </Panel>
    </>
  )
}
