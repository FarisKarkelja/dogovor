// A required input with its label. A screen reader reads the hint and the error with the input.
export default function Field({ label, name, hint, error, ...inputProps }) {
  const hintId = hint && `${name}-hint`
  const errorId = error && `${name}-error`

  return (
    <div className="mt-4">
      <label htmlFor={name} className="font-medium">
        {label}
      </label>
      {hint && (
        <p id={hintId} className="text-slate-600">
          {hint}
        </p>
      )}
      <input
        id={name}
        name={name}
        required
        aria-invalid={Boolean(error)}
        aria-describedby={[hintId, errorId].filter(Boolean).join(' ') || undefined}
        className="mt-1 w-full rounded-md border border-slate-500 px-3 py-3 aria-invalid:border-red-700"
        {...inputProps}
      />
      {error && (
        <p id={errorId} role="alert" className="mt-1 text-red-700">
          {error}
        </p>
      )}
    </div>
  )
}
