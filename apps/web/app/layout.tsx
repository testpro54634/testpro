import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: { default: "BOOKESH | Exam Preparation Platform", template: "%s | BOOKESH" }, description: "Prepare for competitive examinations with mock tests, practice sets and performance insights." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
