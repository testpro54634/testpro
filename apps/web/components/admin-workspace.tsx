"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

type Section = "tests" | "questions" | "students" | "payments" | "reports";
type Profile = { id: string; email: string; full_name: string; role: string };
type Exam = { id: string; title: string; category: string };
type TestRow = { id: string; title: string; exam_id: string; status: string; question_count: number; duration_minutes: number; total_marks: number; is_paid: boolean; result_release_mode?: "immediate" | "scheduled" | "manual"; result_release_at?: string | null; results_published?: boolean; answer_key_visible?: boolean; explanations_visible?: boolean };
type QuestionRow = { id: string; exam_id: string; prompt: Record<string, string>; subject: string; topic: string; language: string; difficulty: string; version: number; is_active: boolean; options?: {id:string;en?:string;hi?:string}[]; correct_option_ids?: string[]; question_type?: string; explanation?: Record<string,string> };
type Row = Record<string, string>;

const API = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");
const configs: Record<Section, { title: string; eyebrow: string; description: string; columns: string[] }> = {
  tests: { title: "Test management", eyebrow: "CONTENT / TESTS", description: "Create test drafts, add questions and publish approved tests.", columns: ["TEST NAME", "EXAM ID", "QUESTIONS", "DURATION", "STATUS"] },
  questions: { title: "Question bank", eyebrow: "CONTENT / QUESTION BANK", description: "Create and review bilingual questions, subjects, topics and revisions.", columns: ["QUESTION", "SUBJECT", "TOPIC", "LANGUAGE", "VERSION", "STATUS"] },
  students: { title: "Students", eyebrow: "PEOPLE / STUDENTS", description: "Search student accounts and review email verification and account status.", columns: ["STUDENT", "EMAIL", "JOINED", "STATUS"] },
  payments: { title: "Payments", eyebrow: "FINANCE / PAYMENTS", description: "Verified orders, refunds and reconciliation will appear after payment integration.", columns: ["ORDER", "STUDENT", "AMOUNT", "STATUS"] },
  reports: { title: "Reports & analytics", eyebrow: "INSIGHTS / REPORTS", description: "Live learning activity and test performance summaries from submitted attempts.", columns: ["METRIC", "VALUE", "DETAIL"] }
};
const nav: [string, string, string][] = [["/admin", "▦", "Overview"], ["/admin/tests", "▤", "Test management"], ["/admin/questions", "◈", "Question bank"], ["/admin/students", "♙", "Students"], ["/admin/payments", "▣", "Payments"], ["/admin/reports", "◷", "Reports"]];

export function AdminWorkspace({ section }: { section: Section }) {
  const config = configs[section];
  const [profile, setProfile] = useState<Profile | null>(null);
  const [authState, setAuthState] = useState<"checking" | "signed-in" | "signed-out" | "unavailable">("checking");
  const [rows, setRows] = useState<Row[]>([]);
  const [tests, setTests] = useState<TestRow[]>([]);
  const [editingTestId, setEditingTestId] = useState("");
  const [questions, setQuestions] = useState<QuestionRow[]>([]);
  const [exams, setExams] = useState<Exam[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [busyId, setBusyId] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingQuestionId, setEditingQuestionId] = useState("");
  const [revisionHistory, setRevisionHistory] = useState<{version:number;created_at:string}[]>([]);
  const [examId, setExamId] = useState("");
  const [title, setTitle] = useState("");
  const [duration, setDuration] = useState("60");
  const [totalMarks, setTotalMarks] = useState("100");
  const [negativeMarks, setNegativeMarks] = useState("0");
  const [resultReleaseMode, setResultReleaseMode] = useState<"immediate" | "scheduled" | "manual">("immediate");
  const [resultReleaseAt, setResultReleaseAt] = useState("");
  const [answerKeyVisible, setAnswerKeyVisible] = useState(true);
  const [explanationsVisible, setExplanationsVisible] = useState(true);
  const [attemptLimit, setAttemptLimit] = useState("");
  const [availableFrom, setAvailableFrom] = useState("");
  const [availableUntil, setAvailableUntil] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [promptEn, setPromptEn] = useState("");
  const [promptHi, setPromptHi] = useState("");
  const [subject, setSubject] = useState("");
  const [topic, setTopic] = useState("");
  const [optionA, setOptionA] = useState("");
  const [optionB, setOptionB] = useState("");
  const [optionC, setOptionC] = useState("");
  const [optionD, setOptionD] = useState("");
  const [correct, setCorrect] = useState("a");
  const [difficulty, setDifficulty] = useState("medium");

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
      const examResponse = await fetch(API + "/catalog/exams", { credentials: "include", cache: "no-store" });
      if (examResponse.ok) {
        const examData = await examResponse.json() as Exam[];
        setExams(examData);
        if (!examId && examData[0]) setExamId(examData[0].id);
      }
      if (section === "tests" || section === "questions") {
        const [response, questionResponse] = await Promise.all([
          fetch(API + (section === "tests" ? "/admin/tests" : "/admin/questions?active=true&limit=100"), { credentials: "include", cache: "no-store" }),
          fetch(API + "/admin/questions?active=true&limit=100", { credentials: "include", cache: "no-store" })
        ]);
        if (!response.ok) throw new Error("The admin data could not be loaded. Check API access and permissions.");
        const data = await response.json();
        if (section === "tests") setTests(data as TestRow[]);
        const qData = questionResponse.ok ? await questionResponse.json() as QuestionRow[] : [];
        setQuestions(qData);
        const mapped: Row[] = section === "tests"
          ? (data as TestRow[]).map(item => ({ id: item.id, name: item.title, exam: item.exam_id, questions: String(item.question_count), duration: item.duration_minutes + " min", status: item.status, release: item.result_release_mode || "immediate", released: String(Boolean(item.results_published)) }))
          : (data as QuestionRow[]).map(item => ({ id: item.id, name: item.prompt?.en || item.prompt?.hi || "Question " + item.id.slice(0, 8), subject: item.subject, topic: item.topic, language: item.language, version: "v" + item.version, status: item.is_active ? "Active" : "Archived" }));
        setRows(mapped);
      } else if (section === "students") {
        const response = await fetch(API + "/admin/students?limit=100", { credentials: "include", cache: "no-store" });
        if (!response.ok) throw new Error("Student records could not be loaded.");
        const data = await response.json() as {id:string;full_name:string;email:string;email_verified:boolean;is_active:boolean;created_at:string}[];
        setRows(data.map(item => ({id:item.id,name:item.full_name,email:item.email,joined:new Date(item.created_at).toLocaleDateString(),status:item.is_active ? (item.email_verified ? "Verified" : "Unverified") : "Inactive"})));
      } else if (section === "reports") {
        const response = await fetch(API + "/admin/reports/overview", { credentials: "include", cache: "no-store" });
        if (!response.ok) throw new Error("Report summary could not be loaded.");
        const data = await response.json() as {students_total:number;tests_total:number;tests_published:number;attempts_total:number;attempts_completed:number;average_score:number|null};
        setRows([
          {id:"students",name:"Student accounts",questions:String(data.students_total),status:"Registered"},
          {id:"tests",name:"Tests created",questions:String(data.tests_total),status:data.tests_published+" published"},
          {id:"attempts",name:"Attempts started",questions:String(data.attempts_total),status:data.attempts_completed+" completed"},
          {id:"average",name:"Average score",questions:data.average_score === null ? "—" : String(data.average_score),status:"Submitted attempts"}
        ]);
      } else { setRows([]); }
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Something went wrong.");
    } finally { setLoading(false); }
  }, [section]);

  useEffect(() => { void load(); }, [load]);

  const filtered = useMemo(() => rows.filter(row =>
    Object.values(row).some(value => value.toLowerCase().includes(search.trim().toLowerCase())) &&
    (status === "all" || row.status === status)), [rows, search, status]);
  const statuses = useMemo(() => Array.from(new Set(rows.map(row => row.status))), [rows, search]);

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

  async function publishResults(id: string) {
    setBusyId(id); setMessage("");
    try {
      const response = await fetch(API + "/admin/tests/" + id + "/publish-results", { method:"POST", credentials:"include" });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Results could not be published.");
      setMessage("Results published successfully."); await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Result publication failed."); }
    finally { setBusyId(""); }
  }

  async function createQuestion(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusyId("create"); setMessage("");
    try {
      const options = [{id:"a",en:optionA},{id:"b",en:optionB},{id:"c",en:optionC},{id:"d",en:optionD}].filter(item => item.en.trim());
      const response = await fetch(API + (editingQuestionId ? "/admin/questions/" + editingQuestionId : "/admin/questions"), { method:editingQuestionId ? "PUT" : "POST", credentials:"include", headers:{"Content-Type":"application/json"}, body:JSON.stringify({
        exam_id:examId, question_type:"single_choice", language:promptHi.trim() ? "bilingual" : "en",
        prompt:{en:promptEn,...(promptHi.trim()?{hi:promptHi}:{})}, options, correct_option_ids:[correct],
        subject, topic, difficulty
      })});
      const body = await response.json().catch(()=>({}));
      if (!response.ok) throw new Error(body.detail || "Question could not be created.");
      setMessage(editingQuestionId ? "Question updated. A new immutable revision was saved." : "Question saved to the question bank."); setShowForm(false); setEditingQuestionId("");
      setPromptEn("");setPromptHi("");setSubject("");setTopic("");setOptionA("");setOptionB("");setOptionC("");setOptionD("");setRevisionHistory([]);
      await load();
    } catch(error) { setMessage(error instanceof Error ? error.message : "Question creation failed."); }
    finally { setBusyId(""); }
  }

  function beginQuestionEdit(question: QuestionRow) {
    setEditingQuestionId(question.id); setPromptEn(question.prompt?.en || ""); setPromptHi(question.prompt?.hi || "");
    setSubject(question.subject); setTopic(question.topic); setDifficulty(question.difficulty);
    const options = question.options || [];
    setOptionA(options.find(item=>item.id==="a")?.en || options[0]?.en || "");
    setOptionB(options.find(item=>item.id==="b")?.en || options[1]?.en || "");
    setOptionC(options.find(item=>item.id==="c")?.en || options[2]?.en || "");
    setOptionD(options.find(item=>item.id==="d")?.en || options[3]?.en || "");
    setCorrect(question.correct_option_ids?.[0] || "a"); setShowForm(true); setMessage("");
  }

  async function viewRevisions(id: string) {
    setBusyId(id); setMessage("");
    try {
      const response = await fetch(API + "/admin/questions/" + id + "/revisions", {credentials:"include",cache:"no-store"});
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Revision history could not be loaded.");
      setRevisionHistory(data.map((item:{version:number;created_at:string})=>item));
      setMessage("Revision history for question " + id.slice(0,8) + " is shown below.");
    } catch(error) { setMessage(error instanceof Error ? error.message : "Could not load revisions."); }
    finally { setBusyId(""); }
  }

  function beginTestEdit(id: string) {
    const test = tests.find(item => item.id === id);
    if (!test) return;
    setEditingTestId(id);
    setResultReleaseMode(test.result_release_mode || "immediate");
    const releaseDate = test.result_release_at ? new Date(test.result_release_at) : null;
    setResultReleaseAt(releaseDate ? new Date(releaseDate.getTime() - releaseDate.getTimezoneOffset() * 60000).toISOString().slice(0, 16) : "");
    setAnswerKeyVisible(test.answer_key_visible ?? true);
    setExplanationsVisible(test.explanations_visible ?? true);
    setShowForm(true);
    setMessage("");
  }

  async function createTest(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusyId("create"); setMessage("");
    try {
      if (editingTestId) {
        const response = await fetch(API + "/admin/tests/" + editingTestId + "/result-settings", {
          method: "PATCH", credentials: "include", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            result_release_mode: resultReleaseMode,
            result_release_at: resultReleaseMode === "scheduled" && resultReleaseAt ? new Date(resultReleaseAt).toISOString() : null,
            answer_key_visible: answerKeyVisible,
            explanations_visible: explanationsVisible
          })
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(body.detail || "Result settings could not be saved.");
        setMessage("Result-release settings updated.");
        setEditingTestId(""); setShowForm(false);
        await load();
        return;
      }
      if (!selectedIds.length) throw new Error("Select at least one question.");
      const response = await fetch(API + "/admin/tests", { method:"POST", credentials:"include", headers:{"Content-Type":"application/json"}, body:JSON.stringify({
        exam_id:examId, title, duration_minutes:Number(duration), total_marks:Number(totalMarks),
        negative_marking:Number(negativeMarks), attempt_limit:attemptLimit ? Number(attemptLimit) : null,
        result_release_mode:resultReleaseMode,
        result_release_at:resultReleaseMode==="scheduled" && resultReleaseAt ? new Date(resultReleaseAt).toISOString() : null,
        answer_key_visible:answerKeyVisible, explanations_visible:explanationsVisible,
        available_from:availableFrom ? new Date(availableFrom).toISOString() : null, available_until:availableUntil ? new Date(availableUntil).toISOString() : null,
        questions:(()=>{const cents=Math.round(Number(totalMarks)*100);const base=Math.floor(cents/selectedIds.length);const remainder=cents%selectedIds.length;return selectedIds.map((question_id,index)=>({question_id,position:index+1,marks:(base+(index<remainder?1:0))/100,negative_marks:Number(negativeMarks)}));})()
      })});
      const body = await response.json().catch(()=>({}));
      if (!response.ok) throw new Error(body.detail || "Test draft could not be created.");
      setMessage("Test draft created. Review it and publish when ready."); setShowForm(false);setTitle("");setSelectedIds([]);
      await load();
    } catch(error) { setMessage(error instanceof Error ? error.message : "Test creation failed."); }
    finally { setBusyId(""); }
  }

  const canCreate = authState === "signed-in" && (section === "tests" || section === "questions");
  const eligibleQuestions = questions.filter(item => item.is_active && (!examId || rows.length >= 0) && item.exam_id === examId);
  const optionFields: { letter: string; value: string; setValue: (value: string) => void }[] = [
    { letter: "A", value: optionA, setValue: setOptionA },
    { letter: "B", value: optionB, setValue: setOptionB },
    { letter: "C", value: optionC, setValue: setOptionC },
    { letter: "D", value: optionD, setValue: setOptionD },
  ];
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
      <div className="admin-section-head"><div><small>WORKSPACE</small><h2>{config.title}</h2></div>{canCreate && <button className="btn btn-primary btn-small" onClick={()=>{setShowForm(value=>{if(value)setEditingTestId("");return !value;});}}>{showForm ? "Close form" : section==="questions" ? "+ Add question" : "+ Create test"}</button>}</div>
      {showForm && section==="questions" && <form className="admin-create-form" onSubmit={createQuestion}>
        <h3>{editingQuestionId ? "Edit question" : "New question"}</h3>
        <div className="admin-form-grid"><label>Exam<select required value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(exam=><option key={exam.id} value={exam.id}>{exam.title}</option>)}</select></label><label>Subject<input required value={subject} onChange={e=>setSubject(e.target.value)} placeholder="General Knowledge"/></label><label>Topic<input required value={topic} onChange={e=>setTopic(e.target.value)} placeholder="Indian Polity"/></label><label>Difficulty<select value={difficulty} onChange={e=>setDifficulty(e.target.value)}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></label></div>
        <label>Question (English)<textarea required value={promptEn} onChange={e=>setPromptEn(e.target.value)} rows={2}/></label><label>Question (Hindi, optional)<textarea value={promptHi} onChange={e=>setPromptHi(e.target.value)} rows={2}/></label>
        <div className="admin-form-grid">{optionFields.map(field=><label key={field.letter}>Option {field.letter}<input required value={field.value} onChange={e=>field.setValue(e.target.value)}/></label>)}</div>
        <label>Correct answer<select value={correct} onChange={e=>setCorrect(e.target.value)}><option value="a">Option A</option><option value="b">Option B</option><option value="c">Option C</option><option value="d">Option D</option></select></label>
        <button className="btn btn-primary" disabled={busyId==="create" || !examId}>{busyId==="create"?"Saving…":editingQuestionId ? "Save revision" : "Save question"}</button>
      </form>}
      {showForm && section==="tests" && <form className="admin-create-form" onSubmit={createTest}>
        <h3>{editingTestId ? "Edit result-release settings" : "Create test draft"}</h3>{!editingTestId && <><div className="admin-form-grid"><label>Exam<select required value={examId} onChange={e=>{setExamId(e.target.value);setSelectedIds([]);}}>{exams.map(exam=><option key={exam.id} value={exam.id}>{exam.title}</option>)}</select></label><label>Test title<input required minLength={3} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>Duration (minutes)<input required type="number" min="1" max="600" value={duration} onChange={e=>setDuration(e.target.value)}/></label><label>Total marks<input required type="number" min="0" step="0.01" value={totalMarks} onChange={e=>setTotalMarks(e.target.value)}/></label></div>
        <div className="admin-form-grid"><label>Negative marks per incorrect answer (e.g. 0.50)<input type="number" min="0" step="0.01" value={negativeMarks} onChange={e=>setNegativeMarks(e.target.value)}/></label><label>Attempt limit (blank = unlimited)<input type="number" min="1" value={attemptLimit} onChange={e=>setAttemptLimit(e.target.value)}/></label><label>Available from (optional)<input type="datetime-local" value={availableFrom} onChange={e=>setAvailableFrom(e.target.value)}/></label><label>Available until (optional)<input type="datetime-local" value={availableUntil} onChange={e=>setAvailableUntil(e.target.value)}/></label></div></>}<div className="admin-form-grid"><label>Result release<select value={resultReleaseMode} onChange={e=>setResultReleaseMode(e.target.value as "immediate"|"scheduled"|"manual")}><option value="immediate">Immediately after submission</option><option value="scheduled">At scheduled date/time</option><option value="manual">Manual publication by admin</option></select></label>{resultReleaseMode==="scheduled"&&<label>Result release date/time<input required type="datetime-local" value={resultReleaseAt} onChange={e=>setResultReleaseAt(e.target.value)}/></label>}</div><div className="admin-form-grid"><label><input type="checkbox" checked={answerKeyVisible} onChange={e=>setAnswerKeyVisible(e.target.checked)}/> Show answer key after release</label><label><input type="checkbox" checked={explanationsVisible} onChange={e=>setExplanationsVisible(e.target.checked)}/> Show explanations after release</label></div>{!editingTestId && <><p className="admin-form-hint">Choose active questions. Marks are currently distributed equally; negative marks, attempt limit and availability window are stored in the test settings.</p>
        <div className="admin-question-picker"><strong>Questions ({selectedIds.length} selected)</strong>{eligibleQuestions.length===0?<p>No active questions found for this exam. Add questions first.</p>:eligibleQuestions.map(question=><label key={question.id}><input type="checkbox" checked={selectedIds.includes(question.id)} onChange={e=>setSelectedIds(ids=>e.target.checked?[...ids,question.id]:ids.filter(id=>id!==question.id))}/><span>{question.prompt.en||question.prompt.hi||question.id} <small>{question.subject} · {question.topic}</small></span></label>)}</div></>}
        <button className="btn btn-primary" disabled={busyId==="create" || (!editingTestId && (!examId || !selectedIds.length)) || (resultReleaseMode==="scheduled" && !resultReleaseAt)}>{busyId==="create"?"Saving…":editingTestId ? "Save result settings" : "Create draft"}</button>
      </form>}
      <div className="admin-toolbar">
        <label className="admin-search"><span aria-hidden="true">⌕</span><input aria-label={"Search " + config.title} placeholder={"Search " + config.title.toLowerCase() + "..."} value={search} onChange={event => setSearch(event.target.value)} /></label>
        <label className="admin-filter"><span>Status</span><select value={status} onChange={event => setStatus(event.target.value)}><option value="all">All statuses</option>{statuses.map(value => <option key={value} value={value}>{value}</option>)}</select></label>
        <span className="admin-result-count">{loading ? "Loading…" : filtered.length + " of " + rows.length + " records"}</span>
      </div>
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{config.columns.map(column => <th key={column}>{column}</th>)}<th>ACTION</th></tr></thead><tbody>
        {filtered.map(row => <tr key={row.id}>{(section === "tests" ? [row.name,row.exam,row.questions,row.duration,row.status] : section === "questions" ? [row.name,row.subject,row.topic,row.language,row.version,row.status] : section === "students" ? [row.name,row.email,row.joined,row.status] : [row.name,row.questions,row.status]).map((value,index)=><td key={index}>{(section === "tests" && index === 4) || (section === "questions" && index === 5) || (section === "students" && index === 3) ? <span className={"admin-status " + (["published","Active","Verified","Registered"].includes(value) ? "published" : "")}>{value}</span> : index === 0 ? <b title={value}>{value.length > 68 ? value.slice(0,68) + "…" : value}</b> : value}</td>)}<td>{section === "tests" && authState === "signed-in" ? <span className="admin-row-actions">{row.status !== "published" && <button className="admin-action-button" disabled={busyId === row.id} onClick={() => void publish(row.id)}>{busyId === row.id ? "Publishing…" : "Publish test"}</button>}<button className="admin-action-button" disabled={busyId===row.id} onClick={()=>beginTestEdit(row.id)}>Edit results</button>{row.status === "published" && row.release === "manual" && row.released !== "true" && <button className="admin-action-button" disabled={busyId===row.id} onClick={() => void publishResults(row.id)}>Publish results</button>}</span> : section === "questions" && authState === "signed-in" ? <span className="admin-row-actions"><button className="admin-action-button" onClick={()=>{const item=questions.find(question=>question.id===row.id);if(item)beginQuestionEdit(item);}}>Edit</button><button className="admin-action-button" disabled={busyId===row.id} onClick={()=>void viewRevisions(row.id)}>Revisions</button></span> : <span className="muted-action">—</span>}</td></tr>)}
      </tbody></table>
      {!loading && filtered.length === 0 && <div className="admin-empty"><strong>{rows.length ? "No matching records" : "No live records available"}</strong><span>{section === "tests" || section === "questions" || section === "students" || section === "reports" ? "Data is loaded from the authenticated BOOKESH API." : "Payment management is intentionally not included in this development phase."}</span><button className="btn btn-outline btn-small" onClick={() => {setSearch("");setStatus("all");}}>Clear filters</button></div>}
      </div>
      {revisionHistory.length > 0 && <div className="admin-notice"><strong>Question revision history:</strong> {revisionHistory.map(item=>"v"+item.version+" · "+new Date(item.created_at).toLocaleString()).join("  |  ")}</div>}
      <div className="admin-footnote">All admin data requests use the authenticated API session. Server-side role and resource permissions remain authoritative.</div>
    </section>
  </main>;
}
