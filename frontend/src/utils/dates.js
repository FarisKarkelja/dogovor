const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')

// Shows a date from the API, such as "2027-01-12", as "12 Jan 2027". It uses only the text and
// no Date object, because that has a time zone, which could move the date by a day.
export function showDate(date) {
  const [year, month, day] = date.split('-')
  return `${Number(day)} ${MONTHS[month - 1]} ${year}`
}
