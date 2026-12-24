// A screen reader announces the new text when the state changes.
export default function StatusMessage({ title, text, dot }) {
  return (
    <div role="status">
      <h2 className="flex items-center gap-3 text-lg font-semibold">
        <span className={`size-3 shrink-0 rounded-full ${dot}`} aria-hidden="true" />
        {title}
      </h2>
      <p className="mt-2 text-slate-600">{text}</p>
    </div>
  )
}
