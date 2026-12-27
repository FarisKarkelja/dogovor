import { RecordLink } from './RecordList.jsx'
import RequestFacts from './RequestFacts.jsx'

// One request in a list. In the list of all requests, each one has its project and client, which
// then show too. There are only spans here, because all of this is inside a link.
export default function RequestLink({ request }) {
  const { id, title, project, client } = request
  return (
    <RecordLink
      to={`/requests/${id}`}
      name={title}
      detail={
        <>
          {project && (
            <span className="block">
              {client.name} <span aria-hidden="true">&gt;</span> {project.name}
            </span>
          )}
          <RequestFacts request={request} />
        </>
      }
    />
  )
}
