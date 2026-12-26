import Card from '../components/Card.jsx'
import ClientForm from '../components/ClientForm.jsx'
import { createClient } from '../services/api.js'

export default function NewClientPage() {
  return (
    <Card>
      <ClientForm title="Add client" save={createClient} cancelTo="/clients" />
    </Card>
  )
}
