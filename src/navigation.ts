import {
  BarChart3,
  Bot,
  Compass,
  LayoutDashboard,
  Mail,
  Settings,
  Sparkles,
  Users,
} from 'lucide-react'

export const navigation = [
  { label: 'Overview', icon: LayoutDashboard, id: 'overview' },
  { label: 'Buyer Discovery', icon: Compass, id: 'discovery' },
  { label: 'Lead Management', icon: Users, id: 'leads' },
  { label: 'AI Classification', icon: Bot, id: 'classification' },
  { label: 'Email Campaigns', icon: Mail, id: 'campaigns' },
  { label: 'Email History', icon: BarChart3, id: 'history' },
  { label: 'Analytics & Reports', icon: Sparkles, id: 'analytics' },
  { label: 'Settings', icon: Settings, id: 'settings' },
] as const

export type PageId = (typeof navigation)[number]['id']
