"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

type Section = "tests" | "questions" | "students" | "payments" | "reports";
type Profile = { id: string; email: string; full_name: string; role: string };
type TestRow = { id: string; title: string; exam_id: string; status: string; question_count: number; duration_minutes: number; total_marks: number; is_paid: boolean };
type QuestionRow = { id: string; prompt: Record<string, string>; subject: string; topic: string; language: string; difficulty: string; version: number; is_active: boolean };
type Row = Record<string, string>;

const API = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");
const configs: Record<Section, { title: string; eyebrow: string; description: string; columns: string[] }> = {
  tests: { title: "Test management", eyebrow: "CONTENT / TESTS", description: "Manage test drafts, publication and exam configuration.", columns: ["TEST NAME", "EXAM ID", "QUESTIONS", "DURATION", "STATUS"] },
  questions: { title: "Question bank", eyebrow: "CONTENT / QUESTION BANK", description: "Review question content, subject, topic, language and revision versions.", columns: ["QUESTION", "SUBJECT", "TOPIC", "LANGUAGE", "VERSION", "STATUS"] },
  students: { title: "Students", eyebrow: "PEOPLE / STUDENTS", description: "Student records will appear when the student administration API is implemented.", columns: ["STUDENT", "EMAIL", "JOINED", "STATUS"] },
  payments: { title: "Payments", eyebrow: "FINANCE / PAYMENTS", description: "Verified orders, refunds and reconciliation will appear after payment integration.", columns: ["ORDER", "STUDENT", "AMOUNT", "STATUS"] },
  reports: { title: "Reports & analytics", eyebrow: "INSIGHTS / REPORTS", description: "Reports will be calculated from verified attempts and payment records.", columns: ["REPORT", "SCOPE", "UPDATED", "STATUS"] }
};
const nav: [string, string, string][] = [["/admin", "▦", "Overview"], ["/admin/tests", "▤", "Test management"], ["/admin/questions", "◈", "Question bank"], ["/admin/students", "♙", "Students"], ["/admin/payments", "▣", "Payments"], ["/admin/reports", "◷", "Reports"]];

export function AdminWorkspace({ section }: { section: Section }) {
  const config = configs[section];
  const [profile, setProfile] = useState<Profile | null>(null);
  const [authState, setAuthState] = useState<"checking" | "signed-in" | "signed-out" | "unavailable">("checking");
  const [rows, setRows] = useState<Row[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [busyId, setBusyId] = useState("");

  const load = useCallback(async () => {
    if (!API) { setAuthState("unavailable"); setLoading(false); return; }
    setLoading(true);
    try {
      const me = await fetch(API + "/auth/me", { credentials: "include", cache: "no-store" });
      if (me.status === 401 || me.status === 403) { setAuthState("signed-out"); setLoading(false); return; }
      if (!me.ok) throw new Error("Could not verify the admin session.");
      const user = await me.json() as Profile;
      if (user.role !== "super_admin" && user.role !== "exam_manager") {
        setProfile(user); setAuthState("signed-out"); setLoading(false); return;
      }
      setProfile(user); setAuthState("signed-in");
      if (section === "tests" || section === "questions") {
        const endpoint = section === "tests" ? "/admin/tests" : "/admin/questions?active=true&limit=100";
        const response = await fetch(API + endpoint, { credentials: "include", cache: "no-store" });
        if (!response.ok) throw new Error("The admin data could not be loaded. Check API access and permissions.");
        const data = await response.json();
        const mapped: Row[] = section === "tests"
          ? (data as TestRow[]).map(item => ({ id: item.id, name: item.title, exam: item.exam_id, questions: String(item.question_count), duration: item.duration_minutes + " min", status: item.status, raw: JSON.stringify(item) }))
          : (data as QuestionRow[]).map(item => ({ id: item.id, name: item.prompt?.en || item.prompt?.hi || "Question " + item.id.slice(0, 8), subject: item.subject, topic: item.topic, language: item.language, version: "v" + item.version, status: item.is_active ? "Active" : "Archived", raw: JSON.stringify(item) }));
        setRows(mapped);
      } else {
        setRows([]);
      }
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong.");
    } finally { setLoading(false); }
  }, [section]);

  useEffect(() => { void load(); }, [load]);

  const filtered = useMemo(() => rows.filter(row =>
    Object.values(row).some(value => value.toLowerCase().includes(search.trim().toLowerCase())) &&
    (status === "all" || row.status === status)), [rows, search, status]);
  const statuses = useMemo(() => Array.from(new Set(rows.map(row => row.status))), [rows]);

  async function publish(id: string) {
    setBusyId(id); setMessage("");
    try {
      const response = await fetch(API + "/admin/tests/" + id + "/publish", { method: "POST", credentials: "include" });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Test could not be published.");
      setMessage("Test published successfully."); await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Publish failed."); }
    finally { setBusyId(""); }
  }

  return <main className="admin-shell">
    <aside className="admin-sidebar">
      <Link href="/" className="logo"><span className="logo-mark">B</span>BOOKESH</Link>
      <p className="admin-label">WORKSPACE</p>
      {nav.map(([href, icon, label]) => <Link key={href} href={href} className={(section === "tests" && href === "/admin/tests") || (section === "questions" && href === "/admin/questions") || (section === "students" && href === "/admin/students") || (section === "payments" && href === "/admin/payments") || (section === "reports" && href === "/admin/reports") ? "admin-active" : ""}>{icon} {label}</Link>)}
      <div className="admin-profile"><b>{profile?.full_name?.slice(0, 2).toUpperCase() || "AD"}</b><span><strong>{profile?.full_name || "Admin workspace"}</strong><small>{profile?.role || "Preview mode"}</small></span></div>
    </aside>
    <section className="admin-main">
      <header className="admin-top"><div><small>ADMINISTRATION / {config.eyebrow}</small><h1>{config.title}</h1></div><Link href="/" className="btn btn-outline btn-small">View website ↗</Link></header>
      {!API ? <div className="admin-notice">API is not configured. Set NEXT_PUBLIC_API_BASE_URL in the frontend deployment environment to connect this workspace to the BOOKESH API.</div>
        : authState === "signed-out" ? <div className="admin-notice">Admin sign-in required. Sign in with a verified admin account to access this workspace. <Link href="/login">Open login</Link></div>
        : authState === "unavailable" ? <div className="admin-notice">Admin API is not configured.</div>
        : <div className="admin-live-indicator">{authState === "checking" ? "Checking admin session…" : "Signed in · " + profile?.role}</div>}
      <p className="admin-description">{config.description}</p>
      {message && <div className="admin-notice" role="status">{message}</div>}
      <div className="admin-section-head"><div><small>WORKSPACE</small><h2>{config.title}</h2></div><button className="btn btn-primary btn-small" disabled title="Create workflow is being connected">+ Add new</button></div>
      <div className="admin-toolbar">
        <label className="admin-search"><span aria-hidden="true">⌕</span><input aria-label={"Search " + config.title} placeholder={"Search " + config.title.toLowerCase() + "..."} value={search} onChange={event => setSearch(event.target.value)} /></label>
        <label className="admin-filter"><span>Status</span><select value={status} onChange={event => setStatus(event.target.value)}><option value="all">All statuses</option>{statuses.map(value => <option key={value} value={value}>{value}</option>)}</select></label>
        <span className="admin-result-count">{loading ? "Loading…" : filtered.length + " of " + rows.length + " records"}</span>
      </div>
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{config.columns.map(column => <th key={column}>{column}</th>)}<th>ACTION</th></tr></thead><tbody>
        {filtered.map(row => <tr key={row.id}>{(section === "tests" ? [row.name,row.exam,row.questions,row.duration,row.status] : [row.name,row.subject,row.topic,row.language,row.version,row.status]).map((value,index)=><td key={index}>{index === (section === "tests" ? 4 : 5) ? <span className={"admin-status " + (value === "published" || value === "Active" ? "published" : "")}>{value}</span> : index === 0 ? <b title={value}>{value.length > 68 ? value.slice(0,68) + "…" : value}</b> : value}</td>)}<td>{section === "tests" && row.status !== "published" && authState === "signed-in" ? <button className="admin-action-button" disabled={busyId === row.id} onClick={() => void publish(row.id)}>{busyId === row.id ? "Publishing…" : "Publish"}</button> : <span className="muted-action">{section === "questions" ? row.version : "—"}</span>}</td></tr>)}
      </tbody></table>
      {!loading && filtered.length === 0 && <div className="admin-empty"><strong>{rows.length ? "No matching records" : "No live records available"}</strong><span>{section === "tests" || section === "questions" ? "Data is loaded from the admin API when configured." : "This module's backend endpoint is still pending."}</span><button className="btn btn-outline btn-small" onClick={() => {setSearch("");setStatus("all");}}>Clear filters</button></div>}
      </div>
      <div className="admin-footnote">All admin data requests use the authenticated API session. Server-side role and resource permissions remain authoritative.</div>
    </section>
  </main>;
}
