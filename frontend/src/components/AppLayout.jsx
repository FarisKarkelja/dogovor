import { NavLink } from 'react-router'

import { logOut, useAuth } from '../stores/auth.js'
import Button from './Button.jsx'
import { AskIcon, ClientsIcon, HomeIcon, RequestsIcon, TagsIcon } from './Icons.jsx'

// A link stays active on the pages under its address, such as /clients/7. Home has none.
const LINKS = [
  { to: '/', word: 'Home', Icon: HomeIcon },
  { to: '/requests', word: 'Requests', Icon: RequestsIcon },
  { to: '/clients', word: 'Clients', Icon: ClientsIcon },
  { to: '/tags', word: 'Tags', Icon: TagsIcon },
  { to: '/ask', word: 'Ask', Icon: AskIcon },
]

// The frame for logged-in users. It has no card, because each page has its own cards.
export default function AppLayout({ children }) {
  const user = useAuth((state) => state.user) // null while the user is loading

  return (
    <>
      <header>
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 pt-4">
          <h1 className="text-section font-bold text-main">dogovor</h1>
          <Menu />
          {/* Next to the menu, a small desktop or a tablet has no space for the name. */}
          <p className="hidden min-w-0 flex-1 truncate text-right text-quiet lg:block">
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

// One menu: a bar at the bottom of a phone, and a white box in the top bar on a desktop.
function Menu() {
  return (
    <nav
      aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-white md:static md:rounded-2xl md:border-t-0 md:p-1"
    >
      <ul className="flex md:gap-1">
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

// On a phone, the focus outline is inside the link, because the edge of the screen would cut it
// off. The active link has a yellow icon there, and is dark green on a desktop.
function linkStyle({ isActive }) {
  const place =
    'flex h-16 flex-col items-center justify-center gap-1 text-sm max-md:-outline-offset-2 md:h-11 md:flex-row md:gap-2 md:rounded-xl md:px-3 md:text-base'
  const look = isActive
    ? 'font-semibold max-md:[&_svg]:fill-yellow md:bg-main md:text-white'
    : 'text-quiet hover:text-ink'
  return `${place} ${look}`
}
