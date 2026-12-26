import { useState } from 'react'

import useSave from '../hooks/useSave.js'
import { PRIORITIES, STATUSES } from '../utils/requests.js'
import Field from './Field.jsx'
import RecordForm from './RecordForm.jsx'
import TagPicker from './TagPicker.jsx'

const MESSAGES = {
  title: 'Enter a title. It can have at most 200 characters.',
  description: 'Enter a description. It can have at most 5,000 characters.',
  due_date: 'Enter a complete date, or leave this field empty.',
  new_tag: 'Add this tag, or empty this field.',
  tag_ids: 'Choose at most 50 tags.',
}

// The form for a new request and for changes. "request" has the values to start with, and "tags"
// are all own tags. "save" gets the new values and returns the saved request, whose page then opens.
export default function RequestForm({ title, request, tags, save, cancelTo }) {
  const [tagIds, setTagIds] = useState(request ? request.tags.map(({ id }) => id) : [])
  const saving = useSave(MESSAGES, saveWithTags, { check: findNewTag })
  const { errors } = saving

  async function saveWithTags(values) {
    const { id } = await save({ ...values, tag_ids: tagIds })
    return `/requests/${id}`
  }

  return (
    <RecordForm title={title} saving={saving} cancelTo={cancelTo}>
      <Field label="Title" name="title" defaultValue={request?.title} error={errors.title} />
      <Field
        label="Description"
        name="description"
        rows={8}
        defaultValue={request?.description}
        error={errors.description}
      />
      <div className="sm:grid sm:grid-cols-3 sm:gap-4">
        <Field label="Status" name="status" defaultValue={request?.status ?? 'open'}>
          {makeOptions(STATUSES)}
        </Field>
        <Field label="Priority" name="priority" defaultValue={request?.priority ?? 'medium'}>
          {makeOptions(PRIORITIES)}
        </Field>
        {/* A year before 1000 is half-typed: the browser reads "20" as the year 0020. */}
        <Field
          label="Due date"
          name="due_date"
          type="date"
          min="1000-01-01"
          optional
          defaultValue={request?.due_date}
          error={errors.due_date}
        />
      </div>
      <TagPicker loadedTags={tags} chosenIds={tagIds} setChosenIds={setTagIds} errors={errors} />
    </RecordForm>
  )
}

function makeOptions(words) {
  return Object.entries(words).map(([value, word]) => (
    <option key={value} value={value}>
      {word}
    </option>
  ))
}

// A new tag that is typed but not added would be lost, so the form does not save yet.
function findNewTag(form) {
  return form.elements['new-tag'].value.trim() ? ['new_tag'] : []
}
