import { StrictMode, Suspense, lazy, useEffect, useState, useRef, Component, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowDownToLine,
  ArrowUpRight,
  BookOpen,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  ChevronRight,
  HeartPulse,
  Layers3,
  LayoutGrid,
  Map as MapIcon,
  Menu,
  MessageSquareText,
  Scale,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { validate, type Results } from './data'
import { Overview, Outcomes } from './outcomes'
import { Inference, Equity, Robustness } from './models'
import { Methods, Reports } from './resources'
import './style.css'
const PolicyMap = lazy(() => import('./map'))
const Assistant = lazy(() => import('./chat'))
const sections = [
  {
    name: 'Study',
    pages: [
      ['overview', 'Overview', LayoutGrid],
      ['map', 'Policy map', MapIcon],
      ['coverage', 'Insurance coverage', HeartPulse],
      ['labor', 'Labor market', BriefcaseBusiness],
    ],
  },
  {
    name: 'Analysis',
    pages: [
      ['inference', 'Causal inference', ChartNoAxesCombined],
      ['equity', 'Health equity', Scale],
      ['robustness', 'Robustness', SlidersHorizontal],
      ['methods', 'Data & methods', BookOpen],
    ],
  },
  {
    name: 'Resources',
    pages: [
      ['assistant', 'Research assistant', MessageSquareText],
      ['reports', 'Downloads', ArrowDownToLine],
    ],
  },
] as const
const pages = [...sections[0].pages, ...sections[1].pages, ...sections[2].pages]
type Route = (typeof pages)[number][0]
const locationPage = () => pages.find(([key]) => key === location.hash.slice(1)) ?? pages[0]

function Content({ data, route }: { data: Results; route: Route }) {
  switch (route) {
    case 'overview':
      return <Overview data={data} />
    case 'coverage':
    case 'labor':
      return <Outcomes data={data} kind={route} />
    case 'map':
      return <PolicyMap data={data} />
    case 'inference':
      return <Inference data={data} />
    case 'equity':
      return <Equity data={data} />
    case 'robustness':
      return <Robustness data={data} />
    case 'methods':
      return <Methods data={data} />
    case 'assistant':
      return <Assistant data={data} />
    case 'reports':
      return <Reports data={data} />
  }
}
function Loading() {
  return (
    <div className="loading" role="status">
      <Layers3 size={24} aria-hidden />
      <span>Loading study results…</span>
    </div>
  )
}
function Failure() {
  return (
    <div className="failure" role="alert">
      <h1>Study results unavailable</h1>
      <p>
        The study files could not be loaded or validated. Open the dashboard through its local launcher or
        check your connection.
      </p>
      <button className="btn primary" onClick={() => location.reload()}>
        Try again
      </button>
    </div>
  )
}
class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? <Failure /> : this.props.children
  }
}

function Brand({ close }: { close?: () => void }) {
  return (
    <a href="#overview" className="brand" onClick={close} aria-label="PolicyLens home">
      <img alt="" width="38" height="38" src="./mark.svg" />
      <span>
        Policy<span>Lens</span>
      </span>
    </a>
  )
}
function Navigation({ active, close }: { active: Route; close?: () => void }) {
  return (
    <nav aria-label="Research sections">
      {sections.map((section) => (
        <div className="nav-block" key={section.name}>
          <div className="nav-caption">{section.name}</div>
          {section.pages.map(([key, name, Icon]) => (
            <a key={key} href={'#' + key} onClick={close} aria-current={active === key ? 'page' : undefined}>
              <Icon size={18} aria-hidden />
              {name}
            </a>
          ))}
        </div>
      ))}
    </nav>
  )
}
function App() {
  const [[route, title], setPage] = useState(locationPage)
  const [data, setData] = useState<Results | null>(null)
  const [failed, setFailed] = useState(false)
  const menu = useRef<HTMLDialogElement>(null)
  const content = useRef<HTMLElement>(null)
  const group = sections.find((s) => s.pages.some((p) => p[0] === route))!.name
  useEffect(() => {
    const controller = new AbortController()
    fetch('./data/results.json', { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error('Missing release')
        return r.json()
      })
      .then((raw) => setData(validate(raw)))
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true)
      })
    return () => controller.abort()
  }, [])
  useEffect(() => {
    const navigate = () => {
      setPage(locationPage())
      window.scrollTo(0, 0)
      content.current?.focus({ preventScroll: true })
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  useEffect(() => {
    document.title = title + ' · PolicyLens'
  }, [title])
  return (
    <>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault()
          content.current?.focus()
        }}
      >
        Skip to results
      </a>
      <header className="mast">
        <button
          type="button"
          className="icon menu"
          aria-label="Open navigation"
          onClick={() => menu.current?.showModal()}
        >
          <Menu size={23} />
        </button>
        <Brand />
        <span className="subtitle">Healthcare Economics &amp; Policy Analytics</span>
        <div className="mast-right">
          <a className="ask" href="#assistant">
            <MessageSquareText size={17} aria-hidden />
            Ask PolicyLens
          </a>
          <a href="./reports/brief.pdf" className="btn primary" target="_blank" rel="noopener">
            Policy brief <ArrowUpRight size={16} aria-hidden />
          </a>
        </div>
      </header>
      <div className="shell">
        <aside className="sidebar">
          <Navigation active={route} />
          <div className="credit">
            <span>Original study</span>
            <b>Hamzeh Arabiyat</b>
            <div>Lake Forest College</div>
          </div>
        </aside>
        <dialog
          ref={menu}
          aria-label="Study navigation"
          onClick={(e) => {
            if (e.target === menu.current) menu.current?.close()
          }}
        >
          <div className="drawer-head">
            <Brand close={() => menu.current?.close()} />
            <button className="icon" aria-label="Close navigation" onClick={() => menu.current?.close()}>
              <X size={21} />
            </button>
          </div>
          <Navigation active={route} close={() => menu.current?.close()} />
        </dialog>
        <main id="main" ref={content} tabIndex={-1}>
          <div className="breadcrumb">
            <span>{group}</span>
            <ChevronRight size={13} aria-hidden />
            <strong>{title}</strong>
            <span className="period">
              United States <span>·</span> 2010–2019
            </span>
          </div>
          <Boundary key={route}>
            <Suspense fallback={<Loading />}>
              {failed ? <Failure /> : !data ? <Loading /> : <Content route={route} data={data} />}
            </Suspense>
          </Boundary>
          <footer>
            <span>
              IPUMS USA · ACS 2010–2019 &nbsp; / &nbsp; KFF expansion dates &nbsp; / &nbsp; BLS unemployment
              rates
            </span>
            <a href="./THIRD_PARTY_NOTICES.txt" target="_blank" rel="noopener">
              Library licenses
            </a>
            <a href="#methods">
              Sources &amp; methods <ArrowUpRight size={14} aria-hidden />
            </a>
          </footer>
        </main>
      </div>
    </>
  )
}
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
