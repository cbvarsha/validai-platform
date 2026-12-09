import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { RoleProvider } from './lib/role'
import Layout from './components/Layout'
import DashboardPage from './pages/DashboardPage'
import ProjectsPage from './pages/ProjectsPage'
import RequirementsPage from './pages/RequirementsPage'
import RisksPage from './pages/RisksPage'
import TestCasesPage from './pages/TestCasesPage'
import RTMPage from './pages/RTMPage'
import QAPage from './pages/QAPage'
import KnowledgePage from './pages/KnowledgePage'

export default function App() {
  return (
    <RoleProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/projects" element={<ProjectsPage />} />
            <Route path="/requirements" element={<RequirementsPage />} />
            <Route path="/risks" element={<RisksPage />} />
            <Route path="/tests" element={<TestCasesPage />} />
            <Route path="/rtm" element={<RTMPage />} />
            <Route path="/qa" element={<QAPage />} />
            <Route path="/knowledge" element={<KnowledgePage />} />
            <Route path="*" element={<DashboardPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </RoleProvider>
  )
}
