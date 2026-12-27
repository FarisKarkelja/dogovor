import { Link } from 'react-router'

// The line at the top of each page under a client. It leads back to the pages above this one:
// the client, and the project and the request if there are any.
export default function PathLine({ client, project, request }) {
  return (
    <nav aria-label="Path" className="mb-2 text-main in-data-dark:text-yellow">
      <PathLink to={`/clients/${client.id}`}>{client.name}</PathLink>
      {project && (
        <>
          <span aria-hidden="true"> &gt; </span>
          <PathLink to={`/projects/${project.id}`}>{project.name}</PathLink>
        </>
      )}
      {request && (
        <>
          <span aria-hidden="true"> &gt; </span>
          <PathLink to={`/requests/${request.id}`}>{request.title}</PathLink>
        </>
      )}
    </nav>
  )
}

function PathLink({ to, children }) {
  return (
    <Link to={to} className="inline-block py-2 wrap-anywhere underline">
      {children}
    </Link>
  )
}
