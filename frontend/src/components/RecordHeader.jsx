import { ButtonLink } from './Button.jsx'
import Card from './Card.jsx'

// The dark green card at the top of the page of a client, project or request. "path" is its
// PathLine, which a client does not have. The children are the details of the record.
export default function RecordHeader({ path, title, editTo, children }) {
  return (
    <Card tone="main">
      {path}
      {/* On a very small phone, "Edit" is below the title, so that the title has space. */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <h2 className="flex-1 basis-52 text-title wrap-anywhere">{title}</h2>
        <ButtonLink kind="secondary" to={editTo} className="shrink-0">
          Edit
        </ButtonLink>
      </div>
      {children}
    </Card>
  )
}
