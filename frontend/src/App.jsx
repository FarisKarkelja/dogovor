import { Navigate, Outlet, Route, Routes } from 'react-router'

import PublicLayout from './components/PublicLayout.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import ClientPage from './pages/ClientPage.jsx'
import ClientsPage from './pages/ClientsPage.jsx'
import EditClientPage from './pages/EditClientPage.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NewClientPage from './pages/NewClientPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import StatusPage from './pages/StatusPage.jsx'
import { useAuth } from './stores/auth.js'

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/status" element={<StatusPage />} />
        <Route element={<LoggedOutOnly />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
      </Route>
      <Route element={<RequireLogin />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/clients" element={<ClientsPage />} />
        <Route path="/clients/new" element={<NewClientPage />} />
        <Route path="/clients/:id" element={<ClientPage />} />
        <Route path="/clients/:id/edit" element={<EditClientPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function LoggedOutOnly() {
  const token = useAuth((state) => state.token)
  return token ? <Navigate to="/" replace /> : <Outlet />
}
