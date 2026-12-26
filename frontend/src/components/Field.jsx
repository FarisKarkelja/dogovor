// An input with its label, required if it is not marked as optional. With "rows" it is a field
// with several lines. A screen reader reads the hint and the error with the input.
export default function Field({ label, name, optional = false, hint, error, ...inputProps }) {
  const Input = inputProps.rows ? 'textarea' : 'input'
  const hintId = hint && `${name}-hint`
  const errorId = error && `${name}-error`

  return (
    <div className="mt-4">
      <label htmlFor={name} className="font-medium">
        {label}
        {optional && <span className="font-normal text-slate-600"> (optional)</span>}
      </label>
      {hint && (
        <p id={hintId} className="text-slate-600">
          {hint}
        </p>
      )}
      <Input
        id={name}
        name={name}
        required={!optional}
        aria-invalid={Boolean(error)}
        aria-describedby={[hintId, errorId].filter(Boolean).join(' ') || undefined}
        className="mt-1 block w-full rounded-md border border-slate-500 px-3 py-3 aria-invalid:border-red-700"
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
