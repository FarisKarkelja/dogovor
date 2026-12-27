import { useEffect, useState } from 'react'

// Loads what a page needs. Returns the data, or an error, or neither while loading.
// "load" gets the id from the address. It must be defined outside the component, because a new
// function would load again.
// A page that changes its own data calls "reload" after a change. The old data shows until the new
// data is here. If this fails, the page gets the old data together with the error.
export default function useLoad(load, id) {
  const [attempt, setAttempt] = useState(1)
  const [answer, setAnswer] = useState(null)

  useEffect(() => {
    let isCurrent = true // an answer for an older address or attempt is ignored
    let lastCall = 0 // and so is an answer to an older reload
    let lastData = null

    // Never throws, because the change before it is already saved.
    async function reload() {
      if (!isCurrent) return
      lastCall += 1
      const call = lastCall

      const result = await load(id)
        .then((data) => ({ data }))
        .catch((error) => ({ data: lastData, error }))
      if (!isCurrent || call !== lastCall) return

      lastData = result.data
      setAnswer({ ...result, id, attempt, reload })
    }

    reload()

    return () => {
      isCurrent = false
    }
  }, [load, id, attempt])

  function tryAgain() {
    setAttempt(attempt + 1)
  }

  // The last answer can belong to the record that was open before, which must not show here.
  const isMine = answer?.id === id && answer?.attempt === attempt
  const { data = null, error = null, reload } = isMine ? answer : {}
  return { data, error, tryAgain, reload }
}
