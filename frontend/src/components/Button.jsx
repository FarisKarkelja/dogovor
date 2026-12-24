export default function Button(props) {
  return (
    <button
      type="button"
      className="mt-4 w-full cursor-pointer rounded-md bg-slate-900 px-4 py-3 font-medium text-white hover:bg-slate-700 disabled:cursor-default disabled:bg-slate-500 sm:w-auto"
      {...props}
    />
  )
}
