"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

const sections = {
  tests: { title: "Test management", eyebrow: "CONTENT / TESTS", description: "Review exam tests, schedules and publication status.", columns: ["TEST NAME", "EXAM", "QUESTIONS", "STATUS"], rows: [["SSC CGL Mini Mock 01", "SSC CGL", "25", "Published"], ["Reasoning Foundation", "All Exams", "20", "Draft"], ["General Awareness Set", "General Studies", "30", "Published"], ["RRB NTPC Practice 02", "Railway", "40", "Scheduled"]] },
  questions: { title: "Question bank", eyebrow: "CONTENT / QUESTION BANK", description: "Organise questions by exam, subject, topic and language.", columns: ["QUESTION SET", "SUBJECT", "LANGUAGE", "STATUS"], rows: [["Quantitative Aptitude Set A", "Mathematics", "English + Hindi", "Draft"], ["Reasoning Basics", "Reasoning", "English + Hindi", "Reviewed"], ["General Awareness 2026", "General Studies", "English + Hindi", "Published"], ["English Vocabulary", "English", "English", "Published"]] },
  students: { title: "Students", eyebrow: "PEOPLE / STUDENTS", description: "Student records and account activity will appear here after backend integration.", columns: ["STUDENT", "EMAIL", "JOINED", "STATUS"], rows: [["Demo Student 01", "student01@example.com", "Sample", "Preview"], ["Demo Student 02", "student02@example.com", "Sample", "Preview"], ["Demo Student 03", "student03@example.com", "Sample", "Preview"]] },
  payments: { title: "Payments", eyebrow: "FINANCE / PAYMENTS", description: "Payment records, verification and refunds require a connected payment backend.", columns: ["ORDER", "STUDENT", "AMOUNT", "STATUS"], rows: [["DEMO-ORD-001", "Demo Student 01", "₹199", "Sample"], ["DEMO-ORD-002", "Demo Student 02", "₹299", "Sample"], ["DEMO-ORD-003", "Demo Student 03", "₹149", "Sample"]] },
  reports: { title: "Reports & analytics", eyebrow: "INSIGHTS / REPORTS", description: "Performance and business reports will be calculated from verified backend records.", columns: ["REPORT", "SCOPE", "UPDATED", "STATUS"], rows: [["Test participation", "All exams", "—", "Awaiting data"], ["Student performance", "By exam", "—", "Awaiting data"], ["Payment reconciliation", "Payments", "—", "Awaiting data"]] }
} as const;

type Section = keyof typeof sections;

export function AdminWorkspace({ section }: { section: Section }) {
  const data = sections[section];
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const nav: [string, string, string][] = [["/admin", "▦", "Overview"], ["/admin/tests", "▤", "Test management"], ["/admin/questions", "◈", "Question bank"], ["/admin/students", "♙", "Students"], ["/admin/payments", "▣", "Payments"], ["/admin/reports", "◷", "Reports"]];
  const statuses = useMemo(() => Array.from(new Set(data.rows.map(row => row[row.length - 1]))), [data.rows]);
  const filteredRows = useMemo(() => data.rows.filter(row => {
    const matchesSearch = row.some(value => value.toLowerCase().includes(search.trim().toLowerCase()));
    const matchesStatus = status === "all" || row[row.length - 1] === status;
    return matchesSearch && matchesStatus;
  }), [data.rows, search, status]);

  return <main className="admin-shell">
    <aside className="admin-sidebar">
      <Link href="/" className="logo"><span className="logo-mark">B</span>BOOKESH</Link>
      <p className="admin-label">WORKSPACE</p>
      {nav.map(([href, icon, label]) => <Link key={href} href={href} className={(section === "tests" && href === "/admin/tests") || (section === "questions" && href === "/admin/questions") || (section === "students" && href === "/admin/students") || (section === "payments" && href === "/admin/payments") || (section === "reports" && href === "/admin/reports") ? "admin-active" : ""}>{icon} {label}</Link>)}
      <div className="admin-profile"><b>SA</b><span><strong>Super Admin</strong><small>Preview account</small></span></div>
    </aside>
    <section className="admin-main">
      <header className="admin-top"><div><small>ADMINISTRATION / {data.eyebrow}</small><h1>{data.title}</h1></div><Link href="/" className="btn btn-outline btn-small">View website ↗</Link></header>
      <div className="admin-notice">Preview interface — records shown here are illustrative sample content only. No student, payment or exam database is connected.</div>
      <p className="admin-description">{data.description}</p>
      <div className="admin-section-head"><div><small>WORKSPACE</small><h2>{data.title}</h2></div><button className="btn btn-primary btn-small" disabled title="Available after secure backend integration">+ Add new</button></div>
      <div className="admin-toolbar">
        <label className="admin-search"><span aria-hidden="true">⌕</span><input aria-label={"Search " + data.title} placeholder={"Search " + data.title.toLowerCase() + "..."} value={search} onChange={event => setSearch(event.target.value)} /></label>
        <label className="admin-filter"><span>Status</span><select value={status} onChange={event => setStatus(event.target.value)}><option value="all">All statuses</option>{statuses.map(value => <option key={value} value={value}>{value}</option>)}</select></label>
        <span className="admin-result-count">{filteredRows.length} of {data.rows.length} records</span>
      </div>
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{data.columns.map(column => <th key={column}>{column}</th>)}<th>ACTION</th></tr></thead><tbody>{filteredRows.map((row, index) => <tr key={index}>{row.map((value, cell) => <td key={cell}>{cell === row.length - 1 ? <span className={value === "Published" || value === "Reviewed" ? "admin-status published" : "admin-status"}>{value}</span> : cell === 0 ? <b>{value}</b> : value}</td>)}<td><span className="muted-action">Preview</span></td></tr>)}</tbody></table>
        {filteredRows.length === 0 && <div className="admin-empty"><strong>No matching records</strong><span>Try another search term or reset the status filter.</span><button className="btn btn-outline btn-small" onClick={() => { setSearch(""); setStatus("all"); }}>Clear filters</button></div>}
      </div>
      <div className="admin-footnote">Actions are disabled in this frontend preview. Authentication, role permissions, audit logging and data access must be enforced by the API.</div>
    </section>
  </main>;
}
