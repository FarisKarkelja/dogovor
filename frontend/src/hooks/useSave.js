import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'

// Checks and saves a form, and then opens another page.
// "messages" has one text for each field, shown when the field is wrong.
// "save" gets the values, calls the API and returns the address of the next page.
// A form that stays on its page has "onSaved" instead of a next page. It gets the form element.
export default function useSave(messages, save, onSaved) {
  const navigate = useNavigate()
  const form = useRef(null)
  const [errors, setErrors] = useState({}) // a message for each wrong field, or for the form
  const [isSaving, setIsSaving] = useState(false)

  // The first wrong field gets the focus. After an error for the whole form it is "Save",
  // because "Save" lost the focus when it was disabled.
  useEffect(() => {
    const target = errors.form ? '[type=submit]' : '[aria-invalid=true]'
    form.current.querySelector(target)?.focus()
  }, [errors])

  async function handleSubmit(event) {
    event.preventDefault()

    const empty = findEmptyFields(form.current)
    setErrors(pickMessages(messages, empty))
    if (empty.length > 0) return

    setIsSaving(true)
    let nextPage
    try {
      nextPage = await save(readValues(form.current))
    } catch (error) {
      setErrors(errorsFromApi(error, messages))
      setIsSaving(false)
      return
    }

    // The form is gone if the user opened another page meanwhile. That page then stays open.
    if (!form.current) return
    if (onSaved) {
      setIsSaving(false)
      onSaved(form.current)
    } else {
      // The next page replaces the form, so the back button does not return to it.
      navigate(nextPage, { replace: true })
    }
  }

  return { form, errors, isSaving, handleSubmit }
}

// The browser checks only the required fields. The API checks everything else.
function findEmptyFields(form) {
  const inputs = [...form.elements]
  return inputs.filter((input) => input.required && !input.value.trim()).map((input) => input.name)
}

// An empty optional field becomes null, never an empty text.
function readValues(form) {
  const values = [...new FormData(form)]
  return Object.fromEntries(values.map(([name, text]) => [name, text.trim() || null]))
}

function errorsFromApi(error, messages) {
  // Only a tag gets a 409, when its name is already used. The API has the message for it.
  if (error.status === 409) return { name: error.message }

  const wrong = (error.fields ?? []).filter((field) => field in messages)
  return wrong.length > 0 ? pickMessages(messages, wrong) : { form: error.message }
}

function pickMessages(messages, fields) {
  return Object.fromEntries(fields.map((field) => [field, messages[field]]))
}
