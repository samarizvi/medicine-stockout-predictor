import type { AdminDashboard, Batch, Facility, FacilityDashboard, Medicine, QualityFinding, Role, Session, Transaction, Transfer } from "./types";

const API_ROOT = "/api";

export async function apiFetch<T>(path: string, role: Role, facilityId?: number | null, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  headers.set("X-Demo-Role", role);
  if (facilityId) headers.set("X-Demo-Facility", String(facilityId));
  const response = await fetch(`${API_ROOT}${path}`, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The request could not be completed.");
  return data as T;
}

export const getSession = (role: Role) => fetch(`${API_ROOT}/session?role=${role}`).then(async (response) => {
  if (!response.ok) throw new Error("Demo accounts are not available yet.");
  return (await response.json()) as Session;
});

export const getFacilityDashboard = (role: Role, facilityId: number) => apiFetch<FacilityDashboard>(`/dashboard/facility?facility_id=${facilityId}`, role, facilityId);
export const getAdminDashboard = (role: Role) => apiFetch<AdminDashboard>("/dashboard/admin", role);
export const getMedicines = (role: Role, facilityId?: number | null, search = "") => apiFetch<Medicine[]>(`/medicines${search ? `?search=${encodeURIComponent(search)}` : ""}`, role, facilityId);
export const getBatches = (role: Role, facilityId?: number | null) => apiFetch<Batch[]>(`/batches${facilityId ? `?facility_id=${facilityId}` : ""}`, role, facilityId);
export const getTransactions = (role: Role, facilityId?: number | null) => apiFetch<Transaction[]>(`/transactions?limit=40${facilityId ? `&facility_id=${facilityId}` : ""}`, role, facilityId);
export const getTransfers = (role: Role, facilityId?: number | null) => apiFetch<Transfer[]>("/transfers", role, facilityId);
export const getFacilities = (role: Role) => apiFetch<Facility[]>("/facilities", role);
export const getQuality = (role: Role, facilityId?: number | null) => apiFetch<QualityFinding[]>(`/data-quality${facilityId ? `?facility_id=${facilityId}` : ""}`, role, facilityId);

export function createMedicine(role: Role, facilityId: number | null, payload: Omit<Medicine, "id" | "total_quantity" | "usable_quantity" | "trust_status">) {
  return apiFetch<Medicine>("/medicines", role, facilityId, { method: "POST", body: JSON.stringify(payload) });
}

export function createBatch(role: Role, facilityId: number | null, payload: Omit<Batch, "id" | "last_verified_at" | "medicine_name" | "facility_name" | "is_expired" | "days_to_expiry">) {
  return apiFetch<Batch>("/batches", role, facilityId, { method: "POST", body: JSON.stringify(payload) });
}

export function recordTransaction(role: Role, facilityId: number | null, payload: { transaction_type: string; medicine_id: number; facility_id: number; batch_id?: number | null; quantity: number; reason: string; reference_code?: string }) {
  return apiFetch<{ message: string; transactions: { id: number; transaction_type: string; quantity: number }[] }>("/transactions", role, facilityId, { method: "POST", body: JSON.stringify(payload) });
}

export function proposeTransfer(role: Role, facilityId: number | null, payload: { source_facility_id: number; destination_facility_id: number; medicine_id: number; quantity: number; rationale: string }) {
  return apiFetch<{ message: string; id: number; status: string }>("/transfers", role, facilityId, { method: "POST", body: JSON.stringify(payload) });
}
