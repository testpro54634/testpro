import { Shell } from "../../components/shell";
import { ExamCatalogue } from "../../components/exam-catalogue";
import { exams } from "../../lib/data";

export const metadata = { title: "Explore Exams", description: "Browse competitive exam preparation categories and practice previews on BOOKESH." };

export default function Page() {
  return (
    <Shell>
      <section className="page-hero">
        <div className="container">
          <p className="eyebrow">EXAM CATEGORIES</p>
          <h1>Find the exam you’re <span>preparing for.</span></h1>
          <p>Explore preparation paths, mock tests and practice resources by exam category.</p>
        </div>
      </section>
      <section className="section container">
        <div className="notice-box">Catalogue preview: exam categories and sample resources are illustrative. Live test availability will come from the connected exam database.</div>
        <ExamCatalogue items={exams} />
      </section>
    </Shell>
  );
}
