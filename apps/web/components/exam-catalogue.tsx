"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { exams } from "../lib/data";

type Exam = (typeof exams)[number];
const categories = ["All", "SSC", "Railway", "Banking", "UPSC", "State Exams"];

export function ExamCatalogue({ items }: { items: Exam[] }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");
  const filtered = useMemo(() => {
    const term = query.trim().toLocaleLowerCase();
    return items.filter(exam => {
      const matchesCategory = category === "All" || exam.category === category;
      const searchable = [exam.title, exam.subtitle, exam.category, exam.description].join(" ").toLocaleLowerCase();
      return matchesCategory && (!term || searchable.includes(term));
    });
  }, [items, query, category]);

  return (
    <>
      <div className="catalogue-tools">
        <label className="catalogue-search">
          <span aria-hidden="true">⌕</span>
          <input type="search" value={query} onChange={event => setQuery(event.target.value)}
            placeholder="Search exams, categories or subjects" aria-label="Search exams" />
          {query && <button type="button" onClick={() => setQuery("")} aria-label="Clear search">×</button>}
        </label>
        <div className="catalogue-filters" aria-label="Filter exams by category">
          {categories.map(item => (
            <button type="button" key={item} className={category === item ? "filter-chip active" : "filter-chip"}
              onClick={() => setCategory(item)} aria-pressed={category === item}>{item}</button>
          ))}
        </div>
      </div>
      <p className="catalogue-count" aria-live="polite">Showing {filtered.length} {filtered.length === 1 ? "exam" : "exams"}</p>
      {filtered.length ? (
        <div className="exam-grid exam-grid-all">
          {filtered.map(exam => (
            <Link href={"/exams/" + exam.slug} className="exam-tile" key={exam.slug}>
              <div className="exam-symbol" aria-hidden="true">{exam.icon}</div>
              <div><small>{exam.category}</small><h3>{exam.title}</h3><p>{exam.subtitle}</p><b>Explore preparation →</b></div>
            </Link>
          ))}
        </div>
      ) : (
        <div className="catalogue-empty">
          <span aria-hidden="true">⌕</span><h2>No matching exams found</h2>
          <p>Try another search term or choose a different category.</p>
          <button className="btn btn-outline" onClick={() => { setQuery(""); setCategory("All"); }}>Clear filters</button>
        </div>
      )}
    </>
  );
}
