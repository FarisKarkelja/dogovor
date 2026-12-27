import { Link } from 'react-router'

import { ButtonLink } from './Button.jsx'
import Card from './Card.jsx'

// The lines between the records, for each tone of the card.
const LINES = { white: 'divide-line', note: 'divide-yellow' }

// A list with its title and a button to add a record. An empty list says so, with the same button.
// The children are one <li> for each record, such as a RecordLink, made with map().
// A list where nothing can be added has no "addTo". A page with its own title leaves out "title".
// "isPage" is for a list that is the whole page, so its title is the title of the page.
export default function RecordList({
  title,
  isPage = false,
  tone = 'white',
  emptyTitle,
  emptyText,
  addWord,
  addTo,
  children,
}) {
  if (children.length === 0) {
    return (
      <Card tone={tone}>
        <h2 className="text-section wrap-anywhere">{emptyTitle}</h2>
        <p className="mt-2 text-quiet">{emptyText}</p>
        {addTo && (
          <ButtonLink to={addTo} className="mt-4 w-full sm:w-auto">
            {addWord}
          </ButtonLink>
        )}
      </Card>
    )
  }

  return (
    <>
      {title && (
        <div className="mb-4 flex items-center justify-between gap-4">
          <h2 className={isPage ? 'text-title' : 'text-section'}>{title}</h2>
          {addTo && <ButtonLink to={addTo}>{addWord}</ButtonLink>}
        </div>
      )}
      <Card tone={tone}>
        <ul className={`-my-3 divide-y ${LINES[tone]}`}>{children}</ul>
      </Card>
    </>
  )
}

// One record in the list. "detail" is a second line, which can be missing.
// On a dark green card, each record is a lighter green row.
export function RecordLink({ to, name, detail }) {
  return (
    <li>
      <Link
        to={to}
        className="group block rounded-xl py-3 wrap-anywhere in-data-dark:bg-main-light in-data-dark:px-4"
      >
        <span className="font-bold group-hover:underline group-focus-visible:underline">{name}</span>
        {detail && (
          <span className="block text-quiet in-data-dark:text-quiet-on-dark">{detail}</span>
        )}
      </Link>
    </li>
  )
}
