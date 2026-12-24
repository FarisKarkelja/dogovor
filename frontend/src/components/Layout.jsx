import { Outlet } from 'react-router'

export default function Layout() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 px-4 py-8 text-slate-900">
      <header>
        <h1 className="text-3xl font-bold">Dogovor</h1>
        <p className="mt-1 text-slate-600">A client log for freelance web developers</p>
      </header>

      <section className="rounded-lg border border-slate-200 p-4 sm:p-6">
        <Outlet />
      </section>
    </main>
  )
}
