import { Link } from 'react-router'

const KINDS = {
  main: 'border-transparent bg-accent text-white hover:bg-accent-hover disabled:bg-slate-500',
  secondary: 'border-slate-500 bg-white hover:bg-slate-100 disabled:bg-white disabled:text-slate-500',
  delete: 'border-transparent bg-red-700 text-white hover:bg-red-800 disabled:bg-slate-500',
}

const SHAPE = 'rounded-md border px-4 py-3 font-medium'

// className is only for the place and the width of the button, not for its look.
export default function Button({
  kind = 'main',
  className = 'mt-4 w-full sm:w-auto',
  ...buttonProps
}) {
  return (
    <button
      type="button"
      className={`cursor-pointer disabled:cursor-default ${SHAPE} ${KINDS[kind]} ${className}`}
      {...buttonProps}
    />
  )
}

// A link that looks like a button, for opening a page.
export function ButtonLink({ kind = 'main', className = '', ...linkProps }) {
  return (
    <Link
      className={`inline-block text-center ${SHAPE} ${KINDS[kind]} ${className}`}
      {...linkProps}
    />
  )
}
