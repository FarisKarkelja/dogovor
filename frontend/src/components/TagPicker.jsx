import { useRef, useState } from 'react'

import { createTag, listTags } from '../services/api.js'
import Button from './Button.jsx'
import Field from './Field.jsx'

const WRONG_NAME = 'Enter a name. It can have at most 50 characters.'

// The part of the request form where tags are chosen and added. "loadedTags" are all own tags.
// The form keeps "chosenIds", because it saves them. "errors" are the messages of the form.
export default function TagPicker({ loadedTags, chosenIds, setChosenIds, errors }) {
  const newTag = useRef(null)
  const [tags, setTags] = useState(loadedTags)
  const [text, setText] = useState('')
  const [addError, setAddError] = useState(null)
  const [isAdding, setIsAdding] = useState(false)

  // The messages of the form are from the last save. They are old after typing or adding.
  const [oldErrors, setOldErrors] = useState(null)
  const formError = errors !== oldErrors && (text.trim() ? errors.new_tag : errors.tag_ids)

  function toggle(id) {
    setChosenIds((ids) => (ids.includes(id) ? ids.filter((other) => other !== id) : [...ids, id]))
  }

  async function handleAdd() {
    if (isAdding) return
    newTag.current.focus() // "Add" would lose the focus, because it is disabled while adding

    const name = text.trim()
    setOldErrors(errors)
    setAddError(name ? null : WRONG_NAME)
    if (!name) return

    setIsAdding(true)
    try {
      const { id } = await createOrFind(name)
      setChosenIds((ids) => (ids.includes(id) ? ids : [...ids, id]))
      setText('')
    } catch (error) {
      setAddError(error.status === 422 ? WRONG_NAME : error.message)
    }
    setIsAdding(false)
  }

  // If the name is already used, for example since another tab added it, the existing tag is taken.
  async function createOrFind(name) {
    try {
      const tag = await createTag({ name })
      setTags((tags) => [...tags, tag])
      return tag
    } catch (error) {
      if (error.status !== 409) throw error

      const allTags = await listTags()
      const existing = allTags.find((tag) => tag.name.toLowerCase() === name.toLowerCase())
      if (!existing) throw error

      setTags(allTags)
      // A tag that was deleted meanwhile has no button any more, so it cannot stay chosen.
      setChosenIds((ids) => ids.filter((id) => allTags.some((tag) => tag.id === id)))
      return existing
    }
  }

  function handleChange(event) {
    setText(event.target.value)
    setOldErrors(errors)
    setAddError(null)
  }

  // Without this, Enter would save the request.
  function handleKeyDown(event) {
    if (event.key !== 'Enter') return
    event.preventDefault()
    handleAdd()
  }

  // "New tag" has no name, so its text is never sent with the request.
  return (
    <fieldset className="mt-4 min-w-0">
      <legend className="font-medium">
        Tags <span className="font-normal text-slate-600">(optional)</span>
      </legend>
      <div className="mt-1 flex flex-wrap gap-2">
        {tags.map(({ id, name }) => (
          <TagButton key={id} isChosen={chosenIds.includes(id)} onClick={() => toggle(id)}>
            {name}
          </TagButton>
        ))}
      </div>

      <Field
        ref={newTag}
        id="new-tag"
        label="New tag"
        required={false}
        value={text}
        readOnly={isAdding}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        error={formError || addError}
      />
      <Button kind="secondary" aria-label="Add tag" disabled={isAdding} onClick={handleAdd}>
        {isAdding ? 'Adding…' : 'Add'}
      </Button>
    </fieldset>
  )
}

function TagButton({ isChosen, ...buttonProps }) {
  const look = isChosen
    ? 'border-transparent bg-accent text-white hover:bg-accent-hover'
    : 'border-slate-500 bg-white hover:bg-slate-100'
  return (
    <button
      type="button"
      aria-pressed={isChosen}
      className={`cursor-pointer rounded-full border px-3 py-2 wrap-anywhere ${look}`}
      {...buttonProps}
    />
  )
}
