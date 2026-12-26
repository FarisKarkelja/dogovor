const KINDS = {
  main: 'border-transparent bg-accent text-white hover:bg-accent-hover disabled:bg-slate-500',
  secondary: 'border-slate-500 bg-white hover:bg-slate-100 disabled:bg-white disabled:text-slate-500',
  delete: 'border-transparent bg-red-700 text-white hover:bg-red-800 disabled:bg-slate-500',
}

// className is only for the place and the width of the button, not for its look.
export default function Button({
  kind = 'main',
  className = 'mt-4 w-full sm:w-auto',
  ...buttonProps
}) {
  return (
    <button
      type="button"
      className={`cursor-pointer rounded-md border px-4 py-3 font-medium disabled:cursor-default ${KINDS[kind]} ${className}`}
      {...buttonProps}
    />
  )
}
