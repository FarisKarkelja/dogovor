import Button, { ButtonLink } from './Button.jsx'

// What the forms for all records share: the title, the message for the whole form, "Save" and
// "Cancel". The children are the fields, and "saving" is what the hook useSave returns.
export default function RecordForm({ title, saving, cancelTo, children }) {
  const { form, errors, isSaving, handleSubmit } = saving

  // noValidate: errors show in the page, in English. The browser must not fill in the user's
  // own name and email, so autoComplete is off.
  return (
    <form ref={form} noValidate autoComplete="off" onSubmit={handleSubmit}>
      <h2 className="text-lg font-semibold">{title}</h2>

      {children}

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
