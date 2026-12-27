import { Link } from 'react-router'

const TONES = {
  white: 'bg-white',
  yellow: 'bg-yellow',
  note: 'bg-note',
  main: 'bg-main text-white',
}

const SHAPE = 'rounded-3xl p-5 sm:p-6'

// A dark green card has "data-dark". What can stand on white and on dark green has a second colour
// for it, such as in-data-dark:text-yellow.
export default function Card({ tone = 'white', children }) {
  return (
    <section data-dark={tone === 'main' || undefined} className={`${SHAPE} ${TONES[tone]}`}>
      {children}
    </section>
  )
}

// A whole card that opens a page.
export function CardLink({ tone = 'white', ...linkProps }) {
  return <Link className={`group block ${SHAPE} ${TONES[tone]}`} {...linkProps} />
}
