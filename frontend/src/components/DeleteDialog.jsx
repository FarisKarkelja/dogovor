import { useEffect, useId, useRef, useState } from 'react'

import Button from './Button.jsx'

// The "Delete" button of a page and the dialog that it opens. It must stand outside the form,
// so Enter in a field cannot open it.
// "title" names the record and "warning" says what else is deleted. "remove" calls the API, and
// "onDeleted" shows what comes next.
export default function DeleteDialog({ title, warning, remove, onDeleted }) {
  const id = useId()
  const dialog = useRef(null)
  const [error, setError] = useState(null)
  const [isDeleting, setIsDeleting] = useState(false)

  // Chrome closes a dialog when Esc is pressed twice, even while deleting. An error opens it again.
  // "Cancel" gets the focus, because "Delete" lost it when it was disabled.
  useEffect(() => {
    if (!error) return
    if (!dialog.current.open) dialog.current.showModal()
    dialog.current.querySelector('button').focus()
  }, [error])

  function open() {
    setError(null)
    dialog.current.showModal()
  }

  async function handleDelete() {
    setError(null)
    setIsDeleting(true)
    try {
      await remove()
    } catch (error) {
      // A 404 means that the record is already gone, which is what the user wants.
      if (error.status !== 404) {
        setError(error.message)
        setIsDeleting(false)
        return
      }
    }
    // The dialog is gone if the user opened another page meanwhile. That page then stays open.
    if (dialog.current) onDeleted()
  }

  // Closing the dialog cannot stop a delete, so Esc waits for the answer too.
  function handleEsc(event) {
    if (isDeleting) event.preventDefault()
  }

  // "Cancel" comes first, because the browser gives the focus to the first button.
  return (
    <>
      <Button kind="delete" className="mt-8 w-full sm:w-auto" onClick={open}>
        Delete
      </Button>

      <dialog
        ref={dialog}
        aria-labelledby={`${id}-title`}
        aria-describedby={`${id}-warning`}
        onCancel={handleEsc}
        className="m-auto w-[calc(100%-2rem)] max-w-md rounded-lg p-4 text-slate-900 backdrop:bg-slate-900/50 sm:p-6"
      >
        <h2 id={`${id}-title`} className="text-lg font-semibold wrap-anywhere">
          {title}
        </h2>
        <p id={`${id}-warning`} className="mt-2">
          {warning}
        </p>
        {error && (
          <p role="alert" className="mt-2 text-red-700">
            {error}
          </p>
        )}
        <div className="mt-6 flex justify-end gap-3">
          <Button
            kind="secondary"
            className=""
            disabled={isDeleting}
            onClick={() => dialog.current.close()}
          >
            Cancel
          </Button>
          <Button kind="delete" className="" disabled={isDeleting} onClick={handleDelete}>
            {isDeleting ? 'Deleting…' : 'Delete'}
          </Button>
        </div>
      </dialog>
    </>
  )
}
