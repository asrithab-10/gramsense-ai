import React, { createContext, useContext, useState, useEffect } from 'react'

export type UserRole = 'farmer' | 'panchayat_member' | 'extension_officer' | 'admin'

interface User {
  id: string
  name: string
  phone_number: string
  email?: string
  role: UserRole
  village_id: string
}

interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (phoneNumber: string, password: string) => Promise<void>
  logout: () => void
  canAccessApprovalQueue: () => boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  // Check for existing session on mount
  useEffect(() => {
    const storedUser = localStorage.getItem('user')
    if (storedUser) {
      try {
        setUser(JSON.parse(storedUser))
      } catch (error) {
        console.error('Failed to parse stored user:', error)
        localStorage.removeItem('user')
      }
    }
    setIsLoading(false)
  }, [])

  const login = async (phoneNumber: string, password: string) => {
    // For now, implement a simple mock authentication
    // In production, this would call your backend API
    
    // Clean inputs
    const cleanPhone = phoneNumber.trim()
    const cleanPassword = password.trim()
    
    console.log('Login attempt:', { phone: cleanPhone, password: cleanPassword })
    
    // Mock users for testing
    const mockUsers: Record<string, User> = {
      '9876543210': {
        id: 'user_panchayat1',
        name: 'Ramesh Kumar',
        phone_number: '9876543210',
        email: 'ramesh@panchayat.gov.in',
        role: 'panchayat_member',
        village_id: 'vil_guntur'
      },
      '9876543211': {
        id: 'user_farmer1',
        name: 'Suresh Reddy',
        phone_number: '9876543211',
        email: 'suresh@farmer.com',
        role: 'farmer',
        village_id: 'vil_guntur'
      },
      '9876543212': {
        id: 'user_extension1',
        name: 'Dr. Lakshmi',
        phone_number: '9876543212',
        email: 'lakshmi@extension.gov.in',
        role: 'extension_officer',
        village_id: 'vil_guntur'
      }
    }

    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 500))

    const mockUser = mockUsers[cleanPhone]
    
    console.log('Found user:', mockUser)
    console.log('Password match:', cleanPassword === 'password123')
    
    if (!mockUser || cleanPassword !== 'password123') {
      throw new Error('Invalid phone number or password')
    }

    setUser(mockUser)
    localStorage.setItem('user', JSON.stringify(mockUser))
    console.log('Login successful!')
  }

  const logout = () => {
    setUser(null)
    localStorage.removeItem('user')
  }

  const canAccessApprovalQueue = () => {
    if (!user) return false
    return ['panchayat_member', 'extension_officer', 'admin'].includes(user.role)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        canAccessApprovalQueue
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
