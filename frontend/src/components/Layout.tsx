import { ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

interface LayoutProps {
  children: ReactNode
}

export default function Layout({ children }: LayoutProps) {
  const { user, isAuthenticated, logout, canAccessApprovalQueue } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/signin')
  }

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'panchayat_member':
        return 'bg-blue-100 text-blue-800'
      case 'extension_officer':
        return 'bg-purple-100 text-purple-800'
      case 'admin':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-green-100 text-green-800'
    }
  }

  const getRoleLabel = (role: string) => {
    switch (role) {
      case 'panchayat_member':
        return 'Panchayat Member'
      case 'extension_officer':
        return 'Extension Officer'
      case 'admin':
        return 'Admin'
      default:
        return 'Farmer'
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-4">
              <h1 className="text-2xl font-bold text-primary-700">
                🌾 GramSense AI
              </h1>
              <span className="text-sm text-gray-500">
                Village Agricultural Planning
              </span>
            </div>
            
            {isAuthenticated && (
              <div className="flex items-center space-x-6">
                <nav className="flex space-x-4">
                  <Link
                    to="/"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Dashboard
                  </Link>
                  <Link
                    to="/scenarios/create"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Create Scenario
                  </Link>
                  <Link
                    to="/scenarios/compare"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Compare
                  </Link>
                  {canAccessApprovalQueue() && (
                    <Link
                      to="/approval/queue"
                      className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                    >
                      Approval Queue
                    </Link>
                  )}
                </nav>

                <div className="flex items-center space-x-3 border-l pl-6">
                  <div className="text-right">
                    <p className="text-sm font-medium text-gray-900">{user?.name}</p>
                    <span className={`text-xs px-2 py-1 rounded-full ${getRoleBadgeColor(user?.role || '')}`}>
                      {getRoleLabel(user?.role || '')}
                    </span>
                  </div>
                  <button
                    onClick={handleLogout}
                    className="px-3 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 text-sm font-medium"
                  >
                    Logout
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-center text-sm text-gray-500">
            © 2024 GramSense AI - Empowering villages with data-driven agricultural decisions
          </p>
        </div>
      </footer>
    </div>
  )
}
