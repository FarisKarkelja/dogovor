import { useParams } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import useLoad from '../hooks/useLoad.js'
import { getProjectAndClient } from '../services/api.js'

export default function ProjectPage() {
  const { id } = useParams()
  const { data, error, tryAgain } = useLoad(getProjectAndClient, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  const { project, client } = data
  return (
    <>
      <PathLine client={client} />
      <Card>
        <div className="flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold wrap-anywhere">{project.name}</h2>
          <ButtonLink kind="secondary" to={`/projects/${project.id}/edit`} className="shrink-0">
            Edit
          </ButtonLink>
        </div>

        {/* An empty description is left out. pre-wrap keeps the line breaks of the text. */}
        {project.description && (
          <p className="mt-4 wrap-anywhere whitespace-pre-wrap">{project.description}</p>
        )}
      </Card>
    </>
  )
}
