import Button, { ButtonLink } from './Button.jsx'

// What the forms for all records share: the title, the message for the whole form, "Save" and
// "Cancel". The children are the fields, and "saving" is what the hook useSave returns.
// "Cancel" opens the page "cancelTo". A form inside a page has "onCancel" instead, or no "Cancel",
// and it can leave out the title. "busyWord" is on the button while the form is being saved.
export default function RecordForm({
  title,
  saving,
  saveWord = 'Save',
  busyWord = 'Saving…',
  cancelTo,
  onCancel,
  children,
}) {
  const { form, errors, isSaving, handleSubmit } = saving

  // noValidate: errors show in the page, in English. The browser must not fill in the user's
  // own name and email, so autoComplete is off.
  return (
    <form ref={form} noValidate autoComplete="off" onSubmit={handleSubmit}>
      {title && <h2 className="text-title">{title}</h2>}

      {children}

      {errors.form && (
        <p role="alert" className="mt-4 text-danger">
          {errors.form}
        </p>
      )}
      <div className="mt-6 flex flex-col gap-3 sm:flex-row">
        <Button type="submit" className="" disabled={isSaving}>
          {isSaving ? busyWord : saveWord}
        </Button>
        {cancelTo && (
          <ButtonLink kind="secondary" to={cancelTo} replace>
            Cancel
          </ButtonLink>
        )}
        {onCancel && (
          <Button kind="secondary" className="" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  )
}
