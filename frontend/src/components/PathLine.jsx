import { Link } from 'react-router'

// The line at the top of each page under a client. It leads back to the pages above this one:
// the client, and the project if there is one.
export default function PathLine({ client, project }) {
  return (
    <nav aria-label="Path" className="mb-2">
      <PathLink to={`/clients/${client.id}`}>{client.name}</PathLink>
      {project && (
        <>
          <span aria-hidden="true"> &gt; </span>
          <PathLink to={`/projects/${project.id}`}>{project.name}</PathLink>
        </>
      )}
    </nav>
  )
}

function PathLink({ to, children }) {
  return (
    <Link to={to} className="inline-block py-2 wrap-anywhere text-accent underline">
      {children}
    </Link>
  )
}
