import { useParams } from 'react-router'

import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import NoteForm from '../components/NoteForm.jsx'
import PathLine from '../components/PathLine.jsx'
import useLoad from '../hooks/useLoad.js'
import { createNote, getProjectAndClient } from '../services/api.js'
import { today } from '../utils/dates.js'

export default function NewNotePage() {
  const { id } = useParams() // the id of the project
  const { data, error, tryAgain } = useLoad(getProjectAndClient, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  // The date is set here and not in the form. The form renders again after an error, and after
  // midnight that would change the date.
  const { project, client } = data
  return (
    <>
      <PathLine client={client} project={project} />
      <Card>
        <NoteForm
          title="Add note"
          note={{ agreed_on: today() }}
          save={(values) => createNote(project.id, values)}
          cancelTo={`/projects/${project.id}`}
        />
      </Card>
    </>
  )
}
