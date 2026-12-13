import "./shell.css";
import { Activity, Boxes, ChevronRight, LayoutDashboard, Menu, MessagesSquare, Plus, ScanLine, ScrollText, Workflow } from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router";
import type { Conversation } from "../../shared/contracts/agent";

const navigation = [
  { path: "/chat", label: "Chat", icon: MessagesSquare },
  { path: "/explorer", label: "Execution Explorer", icon: ScanLine },
  { path: "/architecture", label: "Architecture", icon: Workflow },
  { path: "/logs", label: "System Logs", icon: ScrollText },
  { path: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
];

export function AppShell({ conversations, children }: { conversations: Conversation[]; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  useEffect(() => { setOpen(false); }, [location.pathname]);

  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <header className="topbar"><div className="topbar-brand">
      <button type="button" className="icon-button mobile-menu" onClick={() => setOpen(!open)}
        aria-label="Toggle mobile navigation" aria-expanded={open} aria-controls="workspace-sidebar"><Menu size={23} /></button>
      <button type="button" className="icon-button desktop-menu" aria-label="Toggle navigation" aria-expanded={!collapsed} aria-controls="workspace-sidebar" onClick={() => setCollapsed(!collapsed)}><Menu size={23} /></button>
      <Link to="/" className="brand-link"><span className="brand-mark"><Boxes size={22} aria-hidden="true" /></span>
        <span><strong>Orchestrator</strong><small>Developer console</small></span></Link>
      </div><span className="topbar-context"><Activity size={15} aria-hidden="true" /> Local development <span className="topbar-separator">/</span> v0.1</span></header>
    <div className={"workspace" + (collapsed ? " workspace-collapsed" : "")}>
      <aside id="workspace-sidebar" className={"sidebar" + (open ? " sidebar-open" : "")}>
        <Link className="primary-button new-chat" to="/chat"><Plus size={19} aria-hidden="true" /> New chat</Link>
        <p className="nav-heading">WORKSPACE</p>
        <nav aria-label="Main navigation" className="navigation">{navigation.map(({ path, label, icon: Icon }) =>
          <NavLink key={path} to={path} className={({ isActive }) => isActive ? "nav-item nav-active" : "nav-item"}>
            <Icon size={19} aria-hidden="true" /><span>{label}</span><ChevronRight size={14} className="nav-chevron" aria-hidden="true" />
          </NavLink>)}</nav>
        <p className="nav-heading conversations-heading">CONVERSATIONS</p>
        <nav aria-label="Conversations" className="conversation-list">{conversations.map((item) =>
          <NavLink key={item.session_id} to={"/chat/" + item.session_id} className={({ isActive }) => isActive ? "conversation-link conversation-active" : "conversation-link"}>
            <MessagesSquare size={15} aria-hidden="true" /><span>{item.title}<small>{item.turns.length} {item.turns.length === 1 ? "turn" : "turns"}</small></span>
          </NavLink>)}</nav>
        <div className="sidebar-footer"><span className="demo-dot" /> Local session memory<small>React · FastAPI · Go</small></div>
      </aside>
      <main id="main-content" tabIndex={-1} className="main-content">{children}</main>
    </div>
  </div>;
}
