import { useNavigate, useParams } from 'react-router'

import Card from '../components/Card.jsx'
import DeleteDialog from '../components/DeleteDialog.jsx'
import LoadState from '../components/LoadState.jsx'
import NoteForm from '../components/NoteForm.jsx'
import PathLine from '../components/PathLine.jsx'
import useLoad from '../hooks/useLoad.js'
import { deleteNote, getNoteAndParents, updateNote } from '../services/api.js'
import { showDate } from '../utils/dates.js'

export default function EditNotePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data, error, tryAgain } = useLoad(getNoteAndParents, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="note" />

  // A note has no name, so the dialog names it by its saved date.
  const { note, project, client } = data
  return (
    <>
      <PathLine client={client} project={project} />
      <Card>
        <NoteForm
          title="Edit note"
          note={note}
          save={(values) => updateNote(note.id, values)}
          cancelTo={`/projects/${project.id}`}
        />
      </Card>
      <DeleteDialog
        title={`Delete the note from ${showDate(note.agreed_on)}?`}
        warning="It is deleted permanently."
        remove={() => deleteNote(note.id)}
        onDeleted={() => navigate(`/projects/${project.id}`, { replace: true })}
      />
    </>
  )
}
