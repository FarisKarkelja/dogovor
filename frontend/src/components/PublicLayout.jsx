import { Outlet } from 'react-router'

import Card from './Card.jsx'

// The frame for the pages that need no login: a dark green part with the name, and one card.
// They are next to each other on a desktop, and below each other on a phone.
export default function PublicLayout() {
  return (
    <div className="flex min-h-dvh flex-col md:flex-row">
      <header className="rounded-b-3xl bg-main px-5 py-8 text-white md:flex md:w-2/5 md:flex-col md:justify-center md:rounded-l-none md:rounded-r-3xl md:px-12">
        <h1 className="text-title md:text-6xl">dogovor</h1>
        <p className="mt-2 text-quiet-on-dark md:mt-4 md:text-xl">
          A client log for freelance web developers
        </p>
      </header>

      <main className="flex flex-1 justify-center px-4 py-6 md:items-center">
        <div className="w-full max-w-md">
          <Card>
            <Outlet />
          </Card>
        </div>
      </main>
    </div>
  )
}
