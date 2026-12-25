"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowLeft, FileCheck2, Inbox, Shield } from "lucide-react";

const ADMIN_NAV = [
  { href: "/admin/dashboard", label: "Overview", icon: Shield },
  { href: "/admin/verification", label: "Compliance Queue", icon: FileCheck2 },
  { href: "/admin/submissions", label: "Catalogue Reviews", icon: Inbox },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="hidden w-64 flex-col border-r border-slate-200 bg-slate-900 text-slate-100 md:flex">
        <div className="border-b border-slate-800 px-6 py-4">
          <p className="text-lg font-bold text-white">WebPharma Admin</p>
          <p className="text-xs text-slate-400">Platform Governance</p>
        </div>
        <nav className="flex-1 space-y-1 p-4">
          {ADMIN_NAV.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${
                  active ? "bg-teal-700 text-white" : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-slate-800 p-4">
          <Link
            href="/dashboard"
            className="flex items-center gap-2 text-sm text-slate-300 hover:text-white"
          >
            <ArrowLeft className="h-4 w-4" /> Pharmacy Console
          </Link>
        </div>
      </aside>
      <main className="flex-1 p-6 md:p-8">{children}</main>
    </div>
  );
}
