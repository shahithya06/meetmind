import type { Metadata } from "next";
import { AppShell } from "@/components/app-shell";
import "@fontsource-variable/inter";
import "./globals.css";

export const metadata: Metadata = {
  title: "MeetMind · Meeting intelligence",
  description: "Your team’s meetings, made useful.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><AppShell>{children}</AppShell></body></html>;
}
