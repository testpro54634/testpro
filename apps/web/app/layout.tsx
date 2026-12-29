import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "BOOKESH | Exam Preparation Platform", template: "%s | BOOKESH" },
  description: "Prepare for competitive examinations with mock tests, practice sets and performance insights.",
  applicationName: "BOOKESH",
  metadataBase: new URL("https://www.bookesh.co"),
  openGraph: {
    title: "BOOKESH | Exam Preparation Platform",
    description: "Prepare smarter with structured exam practice and mock tests.",
    url: "https://www.bookesh.co",
    siteName: "BOOKESH",
    type: "website",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main-content">Skip to content</a>
        {children}
      </body>
    </html>
  );
}
