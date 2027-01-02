import { useEffect, useRef, useState } from 'react'

import Card from '../components/Card.jsx'
import Field from '../components/Field.jsx'
import RecordForm from '../components/RecordForm.jsx'
import RecordList, { RecordLink } from '../components/RecordList.jsx'
import useSave from '../hooks/useSave.js'
import { askQuestion } from '../services/api.js'
import { showDate } from '../utils/dates.js'

const MESSAGES = { question: 'Enter a question. It can have at most 500 characters.' }

// What the page shows for each status from the API. Without a "text", it is the answer itself.
const RESULTS = {
  answered: { title: 'Answer', listTitle: 'Sources' },
  answered_without_sources: { title: 'Answer', listTitle: 'Closest records' },
  not_found: {
    title: 'Not found',
    text: 'Your notes and requests do not seem to have the answer.',
    listTitle: 'Closest records',
  },
  unavailable: {
    title: 'No answer right now',
    text: 'Google Gemini is not available. These records have words from your question, or a similar meaning.',
    listTitle: 'Matching records',
  },
  limit_reached: {
    title: 'You asked 50 questions today',
    text: 'You can ask again within 24 hours. Until then, you see the records with words from your question.',
    listTitle: 'Matching records',
  },
}

const TYPES = { note: 'Note', request: 'Request' }

// Only one question runs at a time, because "Ask" is disabled until its answer or error is here.
// So an old answer can never replace a newer one.
export default function AskPage() {
  const [result, setResult] = useState(null)
  const saving = useSave(MESSAGES, ask, { onSaved: (form, answer) => setResult(answer) })

  // The old answer goes away first, so it never stands below another question.
  function ask({ question }) {
    setResult(null)
    return askQuestion(question)
  }

  return (
    <div className="space-y-6">
      <Card>
        <RecordForm title="Ask" saving={saving} saveWord="Ask" busyWord="Asking…">
          <Field
            label="Your question"
            name="question"
            rows={3}
            hint="Google Gemini writes the answer, so use only demo data."
            error={saving.errors.question}
          />
        </RecordForm>
        {/* Always on the page, because a screen reader announces only a change inside it. */}
        <div role="status">
          {saving.isSaving && (
            <p className="mt-4 text-quiet">Searching your notes and requests…</p>
          )}
        </div>
      </Card>
      {result && <Result {...result} />}
    </div>
  )
}

function Result({ status, answer, records }) {
  const heading = useRef(null)
  const { title, text = answer, listTitle } = RESULTS[status]

  // "Ask" lost the focus when it was disabled, so the title gets it. If the user is already
  // somewhere else, such as in the field, the focus stays there. On a phone, scroll-mb also brings
  // the first lines of the text above the menu.
  useEffect(() => {
    const { activeElement } = document
    if (activeElement === document.body || activeElement.type === 'submit') heading.current.focus()
  }, [])

  return (
    <>
      <Card tone="main">
        <h2 ref={heading} tabIndex={-1} className="scroll-mb-40 text-section">
          {title}
        </h2>
        <p className="mt-2 wrap-anywhere whitespace-pre-wrap">{text}</p>
      </Card>
      <div>
        <RecordList title={listTitle} {...emptyMessage(status)}>
          {records.map((record) => (
            <FoundRecord key={`${record.type}-${record.id}`} record={record} />
          ))}
        </RecordList>
      </div>
    </>
  )
}

// The API finds no record at all for "not_found" only if the user has no notes and requests.
function emptyMessage(status) {
  if (status === 'not_found') {
    return {
      emptyTitle: 'There is nothing to search yet',
      emptyText:
        'Notes and requests are added on the page of their project. Open a client to find its projects.',
    }
  }
  return {
    emptyTitle: 'No record was found',
    emptyText: 'No note or request has words from your question.',
  }
}

// A note has no page of its own, so it opens its project. There are only spans here, because all
// of this is inside a link.
function FoundRecord({ record }) {
  const { type, id, title, text, agreed_on, project, client } = record
  const start = text.length > 150 ? `${text.slice(0, 150)}…` : text
  return (
    <RecordLink
      to={type === 'note' ? `/projects/${project.id}` : `/requests/${id}`}
      name={`${TYPES[type]}: ${title ?? showDate(agreed_on)}`}
      detail={
        <>
          <span className="block">
            {client.name} <span aria-hidden="true">&gt;</span> {project.name}
          </span>
          <span className="mt-1 block whitespace-pre-wrap">{start}</span>
        </>
      }
    />
  )
}
