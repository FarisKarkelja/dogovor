// An input with its label, required if it is not marked as optional. With "rows" it is a field
// with several lines, and with <option> elements inside it is a dropdown list.
// A screen reader reads the hint and the error with the input.
// Two fields with the same name on one page each need their own "id".
export default function Field({
  label,
  name,
  id = name,
  optional = false,
  hint,
  error,
  children,
  ...inputProps
}) {
  const Input = children ? 'select' : inputProps.rows ? 'textarea' : 'input'
  const hintId = hint && `${id}-hint`
  const errorId = error && `${id}-error`

  return (
    <div className="mt-4">
      <label htmlFor={id} className="font-medium">
        {label}
        {optional && <span className="font-normal text-quiet"> (optional)</span>}
      </label>
      {hint && (
        <p id={hintId} className="text-quiet">
          {hint}
        </p>
      )}
      <Input
        id={id}
        name={name}
        required={!optional}
        aria-invalid={Boolean(error)}
        aria-describedby={[hintId, errorId].filter(Boolean).join(' ') || undefined}
        className="mt-1 block w-full rounded-xl border border-quiet bg-white px-3 py-3 aria-invalid:border-danger"
        {...inputProps}
      >
        {children}
      </Input>
      {error && (
        <p id={errorId} role="alert" className="mt-1 text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
