// Our own drawings. Each one stands next to its word, so a screen reader skips the icon.

export function HomeIcon() {
  return (
    <Icon>
      <path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z" />
    </Icon>
  )
}

export function RequestsIcon() {
  return (
    <Icon>
      <path d="M5 4h14v16H5z" />
      <path d="M9 9h6M9 14h6" />
    </Icon>
  )
}

export function ClientsIcon() {
  return (
    <Icon>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 20c0-4 3-6 8-6s8 2 8 6z" />
    </Icon>
  )
}

export function TagsIcon() {
  return (
    <Icon>
      <path d="M4 4h8l9 9-8 8-9-9z" />
      <circle cx="8.5" cy="8.5" r="1" />
    </Icon>
  )
}

export function AskIcon() {
  return (
    <Icon>
      <path d="M4 4h16v13h-8l-4 4v-4H4z" />
      <path d="M8 9h8M8 13h5" />
    </Icon>
  )
}

function Icon({ children }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      strokeLinejoin="round"
      className="size-6 shrink-0 fill-none stroke-current stroke-2"
    >
      {children}
    </svg>
  )
}
