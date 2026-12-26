import { Outlet } from 'react-router'

import Card from './Card.jsx'

// The frame for the pages that need no login: one card in the middle of the screen.
export default function PublicLayout() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 px-4 py-8">
      <header>
        <h1 className="text-3xl font-bold">Dogovor</h1>
        <p className="mt-1 text-slate-600">A client log for freelance web developers</p>
      </header>

      <Card>
        <Outlet />
      </Card>
    </main>
  )
}
