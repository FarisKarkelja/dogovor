import { Link } from 'react-router'

// The line at the top of each page under a client. It leads back to the client.
export default function PathLine({ client }) {
  return (
    <nav aria-label="Path" className="mb-2">
      <Link
        to={`/clients/${client.id}`}
        className="inline-block py-2 wrap-anywhere text-accent underline"
      >
        {client.name}
      </Link>
    </nav>
  )
}
