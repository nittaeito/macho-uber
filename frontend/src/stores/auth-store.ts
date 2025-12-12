import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { User } from '@/lib/api'

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (token: string, user: User) => void
  logout: () => void
  setUser: (user: User) => void
  setLoading: (loading: boolean) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: true,
      login: (token, user) => set({ 
        token, 
        user, 
        isAuthenticated: true,
        isLoading: false 
      }),
      logout: () => set({ 
        token: null, 
        user: null, 
        isAuthenticated: false,
        isLoading: false 
      }),
      setUser: (user) => set({ user }),
      setLoading: (isLoading) => set({ isLoading }),
    }),
    { 
      name: 'auth-storage',
      onRehydrateStorage: () => (state) => {
        state?.setLoading(false)
      }
    }
  )
)

