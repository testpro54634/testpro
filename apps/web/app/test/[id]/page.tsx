import Link from "next/link";
import { notFound } from "next/navigation";
import { Shell } from "../../../components/shell";
import { tests } from "../../../lib/data";

export function generateStaticParams() {
  return tests.map((test) => ({ id: test.id }));
}

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const test = tests.find((item) => item.id === id);
  if (!test) notFound();

  return (
    <Shell>
      <section className="test-detail-hero">
        <div className="container">
          <Link href="/exams" className="back-link">← Back to exams</Link>
          <div className="test-detail-kicker"><span className="free-tag">{test.tag} practice</span><span>BOOKESH TEST SERIES</span></div>
          <h1>{test.title}</h1>
          <p>{test.description}</p>
          <div className="test-detail-meta"><span>◷ {test.duration} minutes</span><span>▤ {test.questions} questions</span><span>◎ {test.marks} total marks</span><span>◉ English & Hindi UI</span></div>
        </div>
      </section>
      <section className="container test-detail-content">
        <div className="test-detail-main">
          <div className="test-detail-heading"><div><p className="eyebrow">TEST OVERVIEW</p><h2>Get ready for your practice session</h2></div><span className="test-preview-label">DEMO PREVIEW</span></div>
          <p className="test-detail-intro">This practice interface helps you get familiar with the BOOKESH computer-based test experience before attempting a live test.</p>
          <div className="test-detail-stats">
            <article><span className="test-stat-icon">▤</span><b>{test.questions}</b><small>Questions</small></article>
            <article><span className="test-stat-icon">◷</span><b>{test.duration} min</b><small>Time allowed</small></article>
            <article><span className="test-stat-icon">◎</span><b>{test.marks}</b><small>Maximum marks</small></article>
          </div>
          <div className="test-instructions">
            <h3>Before you start</h3>
            <ul>
              <li><span>01</span><p>Keep a stable internet connection and avoid refreshing the page during a real test.</p></li>
              <li><span>02</span><p>Read each question carefully and select the option you think is correct.</p></li>
              <li><span>03</span><p>Use the question palette to move between questions and review your responses.</p></li>
              <li><span>04</span><p>Check unanswered questions before submitting your practice attempt.</p></li>
            </ul>
          </div>
          <div className="test-demo-warning"><b>Preview mode</b><p>This is a five-question sample interface. The live question set, server timer, autosave, scoring and result history are not connected yet.</p></div>
          <Link href={"/exam-room/" + test.id} className="btn btn-primary test-start-cta">Start practice preview <span>→</span></Link>
        </div>
        <aside className="test-detail-aside">
          <div className="test-aside-top"><span className="test-aside-symbol">B</span><div><b>BOOKESH CBT</b><small>Computer-based test</small></div></div>
          <h3>Practice with confidence.</h3>
          <p>Get familiar with the question palette, language switch, review controls and submission flow.</p>
          <div className="test-aside-divider"></div>
          <div className="test-aside-row"><span>Test category</span><b>{test.exam}</b></div>
          <div className="test-aside-row"><span>Access</span><b>{test.tag}</b></div>
          <div className="test-aside-row"><span>Language</span><b>English / Hindi</b></div>
          <Link href="/register" className="test-aside-link">Create student account ↗</Link>
        </aside>
      </section>
    </Shell>
  );
}
