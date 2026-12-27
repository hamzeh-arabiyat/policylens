import { useState, useRef } from 'react'
import { ArrowUpRight, MessageSquareText, RotateCcw, Send } from 'lucide-react'
import { answerQuestion, enrichAnswer, type Answer } from './assistant'
import type { WithData } from './data'
import { Heading, More, Note, Panel } from './ui'
const guideEnabled = import.meta.env.VITE_ENABLE_GUIDE === '1'
const prompts = [
  'What happened to insurance coverage after expansion?',
  'Did Medicaid expansion reduce employment?',
  'How did state clustering affect the results?',
  'How does Illinois compare with Texas?',
  'What evidence supports parallel trends?',
  'What are the principal limitations?',
]
type Exchange = { question: string; answer: Answer }
export default function Assistant({ data }: WithData) {
  const [questions, setQuestions] = useState<Exchange[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const input = useRef<HTMLTextAreaElement>(null)
  async function ask(text: string) {
    const q = text.trim()
    if (!q || busy) return
    setQuestion('')
    setBusy(true)
    const initial = answerQuestion(q, data, questions.at(-1)?.answer.context)
    const answer = guideEnabled ? await enrichAnswer(initial).catch(() => initial) : initial
    setQuestions((qs) => [...qs, { question: q, answer }])
    setBusy(false)
    requestAnimationFrame(() => input.current?.focus({ preventScroll: true }))
  }
  return (
    <>
      <Heading title="Research assistant">
        Ask about the available data and estimates. Answers use curated explanations and calculations from the
        released tables.
      </Heading>
      <div className="cols wide chat">
        <Panel
          title={guideEnabled ? 'Optional AI guidance' : 'Offline research queries'}
          desc={
            guideEnabled
              ? 'A model may select a reviewed interpretation using only the topic. All calculations stay in this browser.'
              : 'Rule-based answers · No generative AI, API key or external requests'
          }
          action={
            questions.length > 0 && (
              <button
                type="button"
                disabled={busy}
                className="export"
                onClick={() => {
                  setQuestions([])
                  setQuestion('')
                  input.current?.focus()
                }}
              >
                <RotateCcw size={15} aria-hidden />
                Clear
              </button>
            )
          }
        >
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void ask(question)
            }}
          >
            <textarea
              ref={input}
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault()
                  void ask(question)
                }
              }}
              maxLength={500}
              aria-label="Study question"
              placeholder="Ask about coverage, employment or a state comparison…"
            />
            <div>
              <small>Press Enter to ask</small>
              <button className="btn primary" disabled={!question.trim() || busy}>
                <Send size={15} aria-hidden />
                {busy ? 'Checking…' : 'Ask question'}
              </button>
            </div>
          </form>
          <div aria-live="polite" aria-relevant="additions">
            {[...questions].reverse().map(({ question, answer }, i) => (
              <article key={questions.length - 1 - i} className="answer">
                <h3>{question}</h3>
                <p>{answer.text}</p>
                <small>
                  {answer.abstained ? 'Scope limit' : 'Source'} · {answer.source}
                </small>
                {answer.guided && <small>AI-selected context · figures calculated locally</small>}
              </article>
            ))}
          </div>
          {!questions.length && (
            <Note>
              Start with one outcome or a pair of states. Follow up on the same estimate by asking about
              uncertainty. For unsupported measures, the assistant will explain the limits of the study.
            </Note>
          )}
        </Panel>
        <Panel title="Try a question">
          <div className="prompts">
            {prompts.map((q) => (
              <button type="button" key={q} disabled={busy} onClick={() => void ask(q)}>
                {q}
                <ArrowUpRight size={16} aria-hidden />
              </button>
            ))}
          </div>
        </Panel>
      </div>
      <p className="fine">
        The assistant uses full study results regardless of selections elsewhere. Answers can misinterpret
        ambiguous wording. Check the cited table before sharing a result.{' '}
        <More to="reports">Download the tables</More>
      </p>
    </>
  )
}
