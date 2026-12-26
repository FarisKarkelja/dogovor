import { Link } from 'react-router'

const KINDS = {
  main: 'border-transparent bg-accent text-white hover:bg-accent-hover disabled:bg-slate-500',
  secondary: 'border-slate-500 bg-white hover:bg-slate-100 disabled:bg-white disabled:text-slate-500',
  delete: 'border-transparent bg-red-700 text-white hover:bg-red-800 disabled:bg-slate-500',
}

const SHAPE = 'rounded-md border py-3 font-medium'
const NORMAL = 'px-4'
const NARROW = 'px-2 text-sm sm:px-4 sm:text-base'

// className is only for the place and the width of the button, not for its look.
// A narrow button is smaller on a phone, so that a row of several buttons fits there.
export default function Button({
  kind = 'main',
  narrow = false,
  className = 'mt-4 w-full sm:w-auto',
  ...buttonProps
}) {
  const shape = `${SHAPE} ${narrow ? NARROW : NORMAL}`
  return (
    <button
      type="button"
      className={`cursor-pointer disabled:cursor-default ${shape} ${KINDS[kind]} ${className}`}
      {...buttonProps}
    />
  )
}

// A link that looks like a button, for opening a page.
export function ButtonLink({ kind = 'main', className = '', ...linkProps }) {
  return (
    <Link
      className={`inline-block text-center ${SHAPE} ${NORMAL} ${KINDS[kind]} ${className}`}
      {...linkProps}
    />
  )
}
