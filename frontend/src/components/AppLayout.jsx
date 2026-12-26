import { NavLink } from 'react-router'

import { logOut, useAuth } from '../stores/auth.js'
import Button from './Button.jsx'
import { ClientsIcon, HomeIcon, RequestsIcon, TagsIcon } from './Icons.jsx'

// A link stays active on the pages under its address, such as /clients/7. Home has none.
const LINKS = [
  { to: '/', word: 'Home', Icon: HomeIcon },
  { to: '/requests', word: 'Requests', Icon: RequestsIcon },
  { to: '/clients', word: 'Clients', Icon: ClientsIcon },
  { to: '/tags', word: 'Tags', Icon: TagsIcon },
]

// The frame for logged-in users. It has no card, because each page has its own cards.
export default function AppLayout({ children }) {
  const user = useAuth((state) => state.user) // null while the user is loading

  return (
    <>
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-2">
          <h1 className="text-xl font-bold">Dogovor</h1>
          <Menu />
          <p className="hidden min-w-0 flex-1 truncate text-right text-slate-600 md:block">
            {user?.name}
          </p>
          <Button kind="secondary" className="shrink-0" onClick={logOut}>
            Log out
          </Button>
        </div>
      </header>

      {/* On a phone, the space at the bottom is for the menu. */}
      <main className="mx-auto max-w-5xl px-4 pt-6 pb-24 md:pb-8">{children}</main>
    </>
  )
}

// One menu: a bar at the bottom of a phone, and a part of the top bar on a desktop.
function Menu() {
  return (
    <nav
      aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-10 border-t border-slate-200 bg-white md:static md:border-t-0"
    >
      <ul className="flex md:gap-2">
        {LINKS.map(({ to, word, Icon }) => (
          <li key={to} className="flex-1">
            <NavLink to={to} className={linkStyle}>
              <Icon />
              {word}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}

// The focus outline is inside the link, because the edge of a phone screen would cut it off.
function linkStyle({ isActive }) {
  const place =
    'flex h-16 flex-col items-center justify-center gap-1 text-sm -outline-offset-2 md:h-11 md:flex-row md:gap-2 md:px-3 md:text-base'
  const look = isActive ? 'font-semibold text-accent' : 'text-slate-600 hover:text-slate-900'
  return `${place} ${look}`
}
