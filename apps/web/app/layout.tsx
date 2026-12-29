import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "BOOKESH | Online Examination", description: "Practice, prepare and assess with BOOKESH." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
