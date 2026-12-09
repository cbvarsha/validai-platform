import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { setRoleHeaders, type Role } from './api'

interface RoleContextValue {
  role: Role
  name: string
  setRole: (r: Role) => void
  setName: (n: string) => void
  canApprove: boolean
  projectId: string | null
  setProjectId: (id: string | null) => void
}

const RoleContext = createContext<RoleContextValue>({
  role: 'Author',
  name: 'Demo User',
  setRole: () => {},
  setName: () => {},
  canApprove: false,
  projectId: null,
  setProjectId: () => {},
})

export function RoleProvider({ children }: { children: ReactNode }) {
  const [role, setRoleState] = useState<Role>(
    (localStorage.getItem('validai-role') as Role) || 'Author',
  )
  const [name, setNameState] = useState<string>(localStorage.getItem('validai-name') || 'Demo User')
  const [projectId, setProjectIdState] = useState<string | null>(
    localStorage.getItem('validai-project-id') || null,
  )

  useEffect(() => {
    setRoleHeaders({ role, name })
  }, [role, name])

  const setRole = (r: Role) => {
    setRoleState(r)
    localStorage.setItem('validai-role', r)
  }
  const setName = (n: string) => {
    setNameState(n)
    localStorage.setItem('validai-name', n)
  }
  const setProjectId = (id: string | null) => {
    setProjectIdState(id)
    if (id) localStorage.setItem('validai-project-id', id)
    else localStorage.removeItem('validai-project-id')
  }

  return (
    <RoleContext.Provider
      value={{
        role,
        name,
        setRole,
        setName,
        canApprove: role === 'QA Reviewer' || role === 'Administrator',
        projectId,
        setProjectId,
      }}
    >
      {children}
    </RoleContext.Provider>
  )
}

export function useRole() {
  return useContext(RoleContext)
}
