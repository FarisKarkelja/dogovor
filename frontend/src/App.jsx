import { Navigate, Outlet, Route, Routes } from 'react-router'

import PublicLayout from './components/PublicLayout.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import AskPage from './pages/AskPage.jsx'
import ClientPage from './pages/ClientPage.jsx'
import ClientsPage from './pages/ClientsPage.jsx'
import EditClientPage from './pages/EditClientPage.jsx'
import EditNotePage from './pages/EditNotePage.jsx'
import EditProjectPage from './pages/EditProjectPage.jsx'
import EditRequestPage from './pages/EditRequestPage.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NewClientPage from './pages/NewClientPage.jsx'
import NewNotePage from './pages/NewNotePage.jsx'
import NewProjectPage from './pages/NewProjectPage.jsx'
import NewRequestPage from './pages/NewRequestPage.jsx'
import ProjectPage from './pages/ProjectPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import RequestPage from './pages/RequestPage.jsx'
import RequestsPage from './pages/RequestsPage.jsx'
import StatusPage from './pages/StatusPage.jsx'
import TagsPage from './pages/TagsPage.jsx'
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
        <Route path="/clients/:id/projects/new" element={<NewProjectPage />} />
        <Route path="/projects/:id" element={<ProjectPage />} />
        <Route path="/projects/:id/edit" element={<EditProjectPage />} />
        <Route path="/projects/:id/requests/new" element={<NewRequestPage />} />
        <Route path="/projects/:id/notes/new" element={<NewNotePage />} />
        <Route path="/requests" element={<RequestsPage />} />
        <Route path="/requests/:id" element={<RequestPage />} />
        <Route path="/requests/:id/edit" element={<EditRequestPage />} />
        <Route path="/notes/:id/edit" element={<EditNotePage />} />
        <Route path="/tags" element={<TagsPage />} />
        <Route path="/ask" element={<AskPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function LoggedOutOnly() {
  const token = useAuth((state) => state.token)
  return token ? <Navigate to="/" replace /> : <Outlet />
}
