import useSave from '../hooks/useSave.js'
import { EARLIEST_DATE } from '../utils/dates.js'
import Field from './Field.jsx'
import RecordForm from './RecordForm.jsx'

const MESSAGES = {
  content: 'Enter a text. It can have at most 5,000 characters.',
  agreed_on: 'Enter a complete date.',
}

// The form for a new note and for changes. "note" has the values to start with. A new note has
// only a date. "save" gets the new values and returns the saved note, whose project then opens.
export default function NoteForm({ title, note, save, cancelTo }) {
  const saving = useSave(MESSAGES, async (values) => {
    const { project_id } = await save(values)
    return `/projects/${project_id}`
  })
  const { errors } = saving

  return (
    <RecordForm title={title} saving={saving} cancelTo={cancelTo}>
      <Field
        label="Text"
        name="content"
        rows={8}
        defaultValue={note.content}
        error={errors.content}
      />
      <div className="sm:max-w-xs">
        <Field
          label="Date of the agreement"
          name="agreed_on"
          type="date"
          min={EARLIEST_DATE}
          defaultValue={note.agreed_on}
          error={errors.agreed_on}
        />
      </div>
    </RecordForm>
  )
}
