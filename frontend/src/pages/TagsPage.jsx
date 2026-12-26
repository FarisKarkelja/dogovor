import { useEffect, useState } from 'react'

import Button from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import DeleteDialog from '../components/DeleteDialog.jsx'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import RecordForm from '../components/RecordForm.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import useLoad from '../hooks/useLoad.js'
import useSave from '../hooks/useSave.js'
import { createTag, deleteTag, listTags, updateTag } from '../services/api.js'

const MESSAGES = { name: 'Enter a name. It can have at most 50 characters.' }

// Tags are added, renamed and deleted in place. After each change the list loads again, because
// the API decides its order.
export default function TagsPage() {
  const { data: tags, error, tryAgain, reload } = useLoad(listTags)
  const [editedId, setEditedId] = useState(null) // only one tag is edited at a time

  if (!tags) return <LoadState error={error} tryAgain={tryAgain} />

  return (
    <div className="space-y-6">
      <Card>
        {/* The title can get the focus from keepFocus. */}
        <h2 id="tags-title" tabIndex={-1} className="text-lg font-semibold">
          Tags
        </h2>
        <NewTagForm reload={reload} />
      </Card>

      {error && <ReloadError error={error} reload={reload} />}

      <Card>
        {tags.length === 0 ? (
          <>
            <h2 className="text-lg font-semibold">No tags yet</h2>
            <p className="mt-2 text-slate-600">Add the first tag with the form above.</p>
          </>
        ) : (
          <ul className="divide-y divide-slate-200">
            {tags.map((tag) => (
              <li key={tag.id} className="py-3">
                {tag.id === editedId ? (
                  <EditTag tag={tag} reload={reload} onClose={() => setEditedId(null)} />
                ) : (
                  <TagLine tag={tag} onEdit={() => setEditedId(tag.id)} />
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}

function NewTagForm({ reload }) {
  const saving = useSave(MESSAGES, save, { onSaved: startAgain })

  // The field is ready for the next tag without waiting for the list.
  async function save(values) {
    await createTag(values)
    reload()
  }

  return (
    <RecordForm saving={saving} saveWord="Add">
      <Field id="new-tag" label="New tag" name="name" error={saving.errors.name} />
    </RecordForm>
  )
}

function TagLine({ tag, onEdit }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <span className="font-medium wrap-anywhere">{tag.name}</span>
      <Button
        id={`edit-tag-${tag.id}`}
        kind="secondary"
        className="shrink-0"
        aria-label={`Edit ${tag.name}`}
        onClick={onEdit}
      >
        Edit
      </Button>
    </div>
  )
}

// The form to rename a tag, with the delete button below it.
// Both changes wait for the new list, so the old name does not show again for a moment.
function EditTag({ tag, reload, onClose }) {
  const saving = useSave(MESSAGES, save, { onSaved: onClose })

  useEffect(() => () => keepFocus(tag.id), [tag.id])

  async function save(values) {
    await updateTag(tag.id, values)
    await reload()
  }

  async function remove() {
    try {
      await deleteTag(tag.id)
    } catch (error) {
      // A tag that is already gone must leave the list too.
      if (error.status !== 404) throw error
    }
    await reload()
  }

  return (
    <>
      <RecordForm saving={saving} onCancel={onClose}>
        <Field
          id="tag-name"
          label="Name"
          name="name"
          defaultValue={tag.name}
          autoFocus
          error={saving.errors.name}
        />
      </RecordForm>
      <DeleteDialog
        title={`Delete the tag ${tag.name}?`}
        warning="It is removed from its requests. The requests stay."
        remove={remove}
        onDeleted={onClose}
      />
    </>
  )
}

// A change is saved, but the new list could not be loaded. The old list stays below.
function ReloadError({ error, reload }) {
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => () => keepFocus(), [])

  async function handleClick() {
    setIsLoading(true)
    await reload()
    setIsLoading(false)
  }

  return (
    <Card>
      <StatusMessage
        title="The list could not be updated"
        text={`Your change is saved. ${error.message}`}
        dot="bg-red-600"
      />
      <Button id="tags-try-again" onClick={handleClick}>
        {isLoading ? 'Loading…' : 'Try again'}
      </Button>
    </Card>
  )
}

// Empties the form for the next tag. If the user already works in another form, the focus stays
// there.
function startAgain(form) {
  form.reset()
  const { activeElement } = document
  if (activeElement === document.body || form.contains(activeElement)) form.elements.name.focus()
}

// A part of the page that closes takes the focus with it. The focus then goes to "Try again" if
// the list is old, or to the "Edit" button of the tag, or to the title if the tag is gone.
function keepFocus(tagId) {
  if (document.activeElement !== document.body) return
  const places = ['tags-try-again', `edit-tag-${tagId}`, 'tags-title']
  places
    .map((id) => document.getElementById(id))
    .find(Boolean)
    ?.focus()
}
