import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Bell,
  Camera,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  MapPinned,
  Menu,
  MoreHorizontal,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import { Avatar } from '@/components/ui';
import type { Case } from '@/data/types';
import { api } from '@/services/api';

const workspaceNav = [
  { label: 'Overview', to: '/officer/dashboard', icon: Activity },
  { label: 'Cases', to: '/officer/cases', icon: ClipboardList },
  { label: 'AI Matches', to: '/officer/matches', icon: Sparkles },
  { label: 'Map intelligence', to: '/officer/map', icon: MapPinned },
  { label: 'Surveillance', to: '/officer/surveillance', icon: Camera },
  { label: 'Analytics', to: '/officer/analytics', icon: Activity },
];
const manageNav = [
  { label: 'Notifications', to: '/officer/notifications', icon: Bell },
  { label: 'Profile & preferences', to: '/officer/profile', icon: Settings },
];

type CurrentOfficer = {
  first_name?: string;
  last_name?: string;
  officer_id?: string;
  role?: string;
};

export function PublicNav() {
  const [menuOpen, setMenuOpen] = useState(false);
  return (
    <header className="public-nav">
      <Link className="brand" to="/" onClick={() => setMenuOpen(false)}>
        <span className="brand-mark">
          <ShieldCheck size={17} />
        </span>
        <span>
          Face<span>Link</span>
        </span>
      </Link>
      <nav className={menuOpen ? 'nav-open' : ''}>
        <a href="#how-it-works" onClick={() => setMenuOpen(false)}>
          How it works
        </a>
        <a href="#features" onClick={() => setMenuOpen(false)}>
          About FaceLink
        </a>
        <Link to="/report" onClick={() => setMenuOpen(false)}>
          Report a sighting
        </Link>
        <Link to="/officer/login" className="mobile-nav-login" onClick={() => setMenuOpen(false)}>
          Officer login <ArrowRight size={15} />
        </Link>
      </nav>
      <div className="nav-actions">
        <Link to="/officer/login" className="nav-login">
          Officer login <ArrowRight size={15} />
        </Link>
        <button
          className="nav-menu-button"
          aria-label="Toggle navigation"
          onClick={() => setMenuOpen((value) => !value)}
        >
          {menuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
    </header>
  );
}

export function OfficerShell() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const [officer, setOfficer] = useState<CurrentOfficer | null>(null);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    const refreshSidebarState = () => {
      Promise.allSettled([api.auth.me(), api.notifications.unreadCount()])
        .then(([officerResult, notificationsResult]) => {
          if (!active) return;
          if (officerResult.status === 'fulfilled') setOfficer(officerResult.value);
          if (notificationsResult.status === 'fulfilled') {
            setUnreadCount(Number(notificationsResult.value.count || 0));
          }
        })
        .catch(() => {
          if (active) setUnreadCount(0);
        });
    };

    refreshSidebarState();
    const handleNotificationRefresh = () => refreshSidebarState();
    window.addEventListener('facelink:refresh-unread', handleNotificationRefresh);

    return () => {
      active = false;
      window.removeEventListener('facelink:refresh-unread', handleNotificationRefresh);
    };
  }, []);

  const officerName =
    [officer?.first_name, officer?.last_name].filter(Boolean).join(' ') || 'Officer';
  const officerRole = officer?.role?.replaceAll('_', ' ') || 'Authorized officer';
  const officerDetail = officer?.officer_id
    ? `${officerRole} · ${officer.officer_id}`
    : officerRole;

  return (
    <div className="app-shell">
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="drawer-backdrop"
            onClick={() => setOpen(false)}
          />
        )}
      </AnimatePresence>
      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
        <div className="sidebar-top">
          <Link className="brand" to="/officer/dashboard">
            <span className="brand-mark">
              <ShieldCheck size={17} />
            </span>
            <span>
              Face<span>Link</span>
            </span>
          </Link>
          <button className="mobile-close" onClick={() => setOpen(false)}>
            <X size={18} />
          </button>
        </div>
        <div className="nav-group">
          <small className="nav-label">Workspace</small>
          {workspaceNav.map(({ label, to, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) => `side-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={17} />
              <span>{label}</span>
            </NavLink>
          ))}
        </div>
        <div className="nav-group">
          <small className="nav-label">Manage</small>
          {manageNav.map(({ label, to, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) => `side-link ${isActive ? 'active' : ''}`}
            >
              <Icon size={17} />
              <span>{label}</span>
              {label === 'Notifications' && unreadCount > 0 && (
                <span className="nav-count alert">{unreadCount > 99 ? '99+' : unreadCount}</span>
              )}
            </NavLink>
          ))}
        </div>
        <div className="sidebar-bottom">
          <Link to="/report" className="side-help">
            <CircleHelp size={17} />
            <span>Help centre</span>
          </Link>
          <div className="officer-card">
            <Avatar name={officerName} />
            <div>
              <strong>{officerName}</strong>
              <small>{officerDetail}</small>
            </div>
            <MoreHorizontal size={16} />
          </div>
        </div>
      </aside>
      <div className="shell-content">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setOpen(true)}>
            <Menu size={20} />
          </button>
          <div className="breadcrumbs">
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>
              {location.pathname.includes('dashboard')
                ? 'Overview'
                : location.pathname.split('/').filter(Boolean).pop()?.replaceAll('-', ' ')}
            </strong>
          </div>
          <div className="topbar-actions">
            <button className="topbar-icon">
              <Search size={18} />
            </button>
            <Link
              to="/officer/notifications"
              className={`topbar-icon ${unreadCount > 0 ? 'notification-dot' : ''}`}
            >
              <Bell size={18} />
            </Link>
            <div className="topbar-user">
              <Avatar name={officerName} size="sm" />
              <span>{officerName}</span>
              <ChevronDown size={14} />
            </div>
          </div>
        </header>
        <main className="workspace">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export function CaseTable({ rows }: { rows: Case[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Case</th>
            <th>Location</th>
            <th>Last seen</th>
            <th>Status</th>
            <th>Updated</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {rows.map((item) => (
            <tr key={item.id}>
              <td>
                <div className="person-cell">
                  <Avatar src={item.image} name={item.name} />
                  <span>
                    <strong>{item.name}</strong>
                    <small>
                      {item.id} · {item.age} years
                    </small>
                  </span>
                </div>
              </td>
              <td>{item.city}</td>
              <td>{item.lastSeen}</td>
              <td>
                <span className={`badge badge-${item.status.toLowerCase().replaceAll(' ', '-')}`}>
                  {item.status}
                </span>
              </td>
              <td>{item.updated}</td>
              <td>
                <Link to={`/officer/cases/${item.id}`} className="row-arrow">
                  <ChevronRight size={16} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export type TimelineEntry = {
  timestamp: string;
  title: string;
  description: string;
  tone?: 'teal' | 'blue' | 'gray';
};

export function Timeline({ entries }: { entries: TimelineEntry[] }) {
  return (
    <div className="timeline">
      {entries.map((entry) => (
        <div key={`${entry.timestamp}-${entry.title}`}>
          <span className={`timeline-dot ${entry.tone || 'gray'}`} />
          <small>{entry.timestamp}</small>
          <strong>{entry.title}</strong>
          <p>{entry.description}</p>
        </div>
      ))}
    </div>
  );
}

export function FormSection({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div className="form-section">
      <h2>{title}</h2>
      <p>{description}</p>
      <div className="section-fields">{children}</div>
    </div>
  );
}
