import { useNavigate, useParams } from 'react-router'

import Card from '../components/Card.jsx'
import DeleteDialog from '../components/DeleteDialog.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import ProjectForm from '../components/ProjectForm.jsx'
import useLoad from '../hooks/useLoad.js'
import { deleteProject, getProjectAndClient, updateProject } from '../services/api.js'

export default function EditProjectPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data, error, tryAgain } = useLoad(getProjectAndClient, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  const { project, client } = data
  return (
    <>
      <PathLine client={client} project={project} />
      <Card>
        <ProjectForm
          title="Edit project"
          project={project}
          save={(values) => updateProject(project.id, values)}
          cancelTo={`/projects/${project.id}`}
        />
      </Card>
      <DeleteDialog
        title={`Delete the project ${project.name}?`}
        warning="All requests and notes of this project are deleted permanently too."
        remove={() => deleteProject(project.id)}
        onDeleted={() => navigate(`/clients/${client.id}`, { replace: true })}
      />
    </>
  )
}
