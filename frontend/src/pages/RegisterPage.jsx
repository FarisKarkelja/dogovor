import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router'

import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import PasswordField from '../components/PasswordField.jsx'
import { logIn, register } from '../services/api.js'
import { saveLogin, setNotice } from '../stores/auth.js'

const MESSAGES = {
  name: 'Enter your name. It can have at most 100 characters.',
  email: 'Enter a valid email address.',
  password: 'The password must have 15 to 128 characters.',
}
const EMAIL_IS_USED = 'This email already has an account. Log in or use another email.'

export default function RegisterPage() {
  const navigate = useNavigate()
  const form = useRef(null)
  const [errors, setErrors] = useState({}) // a message for each wrong field, or for the form
  const [isSending, setIsSending] = useState(false)

  useEffect(() => {
    form.current.querySelector('[aria-invalid=true]')?.focus()
  }, [errors])

  async function handleSubmit(event) {
    event.preventDefault()
    const { name, email, password } = Object.fromEntries(new FormData(form.current))

    const found = checkFields(name, email, password)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setIsSending(true)
    try {
      await register(name, email, password)
    } catch (error) {
      setErrors(errorsFromApi(error))
      setIsSending(false)
      return
    }

    try {
      saveLogin(await logIn(email, password)) // App.jsx then opens the home page
    } catch {
      setNotice('Your account was created. Log in.')
      navigate('/login', { replace: true })
    }
  }

  // noValidate and method="post" have the same reasons as on the login page.
  return (
    <form ref={form} method="post" noValidate onSubmit={handleSubmit}>
      <h2 className="text-lg font-semibold">Create an account</h2>

      <Field label="Name" name="name" autoComplete="name" error={errors.name} />
      <Field label="Email" name="email" type="email" autoComplete="email" error={errors.email} />
      <PasswordField
        autoComplete="new-password"
        hint="At least 15 characters. A short sentence works well."
        error={errors.password}
      />

      {errors.form && (
        <p role="alert" className="mt-2 text-red-700">
          {errors.form}
        </p>
      )}
      <Button type="submit" disabled={isSending}>
        {isSending ? 'Creating account…' : 'Create account'}
      </Button>

      <p className="mt-4">
        Already have an account?{' '}
        <Link to="/login" className="inline-block py-2 text-accent underline">
          Log in
        </Link>
      </p>
    </form>
  )
}

// Finds what needs no API call. The API checks everything again.
function checkFields(name, email, password) {
  const length = [...password].length // counts characters like the backend, so an emoji is one
  const found = {}
  if (!name.trim()) found.name = MESSAGES.name
  if (!email) found.email = MESSAGES.email
  if (length < 15 || length > 128) found.password = MESSAGES.password
  return found
}

function errorsFromApi(error) {
  if (error.status === 409) return { email: EMAIL_IS_USED }
  if (error.status === 422) {
    return Object.fromEntries(error.fields.map((field) => [field, MESSAGES[field]]))
  }
  return { form: error.message }
}
