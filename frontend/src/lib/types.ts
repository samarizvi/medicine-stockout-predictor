export type Role = "facility_manager" | "central_admin";

export interface Session {
  role: Role;
  user_name: string;
  facility_id: number | null;
  facility_name: string | null;
  is_demo_account: boolean;
}

export interface Metric {
  label: string;
  value: number | string;
  detail: string;
  tone: "neutral" | "positive" | "coral";
}

export interface Medicine {
  id: number;
  generic_name: string;
  strength: string;
  dosage_form: string;
  unit: string;
  reorder_level: number;
  critical_level: number;
  total_quantity: number;
  usable_quantity: number;
  trust_status: string;
}

export interface Batch {
  id: number;
  batch_number: string;
  medicine_id: number;
  facility_id: number;
  available_quantity: number;
  manufacturing_date: string;
  expiry_date: string;
  receipt_date: string;
  last_verified_at: string;
  medicine_name: string | null;
  facility_name: string | null;
  is_expired: boolean;
  days_to_expiry: number;
}

export interface Transaction {
  id: number;
  facility_id: number;
  medicine_id: number;
  batch_id: number | null;
  transaction_type: string;
  quantity: number;
  reason: string;
  reference_code: string | null;
  recorded_by: string;
  occurred_at: string;
  medicine_name: string;
  facility_name: string;
}

export interface Facility {
  id: number;
  name: string;
  facility_type: string;
  district: string;
  contact_name?: string;
  is_active?: boolean;
}

export interface QualityFinding {
  id: number;
  facility_id: number;
  medicine_id: number | null;
  check_type: string;
  status: "Verified" | "Needs verification" | "Unreliable";
  message: string;
  checked_at: string;
  facility_name: string;
  medicine_name: string | null;
}

export interface Transfer {
  id: number;
  request_number: string;
  source_facility_id: number;
  destination_facility_id: number;
  source_name: string;
  destination_name: string;
  medicine_name: string;
  quantity: number;
  status: string;
  rationale: string;
  created_at: string;
}

export interface FacilityDashboard {
  facility: { id: number; name: string; district: string; type: string };
  metrics: Metric[];
  inventory: Medicine[];
  expiring: Batch[];
  low_stock: Medicine[];
  recent_transactions: Transaction[];
  quality_summary: { verified: number; needs_verification: number; unreliable: number };
}

export interface AdminDashboard {
  metrics: Metric[];
  facilities: Facility[];
  attention: { id: number; name: string; district: string; reason: string }[];
  availability: { medicine: string; values: { facility: string; quantity: number }[] }[];
  transfers: Transfer[];
  purchase_orders: { order_number: string; status: string; expected_date: string; quantity: number; medicine_name: string }[];
  quality_summary: { verified: number; needs_verification: number; unreliable: number };
}
