import { useState } from 'react'
import { Link } from 'react-router'

import Button from '../components/Button.jsx'
import { logIn } from '../services/api.js'
import { clearNotice, saveLogin, useAuth } from '../stores/auth.js'

const INVALID = 'Enter a valid email address and a password of at most 128 characters.'
const INPUT = 'mt-1 w-full rounded-md border border-slate-500 px-3 py-3'

export default function LoginPage() {
  const notice = useAuth((state) => state.notice)
  const [error, setError] = useState(null)
  const [isSending, setIsSending] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const { email, password } = event.currentTarget.elements
    clearNotice()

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

      <label className="mt-4 block font-medium">
        Email
        <input name="email" type="email" autoComplete="username" required className={INPUT} />
      </label>

      <label className="mt-4 block font-medium">
        Password
        <input
          name="password"
          type={showPassword ? 'text' : 'password'}
          autoComplete="current-password"
          autoCapitalize="none"
          spellCheck="false"
          required
          className={INPUT}
        />
      </label>

      <label className="mt-2 flex w-fit cursor-pointer items-center gap-2 py-2">
        <input
          type="checkbox"
          checked={showPassword}
          onChange={(event) => setShowPassword(event.target.checked)}
          className="size-5 accent-slate-900"
        />
        Show password
      </label>

      {error && (
        <p role="alert" className="mt-2 text-red-700">
          {error}
        </p>
      )}
      <Button type="submit" disabled={isSending}>
        {isSending ? 'Logging in…' : 'Log in'}
      </Button>

      <p className="mt-4">
        <Link to="/status" className="inline-block py-2 underline">
          App status
        </Link>
      </p>
    </form>
  )
}
