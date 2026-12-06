export interface ApiKeyItem {
  id: number
  name: string
  key_prefix: string
  masked: string
  is_active: boolean
  expires_at: string | null
  allow_ips: string
  rate_limit: number
  remaining_calls: number | null
  total_calls: number
  total_tokens: number
  last_used_at: string | null
  created_at: string
}

export interface ApiKeyCreated extends ApiKeyItem {
  key: string
}

export interface ApiKeyPayload {
  name: string
  expires_at?: string | null
  allow_ips?: string
  rate_limit?: number
  remaining_calls?: number | null
}

export interface CallLog {
  id: number
  api_key_id: number | null
  endpoint: string
  model: string
  upstream: string
  status_code: number
  latency_ms: number
  stream: boolean
  input_tokens: number
  output_tokens: number
  cached_tokens: number
  cost_credits: number
  ip: string | null
  error: string | null
  created_at: string
}

export interface CallLogPage {
  items: CallLog[]
  total: number
  page: number
  page_size: number
}

export interface ModelUsage {
  model: string
  requests: number
  tokens: number
  cost_credits: number
}

export interface UsageSummary {
  days: number
  requests: number
  tokens: number
  cost_credits: number
  success_rate: number
  avg_latency_ms: number
  by_model: ModelUsage[]
}

export interface Plan {
  id: number
  name: string
  credits: number
  bonus_credits: number
  price_cents: number
  description: string | null
  badge: string | null
  sort_order: number
  enabled: boolean
}

export interface RechargeOrder {
  order_no: string
  credits: number
  amount_cents: number
  status: string
  created_at: string
}

export interface BillingSummary {
  credits: number
  today_cost: number
  month_cost: number
  total_recharged: number
}

export interface CardItem {
  id: number
  code: string
  credits: number
  status: string
  batch_no: string
  used_by_id: number | null
  used_by_name: string | null
  used_at: string | null
  remark: string
  created_at: string
}

export interface CardPage {
  items: CardItem[]
  total: number
  page: number
  page_size: number
  unused: number
}

export interface TicketReply {
  id: number
  user_id: number
  username: string | null
  content: string
  is_staff: boolean
  attachments: string[]
  created_at: string
}

export interface Ticket {
  id: number
  user_id: number
  username: string | null
  category: string
  title: string
  content: string
  status: string
  priority: string
  attachments: string[]
  resolved_at: string | null
  created_at: string
  updated_at: string
  replies: TicketReply[]
}

export interface TicketPage {
  items: Ticket[]
  total: number
  page: number
  page_size: number
}

export interface InviteInfo {
  code: string
  invited_count: number
  reward_credits: number
  /** 被邀请人充值后邀请人可得比例，0.1 表示 10% */
  rebate_ratio: number
  total_reward: number
  invitees: { username: string; created_at: string }[]
}

export interface BalanceRunway {
  balance: number
  window_days: number
  active_days: number
  avg_daily_cost: number
  runway_days: number | null
  exhaust_date: string | null
  level: 'empty' | 'idle' | 'critical' | 'watch' | 'safe'
  level_text: string
  advice: string
}

export interface AdminUsage {
  days: number
  requests: number
  tokens: number
  cost_credits: number
  success_rate: number
  avg_latency_ms: number
  top_users: { user_id: number; username: string; requests: number; cost_credits: number }[]
  recent_errors: CallLog[]
}
