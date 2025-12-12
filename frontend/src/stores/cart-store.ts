import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { BentoMenu } from '@/lib/api'

export interface CartItem {
  id: string
  menu: BentoMenu
  quantity: number
}

interface CartState {
  items: CartItem[]
  vendorId: string | null
  deliveryDate: string | null
  deliveryTime: string | null
  deliveryAddress: string
  notes: string
  addItem: (menu: BentoMenu, quantity?: number) => void
  removeItem: (menuId: string) => void
  updateQuantity: (menuId: string, quantity: number) => void
  clearCart: () => void
  setDeliveryInfo: (info: { date?: string; time?: string; address?: string; notes?: string }) => void
  getTotalAmount: () => number
  getItemCount: () => number
}

export const useCartStore = create<CartState>()(
  persist(
    (set, get) => ({
      items: [],
      vendorId: null,
      deliveryDate: null,
      deliveryTime: null,
      deliveryAddress: '',
      notes: '',

      addItem: (menu, quantity = 1) => {
        const { items, vendorId } = get()
        
        // 異なる店舗の商品は追加できない
        if (vendorId && vendorId !== menu.vendor_id) {
          // カートをクリアして新しい店舗の商品を追加
          set({
            items: [{ id: menu.id, menu, quantity }],
            vendorId: menu.vendor_id,
          })
          return
        }
        
        const existingItem = items.find(item => item.id === menu.id)
        
        if (existingItem) {
          set({
            items: items.map(item =>
              item.id === menu.id
                ? { ...item, quantity: item.quantity + quantity }
                : item
            ),
          })
        } else {
          set({
            items: [...items, { id: menu.id, menu, quantity }],
            vendorId: menu.vendor_id,
          })
        }
      },

      removeItem: (menuId) => {
        const { items } = get()
        const newItems = items.filter(item => item.id !== menuId)
        set({
          items: newItems,
          vendorId: newItems.length > 0 ? get().vendorId : null,
        })
      },

      updateQuantity: (menuId, quantity) => {
        if (quantity <= 0) {
          get().removeItem(menuId)
          return
        }
        
        set({
          items: get().items.map(item =>
            item.id === menuId ? { ...item, quantity } : item
          ),
        })
      },

      clearCart: () => set({
        items: [],
        vendorId: null,
        deliveryDate: null,
        deliveryTime: null,
        deliveryAddress: '',
        notes: '',
      }),

      setDeliveryInfo: (info) => set({
        ...(info.date !== undefined && { deliveryDate: info.date }),
        ...(info.time !== undefined && { deliveryTime: info.time }),
        ...(info.address !== undefined && { deliveryAddress: info.address }),
        ...(info.notes !== undefined && { notes: info.notes }),
      }),

      getTotalAmount: () => {
        return get().items.reduce(
          (total, item) => total + item.menu.price * item.quantity,
          0
        )
      },

      getItemCount: () => {
        return get().items.reduce((count, item) => count + item.quantity, 0)
      },
    }),
    { name: 'cart-storage' }
  )
)

