// Our own drawings. Each one stands next to its word, so a screen reader skips the icon.

export function HomeIcon() {
  return (
    <Icon>
      <path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z" />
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
