"use client";
import Link from "next/link";
import { useState } from "react";

export function Header() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return (
    <header className="site-header">
      <div className="container nav-wrap">
        <Link href="/" className="logo" onClick={close} aria-label="BOOKESH home">
          <span className="logo-mark">B</span>BOOKESH
        </Link>
        <button
          className="menu-toggle"
          onClick={() => setOpen(value => !value)}
          aria-label={open ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={open}
          aria-controls="primary-navigation"
        >
          {open ? "×" : "☰"}
        </button>
        <nav id="primary-navigation" className={open ? "nav-links open" : "nav-links"} aria-label="Main navigation">
          <Link href="/exams" onClick={close}>Explore Exams</Link>
          <Link href="/#features" onClick={close}>Why BOOKESH</Link>
          <Link href="/#how-it-works" onClick={close}>How it works</Link>
          <Link href="/login" onClick={close}>Log in</Link>
          <Link href="/register" className="btn btn-primary btn-small" onClick={close}>Get Started</Link>
        </nav>
      </div>
    </header>
  );
}
