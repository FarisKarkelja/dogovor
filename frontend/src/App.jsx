import { Navigate, Outlet, Route, Routes } from 'react-router'

import Layout from './components/Layout.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import StatusPage from './pages/StatusPage.jsx'
import { useAuth } from './stores/auth.js'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/status" element={<StatusPage />} />
        <Route element={<LoggedOutOnly />}>
          <Route path="/login" element={<LoginPage />} />
        </Route>
        <Route element={<RequireLogin />}>
          <Route path="/" element={<HomePage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

function LoggedOutOnly() {
  const token = useAuth((state) => state.token)
  return token ? <Navigate to="/" replace /> : <Outlet />
}
