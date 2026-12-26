import useSave from '../hooks/useSave.js'
import Button, { ButtonLink } from './Button.jsx'
import Field from './Field.jsx'

const MESSAGES = {
  name: 'Enter a name. It can have at most 200 characters.',
  company: 'Enter at most 200 characters, or leave this field empty.',
  email: 'Enter a valid email address, or leave this field empty.',
  phone: 'Enter at most 50 characters, or leave this field empty.',
}

// The form for a new client and for changes. "client" has the values to start with.
// "save" gets the new values and returns the saved client, whose page then opens.
export default function ClientForm({ title, client, save, cancelTo }) {
  const { form, errors, isSaving, handleSubmit } = useSave(MESSAGES, async (values) => {
    const { id } = await save(values)
    return `/clients/${id}`
  })

  // noValidate: errors show in the page, in English. The browser must not fill in the user's
  // own name and email, so autoComplete is off.
  return (
    <form ref={form} noValidate autoComplete="off" onSubmit={handleSubmit}>
      <h2 className="text-lg font-semibold">{title}</h2>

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

      {errors.form && (
        <p role="alert" className="mt-4 text-red-700">
          {errors.form}
        </p>
      )}
      <div className="mt-6 flex flex-col gap-3 sm:flex-row">
        <Button type="submit" className="" disabled={isSaving}>
          {isSaving ? 'Saving…' : 'Save'}
        </Button>
        <ButtonLink kind="secondary" to={cancelTo} replace>
          Cancel
        </ButtonLink>
      </div>
    </form>
  )
}
