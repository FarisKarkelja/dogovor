import { useParams } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import useLoad from '../hooks/useLoad.js'
import { getClient } from '../services/api.js'

export default function ClientPage() {
  const { id } = useParams()
  const { data: client, error, tryAgain } = useLoad(getClient, id)

  if (!client) return <LoadState error={error} tryAgain={tryAgain} record="client" />

  const { name, company, email, phone } = client
  return (
    <Card>
      <div className="flex items-start justify-between gap-4">
        <h2 className="text-lg font-semibold wrap-anywhere">{name}</h2>
        <ButtonLink kind="secondary" to={`/clients/${client.id}/edit`} className="shrink-0">
          Edit
        </ButtonLink>
      </div>

      {/* An empty field is left out. */}
      <dl className="wrap-anywhere">
        {company && <Detail word="Company">{company}</Detail>}
        {email && (
          <Detail word="Email">
            <ContactLink href={`mailto:${email}`}>{email}</ContactLink>
          </Detail>
        )}
        {phone && (
          <Detail word="Phone">
            <ContactLink href={`tel:${phone.replace(/\s/g, '')}`}>{phone}</ContactLink>
          </Detail>
        )}
      </dl>
    </Card>
  )
}

function Detail({ word, children }) {
  return (
    <div className="mt-4">
      <dt className="text-slate-600">{word}</dt>
      <dd>{children}</dd>
    </div>
  )
}

// Opens the mail or phone app of the device.
function ContactLink({ href, children }) {
  return (
    <a href={href} className="inline-block py-2 text-accent underline">
      {children}
    </a>
  )
}
