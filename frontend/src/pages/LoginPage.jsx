import { useState } from 'react'
import { Link } from 'react-router'

import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import PasswordField from '../components/PasswordField.jsx'
import { logIn } from '../services/api.js'
import { saveLogin, setNotice, useAuth } from '../stores/auth.js'

const INVALID = 'Enter a valid email address and a password of at most 128 characters.'

export default function LoginPage() {
  const notice = useAuth((state) => state.notice)
  const [error, setError] = useState(null)
  const [isSending, setIsSending] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const { email, password } = event.currentTarget.elements
    setNotice(null)

    const empty = [email, password].find((input) => !input.value)
    if (empty) {
      setError('Enter your email address and password.')
      empty.focus()
      return
    }

    setError(null)
    setIsSending(true)
    try {
      saveLogin(await logIn(email.value, password.value)) // App.jsx then opens the home page
    } catch (error) {
      setError(error.status === 422 ? INVALID : error.message)
      setIsSending(false)
    }
  }

  // noValidate: errors show in the page, in English. method="post" keeps the password out of
  // the address bar even if the browser ever sends the form itself.
  return (
    <form method="post" noValidate onSubmit={handleSubmit}>
      <h2 className="text-lg font-semibold">Log in</h2>
      {notice && (
        <p role="alert" className="mt-2 text-slate-600">
          {notice}
        </p>
      )}

      <Field label="Email" name="email" type="email" autoComplete="username" />
      <PasswordField autoComplete="current-password" />

      {error && (
        <p role="alert" className="mt-2 text-red-700">
          {error}
        </p>
      )}
      <Button type="submit" disabled={isSending}>
        {isSending ? 'Logging in…' : 'Log in'}
      </Button>

      <p className="mt-4">
        New here?{' '}
        <Link to="/register" className="inline-block py-2 text-accent underline">
          Create an account
        </Link>
      </p>
      <p>
        <Link to="/status" className="inline-block py-2 text-accent underline">
          App status
        </Link>
      </p>
    </form>
  )
}
