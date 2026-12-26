import { useEffect, useState } from 'react'

// Loads what a page needs. Returns the data, or an error, or neither while loading.
// "load" gets the id from the address. It must be defined outside the component, because a new
// function would load again.
export default function useLoad(load, id) {
  const [attempt, setAttempt] = useState(1)
  const [answer, setAnswer] = useState(null)

  useEffect(() => {
    let isCurrent = true // an answer for an older address or attempt is ignored

    load(id)
      .then((data) => ({ data }))
      .catch((error) => ({ error }))
      .then((result) => {
        if (isCurrent) setAnswer({ ...result, id, attempt })
      })

    return () => {
      isCurrent = false
    }
  }, [load, id, attempt])

  function tryAgain() {
    setAttempt(attempt + 1)
  }

  // The last answer can belong to the record that was open before, which must not show here.
  const isMine = answer?.id === id && answer?.attempt === attempt
  return { data: isMine ? answer.data : null, error: isMine ? answer.error : null, tryAgain }
}
