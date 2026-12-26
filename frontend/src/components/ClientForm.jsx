import useSave from '../hooks/useSave.js'
import Field from './Field.jsx'
import RecordForm from './RecordForm.jsx'

const MESSAGES = {
  name: 'Enter a name. It can have at most 200 characters.',
  company: 'Enter at most 200 characters, or leave this field empty.',
  email: 'Enter a valid email address, or leave this field empty.',
  phone: 'Enter at most 50 characters, or leave this field empty.',
}

// The form for a new client and for changes. "client" has the values to start with.
// "save" gets the new values and returns the saved client, whose page then opens.
export default function ClientForm({ title, client, save, cancelTo }) {
  const saving = useSave(MESSAGES, async (values) => {
    const { id } = await save(values)
    return `/clients/${id}`
  })
  const { errors } = saving

  return (
    <RecordForm title={title} saving={saving} cancelTo={cancelTo}>
      <Field label="Name" name="name" defaultValue={client?.name} error={errors.name} />
      <Field
        label="Company"
        name="company"
        optional
        defaultValue={client?.company}
        error={errors.company}
      />
      <Field
        label="Email"
        name="email"
        type="email"
        optional
        defaultValue={client?.email}
        error={errors.email}
      />
      <Field
        label="Phone"
        name="phone"
        type="tel"
        optional
        defaultValue={client?.phone}
        error={errors.phone}
      />
    </RecordForm>
  )
}
