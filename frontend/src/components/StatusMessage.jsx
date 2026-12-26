// A screen reader announces the new text when the state changes.
export default function StatusMessage({ title, text, dot }) {
  return (
    <div role="status">
      <h2 className="flex items-center gap-3 text-section">
        <span className={`size-3 shrink-0 rounded-full ${dot}`} aria-hidden="true" />
        {title}
      </h2>
      <p className="mt-2 text-quiet">{text}</p>
    </div>
  )
}
