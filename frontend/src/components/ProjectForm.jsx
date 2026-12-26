import useSave from '../hooks/useSave.js'
import Field from './Field.jsx'
import RecordForm from './RecordForm.jsx'

const MESSAGES = {
  name: 'Enter a name. It can have at most 200 characters.',
  description: 'Enter at most 5,000 characters, or leave this field empty.',
}

// The form for a new project and for changes. "project" has the values to start with.
// "save" gets the new values and returns the saved project, whose page then opens.
export default function ProjectForm({ title, project, save, cancelTo }) {
  const saving = useSave(MESSAGES, async (values) => {
    const { id } = await save(values)
    return `/projects/${id}`
  })
  const { errors } = saving

  return (
    <RecordForm title={title} saving={saving} cancelTo={cancelTo}>
      <Field label="Name" name="name" defaultValue={project?.name} error={errors.name} />
      <Field
        label="Description"
        name="description"
        rows={8}
        optional
        defaultValue={project?.description}
        error={errors.description}
      />
    </RecordForm>
  )
}
