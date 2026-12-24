import { useState } from 'react'

import Field from './Field.jsx'

export default function PasswordField(props) {
  const [isShown, setIsShown] = useState(false)

  return (
    <>
      <Field
        label="Password"
        name="password"
        type={isShown ? 'text' : 'password'}
        autoCapitalize="none"
        spellCheck="false"
        {...props}
      />
      <label className="mt-2 flex w-fit cursor-pointer items-center gap-2 py-2">
        <input
          type="checkbox"
          checked={isShown}
          onChange={(event) => setIsShown(event.target.checked)}
          className="size-5 accent-slate-900"
        />
        Show password
      </label>
    </>
  )
}
