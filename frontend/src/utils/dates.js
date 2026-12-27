const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')

// The "min" of every date field. A year before 1000 is half-typed: the browser reads "20" as the
// year 0020.
export const EARLIEST_DATE = '1000-01-01'

// Shows a date from the API, such as "2027-01-12", as "12 Jan 2027". It uses only the text and
// no Date object, because that has a time zone, which could move the date by a day.
export function showDate(date) {
  const [year, month, day] = date.split('-')
  return `${Number(day)} ${MONTHS[month - 1]} ${year}`
}

// Today on this device, written as in the API. toISOString() would give the UTC date, which can
// be a day earlier or later.
export function today() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}
