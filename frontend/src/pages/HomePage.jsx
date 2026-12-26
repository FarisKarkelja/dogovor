import Card from '../components/Card.jsx'
import { useAuth } from '../stores/auth.js'

export default function HomePage() {
  const user = useAuth((state) => state.user)

  return (
    <Card>
      <h2 className="text-lg font-semibold wrap-anywhere">Welcome, {user.name}</h2>
      <p className="mt-2 wrap-anywhere text-slate-600">{user.email}</p>
    </Card>
  )
}
