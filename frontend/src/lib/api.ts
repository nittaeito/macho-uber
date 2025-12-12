const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
    this.name = 'ApiError'
  }
}

async function getAuthHeaders(): Promise<HeadersInit> {
  // クライアントサイドでのみlocalStorageにアクセス
  if (typeof window !== 'undefined') {
    const authStorage = localStorage.getItem('auth-storage')
    if (authStorage) {
      const { state } = JSON.parse(authStorage)
      if (state?.token) {
        return {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${state.token}`,
        }
      }
    }
  }
  return {
    'Content-Type': 'application/json',
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'An error occurred' }))
    throw new ApiError(response.status, error.detail || 'An error occurred')
  }
  return response.json()
}

export const api = {
  async get<T>(endpoint: string): Promise<T> {
    const headers = await getAuthHeaders()
    const response = await fetch(`${API_BASE_URL}${endpoint}`, { headers })
    return handleResponse<T>(response)
  },

  async post<T>(endpoint: string, data?: unknown): Promise<T> {
    const headers = await getAuthHeaders()
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      headers,
      body: data ? JSON.stringify(data) : undefined,
    })
    return handleResponse<T>(response)
  },

  async postForm<T>(endpoint: string, data: FormData): Promise<T> {
    const authStorage = typeof window !== 'undefined' ? localStorage.getItem('auth-storage') : null
    const headers: HeadersInit = {}
    
    if (authStorage) {
      const { state } = JSON.parse(authStorage)
      if (state?.token) {
        headers['Authorization'] = `Bearer ${state.token}`
      }
    }
    
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      headers,
      body: data,
    })
    return handleResponse<T>(response)
  },

  async put<T>(endpoint: string, data: unknown): Promise<T> {
    const headers = await getAuthHeaders()
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'PUT',
      headers,
      body: JSON.stringify(data),
    })
    return handleResponse<T>(response)
  },

  async delete<T = void>(endpoint: string): Promise<T> {
    const headers = await getAuthHeaders()
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'DELETE',
      headers,
    })
    return handleResponse<T>(response)
  },
}

// Auth API
export const authApi = {
  async login(email: string, password: string) {
    const formData = new URLSearchParams()
    formData.append('username', email)
    formData.append('password', password)
    
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: formData,
    })
    
    return handleResponse<{ access_token: string; token_type: string }>(response)
  },

  async getMe() {
    return api.get<User>('/auth/me')
  },
}

// Types
export interface User {
  id: string
  email: string
  full_name: string
  employee_number?: string
  role: 'employee' | 'admin' | 'accounting'
  company_id: string
  department_id?: string
  is_active: boolean
  created_at: string
  subsidy_remaining: number
  subsidy_used: number
  subsidy_total: number
}

export interface Vendor {
  id: string
  name: string
  description?: string
  image_url?: string
  phone?: string
  business_hours?: Record<string, string>
  min_order_amount: number
  delivery_fee: number
  rating: number
  is_active: boolean
  created_at: string
}

export interface BentoMenu {
  id: string
  vendor_id: string
  name: string
  description?: string
  image_url?: string
  price: number
  category?: string
  allergens: string[]
  calories?: number
  available_days: number[]
  is_available: boolean
  created_at: string
  vendor?: Vendor
  is_favorite?: boolean
}

export interface OrderItem {
  id: string
  bento_menu_id: string
  quantity: number
  unit_price: number
  subtotal: number
  bento_menu?: BentoMenu
}

export interface Order {
  id: string
  employee_id: string
  company_id: string
  vendor_id: string
  order_number: string
  delivery_date: string
  delivery_time: string
  delivery_address: string
  total_amount: number
  subsidy_used: number
  self_payment: number
  status: 'pending' | 'confirmed' | 'preparing' | 'delivered' | 'cancelled'
  notes?: string
  created_at: string
  items: OrderItem[]
  vendor?: Vendor
}

export interface SubsidyCalculation {
  total_amount: number
  subsidy_available: number
  subsidy_to_use: number
  self_payment: number
  remaining_after: number
}

// Bento API
export const bentoApi = {
  async getMenus(params?: {
    category?: string
    vendor_id?: string
    min_price?: number
    max_price?: number
    search?: string
  }) {
    const searchParams = new URLSearchParams()
    if (params?.category) searchParams.append('category', params.category)
    if (params?.vendor_id) searchParams.append('vendor_id', params.vendor_id)
    if (params?.min_price) searchParams.append('min_price', params.min_price.toString())
    if (params?.max_price) searchParams.append('max_price', params.max_price.toString())
    if (params?.search) searchParams.append('search', params.search)
    
    const query = searchParams.toString()
    return api.get<BentoMenu[]>(`/bento/menus${query ? `?${query}` : ''}`)
  },

  async getMenu(id: string) {
    return api.get<BentoMenu>(`/bento/menus/${id}`)
  },

  async getVendors() {
    return api.get<Vendor[]>('/bento/vendors')
  },

  async getVendor(id: string) {
    return api.get<Vendor>(`/bento/vendors/${id}`)
  },

  async getCategories() {
    return api.get<string[]>('/bento/categories')
  },
}

// Order API
export const orderApi = {
  async create(data: {
    vendor_id: string
    delivery_date: string
    delivery_time: string
    delivery_address: string
    notes?: string
    items: { bento_menu_id: string; quantity: number }[]
  }) {
    return api.post<Order>('/orders/', data)
  },

  async getMyOrders(params?: { status?: string; from_date?: string; to_date?: string }) {
    const searchParams = new URLSearchParams()
    if (params?.status) searchParams.append('status', params.status)
    if (params?.from_date) searchParams.append('from_date', params.from_date)
    if (params?.to_date) searchParams.append('to_date', params.to_date)
    
    const query = searchParams.toString()
    return api.get<Order[]>(`/orders/${query ? `?${query}` : ''}`)
  },

  async getOrder(id: string) {
    return api.get<Order>(`/orders/${id}`)
  },

  async cancel(id: string) {
    return api.post<Order>(`/orders/${id}/cancel`)
  },

  async calculatePayment(totalAmount: number) {
    return api.get<SubsidyCalculation>(`/orders/calculate?total_amount=${totalAmount}`)
  },
}

// Favorite API
export const favoriteApi = {
  async getMyFavorites() {
    return api.get<{ bento_menu: BentoMenu }[]>('/favorites/')
  },

  async toggle(menuId: string) {
    return api.post<{ is_favorite: boolean }>(`/favorites/toggle/${menuId}`)
  },
}

// Admin API
export const adminApi = {
  async getDashboard() {
    return api.get<{
      total_orders_this_month: number
      total_subsidy_used: number
      total_self_payment: number
      popular_menus: { name: string; count: number }[]
      order_by_department: { name: string; count: number }[]
    }>('/admin/dashboard')
  },

  async getOrders(params?: {
    status?: string
    from_date?: string
    to_date?: string
    employee_id?: string
  }) {
    const searchParams = new URLSearchParams()
    if (params?.status) searchParams.append('status', params.status)
    if (params?.from_date) searchParams.append('from_date', params.from_date)
    if (params?.to_date) searchParams.append('to_date', params.to_date)
    if (params?.employee_id) searchParams.append('employee_id', params.employee_id)
    
    const query = searchParams.toString()
    return api.get<Order[]>(`/admin/orders${query ? `?${query}` : ''}`)
  },

  async updateOrderStatus(orderId: string, status: string) {
    return api.put<Order>(`/admin/orders/${orderId}/status`, { status })
  },

  async getEmployees() {
    return api.get<User[]>('/admin/employees')
  },

  async getDepartments() {
    return api.get<{ id: string; name: string; company_id: string }[]>('/admin/departments')
  },

  async getMonthlyReport(year: number, month: number) {
    return api.get<{
      year_month: string
      summary: {
        total_orders: number
        total_amount: number
        total_subsidy: number
        total_self_payment: number
      }
      by_employee: {
        name: string
        order_count: number
        total: number
        subsidy: number
        self_payment: number
      }[]
    }>(`/admin/reports/monthly?year=${year}&month=${month}`)
  },
}

