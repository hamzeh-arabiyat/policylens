/**
 * End-to-end checks of the static release. Set BASE_URL to test a local launcher.
 * QA_SHOTS=1 writes screenshots. QA_REVIEW=1 also writes temporary full-page review shots.
 */
import { chromium } from 'playwright'
import { AxeBuilder } from '@axe-core/playwright'
import { createServer } from 'node:http'
import { readFile, mkdir } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import os from 'node:os'
const root = path.resolve('dist')
const server = createServer(async (req, res) => {
  const headers = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.json': 'application/json',
    '.png': 'image/png',
    '.svg': 'image/svg+xml',
    '.pdf': 'application/pdf',
    '.woff2': 'font/woff2',
  }
  try {
    const file = path.resolve(
      root,
      '.' + new URL(req.url, 'http://localhost').pathname.replace(/\/$/, '/index.html'),
    )
    if (!file.startsWith(root + path.sep)) throw new Error('Outside root')
    const buf = await readFile(file)
    res.writeHead(200, { 'Content-Type': headers[path.extname(file)] ?? 'application/octet-stream' })
    res.end(buf)
  } catch {
    res.writeHead(404)
    res.end()
  }
})
let url = process.env.BASE_URL
if (!url) {
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve))
  url = 'http://127.0.0.1:' + server.address().port + '/'
}
const opts = {}
if (process.env.CHROME_PATH) opts.executablePath = process.env.CHROME_PATH
else if (!existsSync(chromium.executablePath())) opts.channel = 'chrome'
const shots = process.env.QA_SHOTS === '1'
const review = process.env.QA_REVIEW === '1'
const reviewDir = process.env.QA_TMP || path.join(os.tmpdir(), 'policylens-qa')
if (shots) await mkdir('../docs/screenshots', { recursive: true })
if (review) await mkdir(reviewDir, { recursive: true })
const browser = await chromium.launch({ headless: true, ...opts })
const errors = []
const audit = []
const failures = []
const sizes = [
  [1440, 950],
  [1280, 800],
  [390, 844],
  [768, 1024],
  [320, 740],
]
const routes = [
  'overview',
  'map',
  'coverage',
  'labor',
  'inference',
  'equity',
  'robustness',
  'methods',
  'assistant',
  'reports',
]
const screen = []
const start = Date.now()
let initialLoad
try {
  const context = await browser.newContext()
  const page = await context.newPage()
  page.setDefaultTimeout(5500)
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('response', (r) => {
    if (r.status() >= 400) errors.push(r.status() + ' ' + r.url())
  })
  page.on('request', (r) => {
    if (!r.url().startsWith(url) && !r.url().startsWith('data:') && !r.url().startsWith('blob:'))
      errors.push('Unexpected network request: ' + r.url())
  })
  const app = page.locator('main')
  const navigate = async (route) => {
    await page.goto(url + '#' + route)
    await app.locator('h1').waitFor()
    await page.waitForFunction(
      () => document.querySelector('nav a[aria-current=page]')?.hash === location.hash,
    )
    await page.evaluate(async () => {
      await document.fonts.ready
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
    })
    if (await app.locator('.failure').count()) throw Error('Route failed ' + route)
  }
  for (const [width, height] of sizes) {
    await page.setViewportSize({ width, height })
    for (const route of routes) {
      const tick = Date.now()
      await navigate(route)
      if (!initialLoad) initialLoad = Date.now() - tick
      await page.mouse.move(1, 1)
      if (route === 'reports') {
        await page.evaluate(
          async () =>
            await Promise.all(
              [...document.images].map(async (im) => {
                im.loading = 'eager'
                await im.decode()
              }),
            ),
        )
      }
      const stats = await page.evaluate(() => {
        // Measure visible labels and child bounds against the panel. A tick is deliberately
        // wider than the one-pixel rule it labels. Tables have keyboard-scrollable regions.
        const overs = []
        for (const p of document.querySelectorAll('main .panel, main .toolbar, main .heading')) {
          const b = p.getBoundingClientRect()
          for (const el of p.querySelectorAll(
            'p,a,button,span,input,select,textarea,svg text,strong,small,h2,h3,.forest-value,.forest-label',
          )) {
            if (el.closest('.table-scroll') || !el.getClientRects().length) continue
            const r = el.getBoundingClientRect()
            if (r.left < b.left - 3 || r.right > b.right + 3)
              overs.push(el.tagName + ' ' + el.textContent.slice(0, 40))
          }
        }
        return {
          title: document.querySelector('h1').textContent,
          overflow: document.documentElement.scrollWidth - window.innerWidth,
          overs,
          height: document.body.scrollHeight,
        }
      })
      if (stats.overflow > 0 || stats.overs.length) failures.push({ route, width, ...stats })
      screen.push([route, width, stats.height])
      if (shots && width === 1440) await page.screenshot({ path: '../docs/screenshots/' + route + '.png' })
      if (review)
        await page.screenshot({ path: path.join(reviewDir, route + '-' + width + '.png'), fullPage: true })
      if (width === 1440 || width === 390) {
        const a = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
          .analyze()
        for (const v of a.violations)
          audit.push([route, width, v.id, v.nodes[0].target, v.nodes[0].failureSummary])
      }
    }
    console.log('Reviewed ' + width + 'px')
  }
  console.log(
    JSON.stringify({
      initialLoadMs: initialLoad,
      layout: failures,
      axe: audit,
      errors,
      screenCount: screen.length,
    }),
  )
  await page.setViewportSize({ width: 390, height: 840 })
  await page.getByLabel('Open navigation').click()
  await page.locator('dialog nav a[href="#overview"]').click()
  await app.locator('.overview').waitFor()
  await page.setViewportSize({ width: 1440, height: 950 })
  const data = await (await page.request.get(url + 'data/results.json')).json()
  const select = (name, v) => page.getByRole('combobox', { name, exact: true }).selectOption(v)
  const has = async (text) => assert.ok((await app.innerText()).includes(text), 'Missing ' + text)
  const filename = async (selector) => {
    const [file] = await Promise.all([page.waitForEvent('download'), selector.click()])
    assert.equal(await file.failure(), null)
    return file
  }
  await has(data.meta.n.toLocaleString('en-US'))
  for (const m of data.models.filter((m) => m.spec === 'clustered'))
    await has((Math.abs(m.b) * (m.outcome === 'hours' ? 1 : 100)).toFixed(2))
  const csv = await filename(app.locator('.export').first())
  assert.equal((await readFile(await csv.path(), 'utf8')).trim().split('\n').length, 5)
  await app.locator('.chart-frame rect[tabindex]').nth(3).hover()
  assert.match(await app.locator('.tip').innerText(), /2013/)
  await select('Series', 'medicaid')
  await navigate('map')
  assert.equal(await app.locator('.us-map svg>path').count(), 51)
  await app.getByLabel('Survey year').press('Home')
  await has('Expansion exposure in 2010')
  await select('Map measure', 'anycov')
  await select('Selected state', 'Ohio')
  await select('Comparison state', 'Florida')
  await has('Ohio minus Florida')
  await app.locator('.us-map .selectable').first().hover()
  await app.locator('.tip').waitFor()
  await app.locator('.us-map .selectable').first().click()
  await navigate('coverage')
  await select('Measure', 'uninsured')
  await select('Breakdown', 'Region')
  await select('Group', 'Northeast')
  await has('Northeast')
  await has('No comparison states')
  await app.getByRole('checkbox').check()
  await has('dispersion across states')
  await navigate('labor')
  await select('Measure', 'workedhours')
  await has('Hours among employed')
  await navigate('inference')
  await select('Outcome', 'employed')
  await select('Alternative specification', 'att_later')
  assert.equal(await app.getByRole('combobox', { name: 'Comparison group' }).inputValue(), 'Not yet')
  await select('Comparison group', 'Never')
  assert.equal(
    await app.getByRole('combobox', { name: 'Alternative specification' }).inputValue(),
    'att_never',
  )
  await select('Alternative specification', 'probit_clustered')
  await select('First exposure', '2015')
  await select('Comparison group', 'Not yet')
  await app.getByText('Adjusted', { exact: true }).click()
  await has('Probit')
  await navigate('equity')
  await select('Breakdown', 'Race')
  await select('Outcome', 'medicaid')
  await has('Black')
  await select('Breakdown', 'Region')
  await has('no non-adopter states')
  await navigate('robustness')
  await select('Specification family', 'Timing')
  await has('2012 placebo')
  await select('Outcome', 'employed')
  await has('+0.442 pp')
  await app.getByRole('button', { name: 'Estimate', exact: true }).first().click()
  assert.equal(await app.locator('th[aria-sort=ascending]').count(), 1)
  await navigate('methods')
  await app.locator('input[type=search]').fill('unavailableXYZ')
  await has('No matching')
  await navigate('assistant')
  await app.locator('.prompts button').first().click()
  await has('2.77')
  await app.locator('textarea').fill('What was spending on cancer treatment?')
  await app.locator('textarea').press('Enter')
  await has('Scope limit')
  await app.getByText('Clear', { exact: true }).click()
  assert.equal(await app.locator('.answer').count(), 0)
  await navigate('reports')
  const links = await page.locator('main a[download]').evaluateAll((els) => els.map((e) => e.href))
  assert.equal(links.length, 21)
  for (const link of links) {
    const response = await page.request.get(link)
    assert.equal(response.status(), 200, link)
    const buf = await response.body()
    assert.ok(buf.length > 500, link)
    if (link.endsWith('.pdf')) assert.equal(buf.subarray(0, 4).toString(), '%PDF')
    if (link.endsWith('.xlsx')) assert.equal(buf.subarray(0, 2).toString(), 'PK')
  }
  await filename(app.locator('a[download]').first())
  const errPage = await browser.newPage()
  await errPage.route('**/data/results.json', async (r) => {
    await new Promise((resolve) => setTimeout(resolve, 500))
    await r.fulfill({ json: { meta: { n: 0 } } })
  })
  await errPage.goto(url, { waitUntil: 'domcontentloaded' })
  await errPage.locator('.loading').waitFor({ timeout: 3000 })
  await errPage.locator('.failure').waitFor({ timeout: 3000 })
  await errPage.close()
  assert.deepEqual(errors, [])
  assert.deepEqual(failures, [])
  assert.deepEqual(audit, [])
  console.log(
    'PASS · routes, loading, mobile menu, CSV content, tooltips, controls, sorting, assistant, empty/error states and 21 downloads · ' +
      (Date.now() - start) +
      ' ms',
  )
} finally {
  await browser.close()
  server.close()
}
