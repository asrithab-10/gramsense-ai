import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Layout from './components/Layout'
import SignIn from './pages/SignIn'
import Dashboard from './pages/Dashboard'
import ScenarioCreate from './pages/ScenarioCreate'
import ScenarioResults from './pages/ScenarioResults'
import ScenarioComparison from './pages/ScenarioComparison'
import ApprovalQueue from './pages/ApprovalQueue'

function App() {
  return (
    <Router>
      <AuthProvider>
        <Routes>
          <Route path="/signin" element={<SignIn />} />
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <Layout>
                  <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/scenarios/create" element={<ScenarioCreate />} />
                    <Route path="/scenarios/:id/results" element={<ScenarioResults />} />
                    <Route path="/scenarios/compare" element={<ScenarioComparison />} />
                    <Route
                      path="/approval/queue"
                      element={
                        <ProtectedRoute requireApprovalAccess={true}>
                          <ApprovalQueue />
                        </ProtectedRoute>
                      }
                    />
                  </Routes>
                </Layout>
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </Router>
  )
}

export default App
