"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");

export default function Admin() {
  const [counts, setCounts] = useState({ tests: "—", questions: "—" });
  const [state, setState] = useState("Checking admin API…");
  useEffect(() => {
    if (!API) { setState("API connection not configured — preview mode"); return; }
    let active = true;
    async function load() {
      try {
        const me = await fetch(API + "/auth/me", { credentials: "include", cache: "no-store" });
        if (!me.ok) { if (active) setState("Sign in with an admin account to load live dashboard data."); return; }
        const user = await me.json();
        if (user.role !== "super_admin" && user.role !== "exam_manager") { if (active) setState("This account does not have admin access."); return; }
        const [tests, questions] = await Promise.all([
          fetch(API + "/admin/tests", { credentials: "include", cache: "no-store" }),
          fetch(API + "/admin/questions?active=true&limit=100", { credentials: "include", cache: "no-store" })
        ]);
        if (!tests.ok || !questions.ok) throw new Error();
        const [testRows, questionRows] = await Promise.all([tests.json(), questions.json()]);
        if (active) { setCounts({ tests: String(testRows.length), questions: String(questionRows.length) }); setState("Live admin data · " + user.full_name); }
      } catch { if (active) setState("API data could not be loaded. Check the API connection and permissions."); }
    }
    void load();
    return () => { active = false; };
  }, []);
  return <main className="admin-shell">
    <aside className="admin-sidebar"><Link href="/" className="logo"><span className="logo-mark">B</span>BOOKESH</Link><p className="admin-label">WORKSPACE</p><Link href="/admin" className="admin-active">▦ Overview</Link><Link href="/admin/tests">▤ Test management</Link><Link href="/admin/questions">◈ Question bank</Link><Link href="/admin/students">♙ Students</Link><Link href="/admin/payments">▣ Payments</Link><Link href="/admin/reports">◷ Reports</Link><div className="admin-profile"><b>AD</b><span><strong>Admin workspace</strong><small>BOOKESH</small></span></div></aside>
    <section className="admin-main"><header className="admin-top"><div><small>ADMINISTRATION / OVERVIEW</small><h1>Dashboard</h1></div><Link href="/" className="btn btn-outline btn-small">View website ↗</Link></header>
      <div className="admin-notice">{state}</div>
      <div className="admin-stats"><article><small>TOTAL STUDENTS</small><b>—</b><span>Student admin API pending</span></article><article><small>TESTS</small><b>{counts.tests}</b><span>From admin API when connected</span></article><article><small>ACTIVE QUESTIONS</small><b>{counts.questions}</b><span>First 100 returned by API</span></article><article><small>REVENUE</small><b>—</b><span>Payment integration pending</span></article></div>
      <div className="admin-section-head"><div><small>CONTENT MANAGEMENT</small><h2>Admin modules</h2></div></div>
      <div className="admin-module-grid"><Link href="/admin/tests"><b>Test management</b><span>View tests and publish eligible drafts</span><strong>Open module →</strong></Link><Link href="/admin/questions"><b>Question bank</b><span>Review questions and version history</span><strong>Open module →</strong></Link><Link href="/admin/students"><b>Students</b><span>Student administration endpoint pending</span><strong>Open module →</strong></Link><Link href="/admin/payments"><b>Payments</b><span>Razorpay integration pending</span><strong>Open module →</strong></Link><Link href="/admin/reports"><b>Reports</b><span>Verified reporting endpoints pending</span><strong>Open module →</strong></Link></div>
      <div className="admin-footnote">This dashboard does not display fabricated student or revenue metrics. API authentication and server-side RBAC are required for live data.</div>
    </section>
  </main>;
}
