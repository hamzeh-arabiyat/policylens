/**
 * Limit static build inputs to the reviewed release files. Vite copies every
 * file in public/, including dotfiles. This gate runs before bundling.
 * The Python release validator separately checks table fields and disclosure.
 */
import { readFileSync, writeFileSync, readdirSync, lstatSync } from 'node:fs'
import { join } from 'node:path'
import assert from 'node:assert/strict'

const readJson = (file) => JSON.parse(readFileSync(file, 'utf8'))
const reports = ['brief.pdf', 'technical.pdf', 'workbook.xlsx']
const figures = ['equity', 'events', 'forest', 'robustness', 'sample', 'trends']
const approved = [
  'data/results.json',
  'mark.svg',
  ...reports.map((name) => 'reports/' + name),
  ...figures.flatMap((name) => ['png', 'svg', 'pdf'].map((ext) => 'reports/figures/' + name + '.' + ext)),
]
function review(path = 'public', rel = '') {
  const found = []
  for (const f of readdirSync(path, { withFileTypes: true })) {
    const name = rel + f.name
    assert(!f.isSymbolicLink(), 'Symbolic links are not release artifacts.')
    if (f.isDirectory()) found.push(...review(join(path, f.name), name + '/'))
    else {
      assert(f.isFile() && lstatSync(join(path, f.name)).size > 0, 'Release files must be nonempty.')
      found.push(name)
    }
  }
  return found
}

if (process.argv[2] === 'check') {
  assert.deepEqual(
    review().sort(),
    [...approved].sort(),
    'Review any unexpected or missing public files before building.',
  )
  const data = readJson('public/data/results.json')
  assert.deepEqual(
    Object.keys(data).sort(),
    'meta flow states models coefficients loo groups subgroups cohorts events att cohort_tests trends replication nonlinear summary dictionary'
      .split(' ')
      .sort(),
    'Review new aggregate tables.',
  )
  assert(data.states.length === 510 && data.groups.length > 0 && data.groups.length < 1000)
  for (const row of [...data.groups, ...data.states]) {
    assert(
      row.excluded ? row.n == null : Number.isInteger(row.n) && row.n >= 100,
      'A public cell fails the release floor.',
    )
  }
  console.log('Checked ' + approved.length + ' public release files.')
} else if (process.argv[2] === 'notices') {
  const { packages } = readJson('package-lock.json')
  const notes = [
    'PolicyLens third-party notices',
    'The US Atlas geometry is based on U.S. Census Bureau 2017 cartographic boundary files.',
  ]
  for (const [name, pkg] of Object.entries(packages)) {
    if (!name || pkg.dev) continue
    assert(name.startsWith('node_modules/') && !name.includes('..'))
    const license = readFileSync(join(name, 'LICENSE'), 'utf8')
    notes.push(name.replace('node_modules/', '') + ' ' + pkg.version + '  (' + pkg.license + ')', license)
  }
  writeFileSync('dist/THIRD_PARTY_NOTICES.txt', notes.join('\n\n'))
} else throw Error('Use check or notices.')
