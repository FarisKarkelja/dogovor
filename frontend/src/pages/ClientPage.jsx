import { useParams } from 'react-router'

import LoadState from '../components/LoadState.jsx'
import RecordHeader from '../components/RecordHeader.jsx'
import RecordList, { RecordLink } from '../components/RecordList.jsx'
import useLoad from '../hooks/useLoad.js'
import { getClient, listProjects } from '../services/api.js'

export default function ClientPage() {
  const { id } = useParams()
  const { data, error, tryAgain } = useLoad(loadPage, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="client" />

  const { client, projects } = data
  return (
    <>
      <ClientCard client={client} />
      <div className="mt-6">
        <RecordList
          title="Projects"
          emptyTitle="No projects yet"
          emptyText="Add the first project for this client."
          addWord="Add project"
          addTo={`/clients/${client.id}/projects/new`}
        >
          {projects.map(({ id, name }) => (
            <RecordLink key={id} to={`/projects/${id}`} name={name} />
          ))}
        </RecordList>
      </div>
    </>
  )
}

// Both load at the same time. If one fails, the page shows that error.
async function loadPage(id) {
  const [client, projects] = await Promise.all([getClient(id), listProjects(id)])
  return { client, projects }
}

function ClientCard({ client }) {
  const { id, name, company, email, phone } = client
  return (
    <RecordHeader title={name} editTo={`/clients/${id}/edit`}>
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
    </RecordHeader>
  )
}

function Detail({ word, children }) {
  return (
    <div className="mt-4">
      <dt className="text-quiet-on-dark">{word}</dt>
      <dd>{children}</dd>
    </div>
  )
}

// Opens the mail or phone app of the device.
function ContactLink({ href, children }) {
  return (
    <a href={href} className="inline-block py-2 underline">
      {children}
    </a>
  )
}
