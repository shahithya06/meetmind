"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AudioLines, CalendarDays, CheckSquare2, LayoutDashboard, Settings2, Sparkles, Upload } from "lucide-react";
import type { ReactNode } from "react";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/meetings", label: "Meetings", icon: CalendarDays },
  { href: "/assistant", label: "AI assistant", icon: Sparkles },
  { href: "/actions", label: "Action items", icon: CheckSquare2 },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const current = pathname.startsWith("/meetings/") ? "Meeting workspace" : pathname === "/upload" ? "Upload transcript" : links.find((link) => link.href === pathname)?.label ?? "Overview";
  return <div className="app-shell">
    <aside className="sidebar">
      <Link href="/" className="brand"><span className="brand-icon"><AudioLines size={19} /></span><span>meetmind</span><span className="brand-beta">BETA</span></Link>
      <nav className="primary-nav" aria-label="Main navigation">
        {links.map(({ href, label, icon: Icon }) => <Link key={href} href={href} className={`nav-link ${pathname === href || (href === "/meetings" && pathname.startsWith("/meetings/")) ? "selected" : ""}`}><Icon size={17} strokeWidth={1.8} /><span>{label}</span>{label === "Action items" && <span className="nav-count">4</span>}</Link>)}
      </nav>
      <Link href="/upload" className="nav-link sidebar-upload-link"><Upload size={17} strokeWidth={1.8} /><span>Upload transcript</span></Link>
      <div className="sidebar-spacer" />
      <div className="sidebar-bottom"><div className="profile"><div className="avatar avatar-violet">JD</div><div className="profile-name"><strong>Jordan Davis</strong><span>jordan@northstar.co</span></div></div></div>
    </aside>
    <main className="main-panel">
      <header className="topbar"><div className="breadcrumbs"><span className="crumb-current">{current}</span></div><div className="topbar-actions"><div className="avatar avatar-violet avatar-small">JD</div></div></header>
      <div className="content-area">{children}</div>
    </main>
  </div>;
}

export function PageHeading({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description?: string; action?: ReactNode }) {
  return <div className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{action && <div className="heading-action">{action}</div>}</div>;
}

export function PrimaryButton({ href, children, icon }: { href: string; children: ReactNode; icon?: ReactNode }) {
  return <Link className="button-primary" href={href}>{icon}{children}</Link>;
}

export function StatusPill({ status }: { status: string }) {
  const className = status.toLowerCase().replaceAll(" ", "-");
  return <span className={`status-pill status-${className}`}><span />{status}</span>;
}
