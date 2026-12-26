// The words for the values of a request in the API, in the order that the user sees.
// Overdue is not a status. The API calculates it.

export const STATUSES = { open: 'Open', in_progress: 'In progress', done: 'Done' }

export const PRIORITIES = { low: 'Low', medium: 'Medium', high: 'High' }

// What the list of all requests can show, as in the address /requests?show=overdue.
export const FILTERS = { overdue: 'Overdue', ...STATUSES }
