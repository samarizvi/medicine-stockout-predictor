import { useEffect, useMemo, useState } from "react";
import type { ComponentType, FormEvent, ReactNode } from "react";
import { ArrowDownToLine, ArrowRightLeft, ArrowUpFromLine, Boxes, Building2, Check, CheckCircle2, ChevronDown, ClipboardCheck, Clock3, DatabaseZap, FilePlus2, LayoutDashboard, LogOut, Menu, Package, Plus, RefreshCw, Search, ShieldCheck, SlidersHorizontal, Sparkles, TriangleAlert, UserRound, X } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { createBatch, createMedicine, getAdminDashboard, getBatches, getFacilities, getFacilityDashboard, getMedicines, getQuality, getSession, getTransactions, getTransfers, proposeTransfer, recordTransaction } from "./lib/api";
import type { AdminDashboard, Batch, Facility, FacilityDashboard, Medicine, QualityFinding, Role, Session, Transaction, Transfer } from "./lib/types";

type View = "overview" | "medicines" | "inventory" | "transactions" | "transfers" | "quality";
type Toast = { kind: "success" | "error"; message: string } | null;

const navItems: { id: View; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "medicines", label: "Medicines", icon: Package },
  { id: "inventory", label: "Inventory batches", icon: Boxes },
  { id: "transactions", label: "Stock movement", icon: ArrowRightLeft },
  { id: "transfers", label: "Transfer requests", icon: ArrowRightLeft },
  { id: "quality", label: "Inventory trust", icon: ShieldCheck },
];
const movementOptions: [string, string, ComponentType<{ size?: number }>][] = [["issued", "Issue", ArrowUpFromLine], ["received", "Receive", ArrowDownToLine], ["adjustment", "Adjust", SlidersHorizontal]];

const shortDate = (value: string | Date) => new Intl.DateTimeFormat("en-IN", { day: "2-digit", month: "short", year: "numeric" }).format(new Date(value));
const number = (value: number) => new Intl.NumberFormat("en-IN").format(value);

function App() {
  const [role, setRole] = useState<Role | null>(null);
  const [view, setView] = useState<View>("overview");
  const [session, setSession] = useState<Session | null>(null);
  const [facilityDashboard, setFacilityDashboard] = useState<FacilityDashboard | null>(null);
  const [adminDashboard, setAdminDashboard] = useState<AdminDashboard | null>(null);
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [batches, setBatches] = useState<Batch[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [transfers, setTransfers] = useState<Transfer[]>([]);
  const [quality, setQuality] = useState<QualityFinding[]>([]);
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<Toast>(null);

  const notify = (nextToast: Toast) => {
    setToast(nextToast);
    window.setTimeout(() => setToast(null), 4200);
  };

  const load = async (activeRole: Role, existingSession?: Session) => {
    setLoading(true);
    setError(null);
    try {
      const activeSession = existingSession ?? await getSession(activeRole);
      setSession(activeSession);
      const facilityId = activeSession.facility_id;
      const [dashboard, medicineRows, batchRows, transactionRows, transferRows, qualityRows, facilityRows] = await Promise.all([
        activeRole === "facility_manager" ? getFacilityDashboard(activeRole, facilityId ?? 1) : getAdminDashboard(activeRole),
        getMedicines(activeRole, facilityId),
        getBatches(activeRole, facilityId),
        getTransactions(activeRole, facilityId),
        getTransfers(activeRole, facilityId),
        getQuality(activeRole, facilityId),
        getFacilities(activeRole),
      ]);
      if (activeRole === "facility_manager") setFacilityDashboard(dashboard as FacilityDashboard);
      else setAdminDashboard(dashboard as AdminDashboard);
      setMedicines(medicineRows);
      setBatches(batchRows);
      setTransactions(transactionRows);
      setTransfers(transferRows);
      setQuality(qualityRows);
      setFacilities(facilityRows);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The dashboard could not be loaded.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (role) void load(role);
  }, [role]);

  if (!role) return <DemoGate onSelect={setRole} />;

  const refresh = () => session && void load(role, session);
  const activeNav = navItems.find((item) => item.id === view) ?? navItems[0];

  return (
    <div className="min-h-screen bg-paper text-ink">
      <AppShell role={role} session={session} activeView={view} onNavigate={setView} onSwitchRole={(nextRole) => { setRole(nextRole); setView("overview"); }} onSignOut={() => { setRole(null); setSession(null); }} />
      <main className="shell-content">
        <div className="content-header">
          <div>
            <div className="eyebrow"><span className="eyebrow-dot" /> {role === "facility_manager" ? "Facility workspace" : "Network command desk"} / <span>{activeNav.label}</span></div>
            <h1>{role === "facility_manager" ? facilityDashboard?.facility.name ?? "Facility inventory" : "Network inventory overview"}</h1>
            <p className="page-subtitle">Predict. Prevent. Protect. <span className="hidden sm:inline">Phase 1 foundation · synthetic demonstration data</span></p>
          </div>
          <div className="header-actions">
            <span className="demo-chip"><Sparkles size={13} /> Demonstration account</span>
            <button className="icon-button" onClick={refresh} aria-label="Refresh data" title="Refresh data"><RefreshCw size={17} className={loading ? "spin" : ""} /></button>
          </div>
        </div>

        {error && <div className="alert-banner error"><TriangleAlert size={18} /><div><strong>Couldn’t load this workspace</strong><span>{error}</span></div><button onClick={refresh}><RefreshCw size={15} /> Retry</button></div>}
        {loading && !facilityDashboard && !adminDashboard ? <LoadingScreen /> : (
          <>
            {role === "facility_manager" && facilityDashboard && view === "overview" && <FacilityOverview dashboard={facilityDashboard} />}
            {role === "central_admin" && adminDashboard && view === "overview" && <AdminOverview dashboard={adminDashboard} />}
            {view === "medicines" && <MedicinesPage role={role} session={session} medicines={medicines} onChanged={refresh} onNotify={notify} />}
            {view === "inventory" && <InventoryPage role={role} session={session} medicines={medicines} batches={batches} facilities={facilities} onChanged={refresh} onNotify={notify} />}
            {view === "transactions" && <TransactionsPage role={role} session={session} medicines={medicines} batches={batches} transactions={transactions} onChanged={refresh} onNotify={notify} />}
            {view === "transfers" && <TransfersPage role={role} session={session} medicines={medicines} facilities={facilities} transfers={transfers} onChanged={refresh} onNotify={notify} />}
            {view === "quality" && <QualityPage quality={quality} role={role} />}
          </>
        )}
      </main>
      {toast && <div className={`toast ${toast.kind}`}><CheckCircle2 size={17} /><span>{toast.message}</span><button onClick={() => setToast(null)}><X size={15} /></button></div>}
    </div>
  );
}

function DemoGate({ onSelect }: { onSelect: (role: Role) => void }) {
  return <div className="gate-page">
    <div className="gate-grid">
      <section className="gate-intro">
        <div className="brand-lockup"><div className="brand-mark"><ShieldCheck size={23} /></div><span>MediGuard <b>AI</b></span></div>
        <div className="gate-kicker">Healthcare supply-chain intelligence</div>
        <h1>Protect the next dose.</h1>
        <p className="gate-copy">A trusted inventory control layer for the last mile of care. Explore the Phase 1 foundation using clearly labelled synthetic demonstration data.</p>
        <div className="gate-points"><span><Check size={15} /> Auditable stock movement</span><span><Check size={15} /> FEFO-ready batch controls</span><span><Check size={15} /> Deterministic trust checks</span></div>
        <div className="gate-footnote"><DatabaseZap size={15} /> Predictive intelligence is intentionally not enabled in Phase 1.</div>
      </section>
      <section className="gate-card-wrap">
        <div className="gate-card">
          <div className="gate-card-head"><div><span className="eyebrow">Demo access</span><h2>Choose your workspace</h2></div><div className="shield-mini"><ShieldCheck size={19} /></div></div>
          <p className="muted-copy">These are demonstration accounts, not production credentials. Switch roles any time from the workspace menu.</p>
          <div className="role-options">
            <button className="role-option" onClick={() => onSelect("facility_manager")}>
              <span className="role-icon coral"><Building2 size={21} /></span><span className="role-body"><strong>Facility Manager</strong><small>Manage one facility’s stock, batches, and receipts.</small></span><ChevronDown size={17} className="role-arrow" />
            </button>
            <button className="role-option" onClick={() => onSelect("central_admin")}>
              <span className="role-icon green"><DatabaseZap size={21} /></span><span className="role-body"><strong>Central Administrator</strong><small>Monitor the full healthcare network and transfers.</small></span><ChevronDown size={17} className="role-arrow" />
            </button>
          </div>
          <div className="synthetic-note"><Sparkles size={15} /><span><b>Synthetic dataset</b><br />Scenario data is generated for product demonstration only.</span></div>
        </div>
      </section>
    </div>
  </div>;
}

export function AppShell({ role, session, activeView, onNavigate, onSwitchRole, onSignOut }: { role: Role; session: Session | null; activeView: View; onNavigate: (view: View) => void; onSwitchRole: (role: Role) => void; onSignOut: () => void }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [roleMenuOpen, setRoleMenuOpen] = useState(false);
  const selectRole = (nextRole: Role) => {
    setRoleMenuOpen(false);
    onSwitchRole(nextRole);
  };
  return <aside className={`app-rail ${mobileOpen ? "open" : ""}`}>
    <div className="rail-top"><div className="brand-lockup compact"><div className="brand-mark"><ShieldCheck size={19} /></div><span>MediGuard <b>AI</b></span></div><button className="mobile-close" onClick={() => setMobileOpen(false)}><X size={18} /></button></div>
    <div className="rail-role-wrap"><button type="button" className="rail-role" aria-label={`Switch workspace role. Currently ${role === "facility_manager" ? "Facility Manager" : "Central Admin"}`} aria-expanded={roleMenuOpen} aria-haspopup="menu" onClick={() => setRoleMenuOpen(!roleMenuOpen)}><span className="role-pip">{role === "facility_manager" ? "FM" : "CA"}</span><span className="role-copy"><small>Signed in as</small><strong>{role === "facility_manager" ? "Facility Manager" : "Central Admin"}</strong></span><ChevronDown size={14} className={roleMenuOpen ? "role-chevron open" : "role-chevron"} /></button>{roleMenuOpen && <div className="role-menu" role="menu"><button type="button" role="menuitem" className={role === "facility_manager" ? "selected" : ""} onClick={() => selectRole("facility_manager")}><span className="role-pip">FM</span><span><strong>Facility Manager</strong><small>Single-facility workspace</small></span></button><button type="button" role="menuitem" className={role === "central_admin" ? "selected" : ""} onClick={() => selectRole("central_admin")}><span className="role-pip admin">CA</span><span><strong>Central Admin</strong><small>Network command desk</small></span></button></div>}</div>
    <nav className="rail-nav">{navItems.map((item) => { const Icon = item.icon; return <button key={item.id} className={activeView === item.id ? "active" : ""} onClick={() => { onNavigate(item.id); setMobileOpen(false); }}><Icon size={17} /><span>{item.label}</span>{item.id === "quality" && <span className="nav-dot" />}</button>; })}</nav>
    <div className="rail-bottom">
      <div className="phase-card"><span className="phase-label">Current phase</span><strong>Foundation</strong><span className="phase-line"><span /></span><small>Predictive intelligence comes next.</small></div>
      <div className="rail-user"><span className="avatar"><UserRound size={17} /></span><div><strong>{session?.user_name ?? "Demo user"}</strong><small>{session?.facility_name ?? "Network view"}</small></div><button aria-label="Switch role" onClick={() => onSwitchRole(role === "facility_manager" ? "central_admin" : "facility_manager")}><RefreshCw size={15} /></button></div>
      <button className="signout" onClick={onSignOut}><LogOut size={15} /> Exit demo</button>
    </div>
    <button className="mobile-menu" onClick={() => setMobileOpen(true)}><Menu size={19} /></button>
  </aside>;
}

function LoadingScreen() { return <div className="loading-state"><div className="loading-mark"><RefreshCw size={22} className="spin" /></div><strong>Preparing your inventory workspace</strong><span>Loading synthetic facility records…</span></div>; }

function MetricCard({ metric, icon }: { metric: { label: string; value: number | string; detail: string; tone: string }; icon: React.ReactNode }) {
  return <article className={`metric-card ${metric.tone}`}><div className="metric-top"><span>{metric.label}</span><span className="metric-icon">{icon}</span></div><strong>{typeof metric.value === "number" ? number(metric.value) : metric.value}</strong><small>{metric.detail}</small></article>;
}

function SectionTitle({ eyebrow, title, action }: { eyebrow?: string; title: string; action?: React.ReactNode }) { return <div className="section-title"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h2>{title}</h2></div>{action}</div>; }
function StatusBadge({ status }: { status: string }) { const normalized = status.toLowerCase().replace(/ /g, "-"); return <span className={`status-badge ${normalized}`}><span />{status}</span>; }
function EmptyState({ label }: { label: string }) { return <div className="empty-state"><ClipboardCheck size={21} /><span>{label}</span></div>; }
function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) { return <section className={`panel ${className}`}>{children}</section>; }

function FacilityOverview({ dashboard }: { dashboard: FacilityDashboard }) {
  const chartData = dashboard.inventory.slice(0, 8).map((item) => ({ name: item.generic_name.split(" ")[0], usable: item.usable_quantity, critical: item.critical_level }));
  const qualityData = [{ name: "Verified", value: dashboard.quality_summary.verified, color: "#174B3B" }, { name: "Needs review", value: dashboard.quality_summary.needs_verification, color: "#FF765E" }, { name: "Unreliable", value: dashboard.quality_summary.unreliable, color: "#B9A69D" }].filter((item) => item.value > 0);
  return <div className="page-stack">
    <div className="metric-grid">{dashboard.metrics.map((metric, index) => <MetricCard key={metric.label} metric={metric} icon={[<Package size={17} />, <Boxes size={17} />, <TriangleAlert size={17} />, <Clock3 size={17} />][index]} />)}</div>
    <div className="dashboard-grid main-grid">
      <Card><SectionTitle eyebrow="Inventory pulse" title="Usable stock by medicine" action={<span className="chart-note"><span className="legend-dot forest" /> Usable <span className="legend-dot coral" /> Critical line</span>} /><div className="chart-wrap"><ResponsiveContainer width="100%" height={252}><BarChart data={chartData} margin={{ top: 8, right: 4, left: -16, bottom: 0 }}><CartesianGrid stroke="#E8E8E1" vertical={false} /><XAxis dataKey="name" tick={{ fill: "#6D7A73", fontSize: 11 }} axisLine={false} tickLine={false} /><YAxis tick={{ fill: "#9AA49D", fontSize: 11 }} axisLine={false} tickLine={false} /><Tooltip cursor={{ fill: "#F5F5F0" }} contentStyle={{ border: "0", borderRadius: "12px", boxShadow: "0 8px 24px rgba(23,75,59,.12)" }} /><Bar dataKey="usable" fill="#174B3B" radius={[5, 5, 0, 0]} barSize={19} /><Bar dataKey="critical" fill="#FF765E" radius={[5, 5, 0, 0]} barSize={6} /></BarChart></ResponsiveContainer></div></Card>
      <Card className="watch-card"><SectionTitle eyebrow="Trust layer" title="Inventory verification" action={<StatusBadge status={dashboard.quality_summary.unreliable ? "Unreliable" : dashboard.quality_summary.needs_verification ? "Needs verification" : "Verified"} />} /><div className="donut-wrap"><div className="donut-visual"><ResponsiveContainer width="100%" height={140}><PieChart><Pie data={qualityData} dataKey="value" nameKey="name" innerRadius={43} outerRadius={62} paddingAngle={3} stroke="none">{qualityData.map((entry) => <Cell key={entry.name} fill={entry.color} />)}</Pie></PieChart></ResponsiveContainer><div className="donut-total"><strong>{dashboard.quality_summary.verified + dashboard.quality_summary.needs_verification + dashboard.quality_summary.unreliable}</strong><span>checks</span></div></div><div className="donut-legend">{qualityData.map((item) => <div key={item.name}><span style={{ background: item.color }} />{item.name}<b>{item.value}</b></div>)}</div></div><div className="trust-footnote"><ShieldCheck size={16} /><span>Deterministic checks only. No advanced anomaly detection is claimed in Phase 1.</span></div></Card>
    </div>
    <div className="dashboard-grid lower-grid">
      <Card><SectionTitle eyebrow="Attention queue" title="Expiring batches" action={<span className="small-link">FEFO recommended</span>} />{dashboard.expiring.length ? <div className="mini-list">{dashboard.expiring.slice(0, 5).map((batch) => <div className="mini-row" key={batch.id}><span className={`date-tile ${batch.days_to_expiry < 20 ? "urgent" : ""}`}><b>{Math.max(batch.days_to_expiry, 0)}</b><small>days</small></span><div className="mini-main"><strong>{batch.medicine_name}</strong><span>Batch {batch.batch_number} · {number(batch.available_quantity)} units</span></div><StatusBadge status={batch.days_to_expiry < 20 ? "Needs verification" : "Verified"} /></div>)}</div> : <EmptyState label="No near-expiry batches in view." />}</Card>
      <Card><SectionTitle eyebrow="Recent movement" title="Latest stock transactions" action={<span className="small-link">Auditable history</span>} />{dashboard.recent_transactions.length ? <div className="mini-list">{dashboard.recent_transactions.slice(0, 5).map((transaction) => <div className="transaction-row" key={transaction.id}><span className={`movement-icon ${transaction.transaction_type}`}><MovementIcon type={transaction.transaction_type} /></span><div className="mini-main"><strong>{transaction.medicine_name}</strong><span>{transaction.reason}</span></div><div className="transaction-amount"><b>{transaction.transaction_type === "issued" ? "−" : "+"}{number(transaction.quantity)}</b><small>{shortDate(transaction.occurred_at)}</small></div></div>)}</div> : <EmptyState label="No transactions recorded yet." />}</Card>
    </div>
    <div className="callout"><div className="callout-mark"><ShieldCheck size={19} /></div><div><strong>Verification reminder</strong><p>Keep batch records current so future intelligence can start from a trusted inventory baseline.</p></div><button className="text-button">Review trust layer <ChevronDown size={15} /></button></div>
  </div>;
}

function AdminOverview({ dashboard }: { dashboard: AdminDashboard }) {
  const keys = dashboard.availability[0]?.values.map((value) => value.facility) ?? [];
  const chartData = dashboard.availability.slice(0, 6).map((item) => Object.fromEntries([ ["medicine", item.medicine.split(" ")[0]], ...item.values.map((value) => [value.facility, value.quantity]) ]));
  return <div className="page-stack">
    <div className="metric-grid">{dashboard.metrics.map((metric, index) => <MetricCard key={metric.label} metric={metric} icon={[<Building2 size={17} />, <Package size={17} />, <TriangleAlert size={17} />, <ShieldCheck size={17} />][index]} />)}</div>
    <div className="dashboard-grid main-grid"><Card><SectionTitle eyebrow="Network pulse" title="Medicine availability by facility" action={<span className="chart-note"><span className="legend-dot forest" /> Usable units</span>} /><div className="chart-wrap"><ResponsiveContainer width="100%" height={270}><BarChart data={chartData} margin={{ top: 8, right: 4, left: -16, bottom: 0 }}><CartesianGrid stroke="#E8E8E1" vertical={false} /><XAxis dataKey="medicine" tick={{ fill: "#6D7A73", fontSize: 11 }} axisLine={false} tickLine={false} /><YAxis tick={{ fill: "#9AA49D", fontSize: 11 }} axisLine={false} tickLine={false} /><Tooltip contentStyle={{ border: "0", borderRadius: "12px", boxShadow: "0 8px 24px rgba(23,75,59,.12)" }} /><Bar dataKey={keys[0]} fill="#174B3B" radius={[4, 4, 0, 0]} /><Bar dataKey={keys[1]} fill="#5F8D7D" radius={[4, 4, 0, 0]} /><Bar dataKey={keys[2]} fill="#FF765E" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div></Card><Card className="watch-card"><SectionTitle eyebrow="Network watchlist" title="Facilities requiring attention" action={<span className="coral-count">{dashboard.attention.length} flagged</span>} />{dashboard.attention.length ? <div className="mini-list">{dashboard.attention.slice(0, 5).map((facility) => <div className="mini-row" key={facility.id}><span className="facility-avatar"><Building2 size={16} /></span><div className="mini-main"><strong>{facility.name}</strong><span>{facility.district}</span></div><StatusBadge status="Needs verification" /></div>)}</div> : <EmptyState label="No facilities need attention." />}<div className="network-note"><DatabaseZap size={16} /><span>Comparison figures are aggregated from facility batch records.</span></div></Card></div>
    <div className="dashboard-grid lower-grid"><Card><SectionTitle eyebrow="Transfer activity" title="Recent requests" action={<span className="small-link">Network movement</span>} />{dashboard.transfers.length ? <div className="mini-list">{dashboard.transfers.slice(0, 5).map((transfer) => <div className="transfer-row" key={transfer.id}><span className="movement-icon transfer"><ArrowRightLeft size={16} /></span><div className="mini-main"><strong>{transfer.medicine_name} <span className="muted-inline">· {number(transfer.quantity)} units</span></strong><span>{transfer.source_name} → {transfer.destination_name}</span></div><StatusBadge status={transfer.status} /></div>)}</div> : <EmptyState label="No transfer requests yet." />}</Card><Card><SectionTitle eyebrow="Incoming supply" title="Purchase orders" action={<span className="small-link">Lead time view</span>} />{dashboard.purchase_orders.length ? <div className="mini-list">{dashboard.purchase_orders.slice(0, 5).map((order) => <div className="mini-row" key={order.order_number}><span className="order-icon"><ArrowDownToLine size={16} /></span><div className="mini-main"><strong>{order.medicine_name}</strong><span>{order.order_number} · {number(order.quantity)} units</span></div><div className="order-right"><StatusBadge status={order.status} /><small>{shortDate(order.expected_date)}</small></div></div>)}</div> : <EmptyState label="No purchase orders in the network." />}</Card></div>
  </div>;
}

function MedicinesPage({ role, session, medicines, onChanged, onNotify }: { role: Role; session: Session | null; medicines: Medicine[]; onChanged: () => void; onNotify: (toast: Toast) => void }) {
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({ generic_name: "", strength: "", dosage_form: "Tablet", unit: "packs", reorder_level: 100, critical_level: 40 });
  const filtered = medicines.filter((medicine) => `${medicine.generic_name} ${medicine.strength} ${medicine.dosage_form}`.toLowerCase().includes(search.toLowerCase()));
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); try { await createMedicine(role, session?.facility_id ?? null, form); setForm({ generic_name: "", strength: "", dosage_form: "Tablet", unit: "packs", reorder_level: 100, critical_level: 40 }); setShowForm(false); onNotify({ kind: "success", message: "Medicine added to the shared catalogue." }); onChanged(); } catch (caught) { onNotify({ kind: "error", message: caught instanceof Error ? caught.message : "Medicine could not be added." }); } finally { setSaving(false); } };
  return <div className="page-stack"><div className="page-tools"><div><span className="eyebrow">Catalogue management</span><p className="section-copy">A shared medicine catalogue keeps batch and transfer records consistent across the network.</p></div><button className="primary-button" onClick={() => setShowForm(!showForm)}><Plus size={16} /> Add medicine</button></div>{showForm && <Card className="form-card"><SectionTitle eyebrow="New catalogue item" title="Add medicine" action={<button className="icon-button" onClick={() => setShowForm(false)}><X size={17} /></button>} /><form className="form-grid" onSubmit={submit}><Field label="Generic name"><input required value={form.generic_name} onChange={(event) => setForm({ ...form, generic_name: event.target.value })} placeholder="e.g. Amoxicillin" /></Field><Field label="Strength"><input required value={form.strength} onChange={(event) => setForm({ ...form, strength: event.target.value })} placeholder="500 mg" /></Field><Field label="Dosage form"><select value={form.dosage_form} onChange={(event) => setForm({ ...form, dosage_form: event.target.value })}><option>Tablet</option><option>Capsule</option><option>Vial</option><option>Sachet</option><option>Inhaler</option></select></Field><Field label="Unit"><input required value={form.unit} onChange={(event) => setForm({ ...form, unit: event.target.value })} /></Field><Field label="Reorder level"><input type="number" min="0" value={form.reorder_level} onChange={(event) => setForm({ ...form, reorder_level: Number(event.target.value) })} /></Field><Field label="Critical level"><input type="number" min="0" value={form.critical_level} onChange={(event) => setForm({ ...form, critical_level: Number(event.target.value) })} /></Field><div className="form-actions"><button type="submit" className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save medicine"}</button></div></form></Card>}<Card><div className="table-toolbar"><div><span className="eyebrow">{medicines.length} active records</span><h2>Medicine catalogue</h2></div><label className="search-field"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search medicines" /></label></div><div className="data-table-wrap"><table className="data-table"><thead><tr><th>Medicine</th><th>Form</th><th>Reorder / critical</th><th>Usable stock</th><th>Inventory trust</th><th /></tr></thead><tbody>{filtered.map((medicine) => <tr key={medicine.id}><td><div className="table-primary"><span className="table-icon"><Package size={15} /></span><div><strong>{medicine.generic_name}</strong><small>{medicine.strength}</small></div></div></td><td>{medicine.dosage_form}<small>{medicine.unit}</small></td><td>{number(medicine.reorder_level)} <span className="muted-inline">/ {number(medicine.critical_level)}</span></td><td><strong>{number(medicine.usable_quantity)}</strong><small>{number(medicine.total_quantity)} total units</small></td><td><StatusBadge status={medicine.trust_status} /></td><td><button className="row-action" title="View inventory"><ChevronDown size={16} /></button></td></tr>)}</tbody></table>{!filtered.length && <EmptyState label="No medicines match this search." />}</div></Card></div>;
}

function InventoryPage({ role, session, medicines, batches, facilities, onChanged, onNotify }: { role: Role; session: Session | null; medicines: Medicine[]; batches: Batch[]; facilities: Facility[]; onChanged: () => void; onNotify: (toast: Toast) => void }) {
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({ batch_number: "", medicine_id: medicines[0]?.id ?? 0, facility_id: session?.facility_id ?? facilities[0]?.id ?? 0, available_quantity: 0, manufacturing_date: "", expiry_date: "", receipt_date: "" });
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); try { await createBatch(role, session?.facility_id ?? null, form); setShowForm(false); onNotify({ kind: "success", message: "Inventory batch created and ready for verification." }); onChanged(); } catch (caught) { onNotify({ kind: "error", message: caught instanceof Error ? caught.message : "Batch could not be created." }); } finally { setSaving(false); } };
  return <div className="page-stack"><div className="page-tools"><div><span className="eyebrow">Batch ledger</span><p className="section-copy">Every quantity is anchored to a batch, an expiry date, and a facility.</p></div><button className="primary-button" onClick={() => setShowForm(!showForm)}><FilePlus2 size={16} /> Add batch</button></div>{showForm && <Card className="form-card"><SectionTitle eyebrow="Inventory intake" title="Create a batch" action={<button className="icon-button" onClick={() => setShowForm(false)}><X size={17} /></button>} /><form className="form-grid" onSubmit={submit}><Field label="Batch number"><input required value={form.batch_number} onChange={(event) => setForm({ ...form, batch_number: event.target.value })} placeholder="e.g. 01-AMX-2026" /></Field><Field label="Medicine"><select value={form.medicine_id} onChange={(event) => setForm({ ...form, medicine_id: Number(event.target.value) })}>{medicines.map((medicine) => <option key={medicine.id} value={medicine.id}>{medicine.generic_name} · {medicine.strength}</option>)}</select></Field>{role === "central_admin" && <Field label="Facility"><select value={form.facility_id} onChange={(event) => setForm({ ...form, facility_id: Number(event.target.value) })}>{facilities.map((facility) => <option key={facility.id} value={facility.id}>{facility.name}</option>)}</select></Field>}<Field label="Available quantity"><input required type="number" min="0" value={form.available_quantity} onChange={(event) => setForm({ ...form, available_quantity: Number(event.target.value) })} /></Field><Field label="Manufacturing date"><input required type="date" value={form.manufacturing_date} onChange={(event) => setForm({ ...form, manufacturing_date: event.target.value })} /></Field><Field label="Expiry date"><input required type="date" value={form.expiry_date} onChange={(event) => setForm({ ...form, expiry_date: event.target.value })} /></Field><Field label="Receipt date"><input required type="date" value={form.receipt_date} onChange={(event) => setForm({ ...form, receipt_date: event.target.value })} /></Field><div className="form-actions"><button type="submit" className="primary-button" disabled={saving}>{saving ? "Saving…" : "Create batch"}</button></div></form></Card>}<Card><div className="table-toolbar"><div><span className="eyebrow">{batches.length} records in view</span><h2>Batch inventory ledger</h2></div><div className="table-filter"><SlidersHorizontal size={15} /> Sorted by expiry</div></div><div className="data-table-wrap"><table className="data-table"><thead><tr><th>Batch / medicine</th><th>Facility</th><th>Quantity</th><th>Expiry</th><th>Last verified</th><th>Status</th></tr></thead><tbody>{batches.map((batch) => <tr key={batch.id}><td><div className="table-primary"><span className="table-icon"><Boxes size={15} /></span><div><strong>{batch.batch_number}</strong><small>{batch.medicine_name}</small></div></div></td><td>{batch.facility_name}</td><td><strong>{number(batch.available_quantity)}</strong><small>units on hand</small></td><td><strong className={batch.days_to_expiry < 30 ? "coral-text" : ""}>{batch.is_expired ? "Expired" : `${batch.days_to_expiry} days`}</strong><small>{shortDate(batch.expiry_date)}</small></td><td>{shortDate(batch.last_verified_at)}</td><td><StatusBadge status={batch.is_expired ? "Needs verification" : batch.days_to_expiry < 30 ? "Needs verification" : "Verified"} /></td></tr>)}</tbody></table>{!batches.length && <EmptyState label="No batches in this scope." />}</div></Card></div>;
}

function TransactionsPage({ role, session, medicines, batches, transactions, onChanged, onNotify }: { role: Role; session: Session | null; medicines: Medicine[]; batches: Batch[]; transactions: Transaction[]; onChanged: () => void; onNotify: (toast: Toast) => void }) {
  const [form, setForm] = useState({ transaction_type: "issued", medicine_id: medicines[0]?.id ?? 0, batch_id: null as number | null, quantity: 1, reason: "Routine stock movement", reference_code: "" });
  const [saving, setSaving] = useState(false);
  const availableBatches = batches.filter((batch) => batch.medicine_id === form.medicine_id && !batch.is_expired);
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); try { await recordTransaction(role, session?.facility_id ?? null, { ...form, facility_id: session?.facility_id ?? batches.find((batch) => batch.id === form.batch_id)?.facility_id ?? 1 }); onNotify({ kind: "success", message: form.transaction_type === "issued" ? "Issue recorded using FEFO batch ordering." : "Stock movement recorded in the audit history." }); onChanged(); } catch (caught) { onNotify({ kind: "error", message: caught instanceof Error ? caught.message : "Transaction could not be recorded." }); } finally { setSaving(false); } };
  return <div className="page-stack"><div className="page-tools"><div><span className="eyebrow">Auditable movement</span><p className="section-copy">Receipts, issues, and adjustments update inventory only after explicit submission.</p></div><span className="fefo-chip"><Check size={14} /> FEFO enabled for issues</span></div><div className="dashboard-grid transaction-grid"><Card className="form-card"><SectionTitle eyebrow="Record movement" title="Stock transaction" /><form className="stack-form" onSubmit={submit}><Field label="Movement type"><div className="movement-tabs">{movementOptions.map(([value, label, Icon]) => <button type="button" key={value} className={form.transaction_type === value ? "selected" : ""} onClick={() => setForm({ ...form, transaction_type: value })}><Icon size={15} />{label}</button>)}</div></Field><Field label="Medicine"><select required value={form.medicine_id} onChange={(event) => setForm({ ...form, medicine_id: Number(event.target.value), batch_id: null })}>{medicines.map((medicine) => <option key={medicine.id} value={medicine.id}>{medicine.generic_name} · {medicine.strength}</option>)}</select></Field><Field label="Batch"><select required={form.transaction_type !== "issued"} value={form.batch_id ?? ""} onChange={(event) => setForm({ ...form, batch_id: event.target.value ? Number(event.target.value) : null })}><option value="">{form.transaction_type === "issued" ? "Automatic FEFO selection" : "Select a batch"}</option>{availableBatches.map((batch) => <option key={batch.id} value={batch.id}>{batch.batch_number} · {number(batch.available_quantity)} units · {batch.days_to_expiry} days</option>)}</select></Field><Field label={`Quantity${form.transaction_type === "adjustment" ? " (use a negative value to reduce)" : ""}`}><input required type="number" min={form.transaction_type === "adjustment" ? undefined : 1} value={form.quantity} onChange={(event) => setForm({ ...form, quantity: Number(event.target.value) })} /></Field><Field label="Reason"><input required value={form.reason} onChange={(event) => setForm({ ...form, reason: event.target.value })} placeholder="Why is this movement being recorded?" /></Field><Field label="Reference code (optional)"><input value={form.reference_code} onChange={(event) => setForm({ ...form, reference_code: event.target.value })} placeholder="PO, requisition, or note" /></Field><button className="primary-button full-width" disabled={saving}>{saving ? "Recording…" : "Record stock movement"}</button></form><div className="form-note"><ShieldCheck size={15} /><span>Negative inventory and expired stock are rejected by the backend validation layer.</span></div></Card><Card><SectionTitle eyebrow="Transaction history" title="Recent movements" action={<span className="small-link">Immutable audit view</span>} /><div className="mini-list transaction-history">{transactions.slice(0, 12).map((transaction) => <div className="transaction-row" key={transaction.id}><span className={`movement-icon ${transaction.transaction_type}`}><MovementIcon type={transaction.transaction_type} /></span><div className="mini-main"><strong>{transaction.medicine_name}</strong><span>{transaction.reason} · {transaction.recorded_by}</span></div><div className="transaction-amount"><b>{transaction.transaction_type === "issued" ? "−" : "+"}{number(transaction.quantity)}</b><small>{shortDate(transaction.occurred_at)}</small></div></div>)}{!transactions.length && <EmptyState label="No transactions recorded in this scope." />}</div></Card></div></div>;
}

function TransfersPage({ role, session, medicines, facilities, transfers, onChanged, onNotify }: { role: Role; session: Session | null; medicines: Medicine[]; facilities: Facility[]; transfers: Transfer[]; onChanged: () => void; onNotify: (toast: Toast) => void }) {
  const [form, setForm] = useState({ source_facility_id: session?.facility_id ?? facilities[0]?.id ?? 0, destination_facility_id: facilities.find((facility) => facility.id !== session?.facility_id)?.id ?? facilities[1]?.id ?? 0, medicine_id: medicines[0]?.id ?? 0, quantity: 1, rationale: "Protect continuity while stock is rebalanced." });
  const [saving, setSaving] = useState(false);
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); try { await proposeTransfer(role, session?.facility_id ?? null, form); onNotify({ kind: "success", message: "Transfer proposal created; inventory was not changed." }); onChanged(); } catch (caught) { onNotify({ kind: "error", message: caught instanceof Error ? caught.message : "Transfer proposal could not be created." }); } finally { setSaving(false); } };
  return <div className="page-stack"><div className="page-tools"><div><span className="eyebrow">Network movement</span><p className="section-copy">Propose redistribution without silently changing either facility’s on-hand inventory.</p></div><span className="proposal-chip"><ArrowRightLeft size={14} /> Proposal only</span></div><div className="dashboard-grid transaction-grid"><Card className="form-card"><SectionTitle eyebrow="New proposal" title="Request a transfer" /><form className="stack-form" onSubmit={submit}><Field label="Source facility"><select value={form.source_facility_id} onChange={(event) => setForm({ ...form, source_facility_id: Number(event.target.value) })}>{facilities.map((facility) => <option key={facility.id} value={facility.id}>{facility.name}</option>)}</select></Field><Field label="Destination facility"><select value={form.destination_facility_id} onChange={(event) => setForm({ ...form, destination_facility_id: Number(event.target.value) })}>{facilities.filter((facility) => facility.id !== form.source_facility_id).map((facility) => <option key={facility.id} value={facility.id}>{facility.name}</option>)}</select></Field><Field label="Medicine"><select value={form.medicine_id} onChange={(event) => setForm({ ...form, medicine_id: Number(event.target.value) })}>{medicines.map((medicine) => <option key={medicine.id} value={medicine.id}>{medicine.generic_name} · {medicine.strength}</option>)}</select></Field><Field label="Quantity"><input type="number" min="1" value={form.quantity} onChange={(event) => setForm({ ...form, quantity: Number(event.target.value) })} /></Field><Field label="Rationale"><textarea rows={4} value={form.rationale} onChange={(event) => setForm({ ...form, rationale: event.target.value })} /></Field><button className="primary-button full-width" disabled={saving}>{saving ? "Submitting…" : "Create transfer proposal"}</button></form><div className="form-note"><ArrowRightLeft size={15} /><span>Proposed transfers are read-only until a future dispatch workflow records stock movement.</span></div></Card><Card><SectionTitle eyebrow="Request queue" title="Incoming and outgoing transfers" action={<span className="small-link">{transfers.length} requests</span>} /><div className="mini-list transfer-list">{transfers.map((transfer) => <div className="transfer-row" key={transfer.id}><span className="movement-icon transfer"><ArrowRightLeft size={16} /></span><div className="mini-main"><strong>{transfer.medicine_name} <span className="muted-inline">· {number(transfer.quantity)} units</span></strong><span>{transfer.source_name} → {transfer.destination_name}</span><small>{transfer.rationale}</small></div><div className="order-right"><StatusBadge status={transfer.status} /><small>{shortDate(transfer.created_at)}</small></div></div>)}{!transfers.length && <EmptyState label="No transfer requests in this scope." />}</div></Card></div></div>;
}

function QualityPage({ quality, role }: { quality: QualityFinding[]; role: Role }) {
  const counts = useMemo(() => ({ verified: quality.filter((item) => item.status === "Verified").length, needs: quality.filter((item) => item.status === "Needs verification").length, unreliable: quality.filter((item) => item.status === "Unreliable").length }), [quality]);
  return <div className="page-stack"><div className="page-tools"><div><span className="eyebrow">Foundation only</span><p className="section-copy">A deterministic trust layer makes record quality visible before predictive modules are introduced.</p></div><div className="quality-counts"><span><i className="forest-dot" /> {counts.verified} verified</span><span><i className="coral-dot" /> {counts.needs} needs review</span><span><i className="stone-dot" /> {counts.unreliable} unreliable</span></div></div><Card><SectionTitle eyebrow="Deterministic checks" title="Inventory reliability ledger" action={<span className="demo-chip"><ShieldCheck size={13} /> No advanced anomaly detection</span>} /><div className="quality-grid">{quality.map((finding) => <div className="quality-item" key={`${finding.id}-${finding.check_type}`}><div className="quality-item-top"><StatusBadge status={finding.status} /><span>{finding.check_type.replace(/_/g, " ")}</span></div><strong>{finding.medicine_name ?? finding.facility_name}</strong><p>{finding.message}</p><small>{finding.facility_name} · checked {shortDate(finding.checked_at)}</small></div>)}</div>{!quality.length && <EmptyState label="No deterministic findings in this scope." />}</Card><div className="callout muted-callout"><div className="callout-mark"><DatabaseZap size={18} /></div><div><strong>Why this matters</strong><p>Forecasting and intervention decisions are only as reliable as the inventory baseline beneath them. This phase surfaces stale, missing, expired, invalid, and inconsistent records without pretending to predict shortages.</p></div></div></div>;
}

function Field({ label, children }: { label: string; children: ReactNode }) { return <label className="field"><span>{label}</span>{children}</label>; }
function MovementIcon({ type }: { type: string }) { if (type === "issued") return <ArrowUpFromLine size={15} />; if (type === "received") return <ArrowDownToLine size={15} />; return <SlidersHorizontal size={15} />; }

export default App;
