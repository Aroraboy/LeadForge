export type LeadStatus =
  | "new"
  | "analyzing"
  | "qualified"
  | "disqualified"
  | "email_sent"
  | "replied"
  | "converted";

export type EmailStatus =
  | "pending"
  | "sent"
  | "failed"
  | "opened"
  | "replied"
  | "bounced";

export interface Lead {
  id: string;
  business_name: string;
  website?: string;
  phone?: string;
  address?: string;
  city?: string;
  country?: string;
  business_type?: string;
  rating?: number;
  review_count?: number;
  source?: string;
  email?: string;
  email_confidence: number;
  has_website: boolean;
  website_score?: number;
  lead_score?: number;
  analysis_notes?: {
    issues: string[];
    opportunities: string[];
    summary?: string;
    has_booking_system?: boolean;
    is_mobile_friendly?: boolean;
    has_modern_design?: boolean;
  };
  status: LeadStatus;
  created_at: string;
  updated_at?: string;
}

export interface LeadListResponse {
  leads: Lead[];
  total: number;
  page: number;
  page_size: number;
}

export interface SearchJob {
  id: string;
  city: string;
  country: string;
  business_type: string;
  status: "pending" | "running" | "completed" | "failed";
  leads_found: number;
  leads_qualified: number;
  error_message?: string;
  created_at: string;
  completed_at?: string;
}

export interface Campaign {
  id: string;
  name: string;
  subject_template: string;
  body_template: string;
  sender_name?: string;
  sender_email?: string;
  daily_limit: number;
  total_sent: number;
  total_opened: number;
  total_replied: number;
  is_active: boolean;
  created_at: string;
}

export interface EmailLog {
  id: string;
  lead_id: string;
  to_email: string;
  subject?: string;
  status: EmailStatus;
  sent_at?: string;
  created_at: string;
}

export interface DashboardStats {
  total_leads: number;
  qualified_leads: number;
  emails_sent: number;
  emails_replied: number;
  avg_lead_score: number;
  conversion_rate: number;
  leads_by_status: Record<string, number>;
  leads_by_source: Record<string, number>;
  recent_activity: Array<{
    id: string;
    business_name: string;
    city?: string;
    lead_score?: number;
    status: string;
    created_at: string;
  }>;
}
