import Link from "next/link";
import { Building2, FileCheck2, Layers, PackageCheck, QrCode, ShieldCheck } from "lucide-react";

const FEATURES = [
  {
    icon: Layers,
    title: "Shared Medicine Catalogue",
    desc: "Normalized central medicine database with automated ingestion, duplicate detection, and variant-level clarity.",
  },
  {
    icon: PackageCheck,
    title: "Batch-Level Inventory",
    desc: "Track MRP, selling price, purchase cost, expiry dates, and immutable stock movements per pharmacy.",
  },
  {
    icon: FileCheck2,
    title: "Compliance Vault",
    desc: "Private storage for drug licences, GST certificates, and pharmacist registrations with expiry alerts.",
  },
  {
    icon: QrCode,
    title: "Public Store & QR Code",
    desc: "Every verified pharmacy gets a clean /store/[slug] web profile and scannable QR code.",
  },
  {
    icon: ShieldCheck,
    title: "Strict Tenant Isolation",
    desc: "Commercial pricing, purchase prices, and legal documents remain strictly private to each pharmacy.",
  },
  {
    icon: Building2,
    title: "Pan-India Ready",
    desc: "Configurable state-level compliance rules, GST/HSN taxation, and subscription-based SaaS tiers.",
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link href="/" className="text-xl font-bold tracking-tight text-teal-700">
            WebPharma
          </Link>
          <nav className="flex items-center gap-6 text-sm font-medium text-slate-600">
            <Link href="/pharmacies" className="hover:text-slate-900">
              Find Pharmacies
            </Link>
            <Link href="/pricing" className="hover:text-slate-900">
              Pricing
            </Link>
            <Link href="/login" className="hover:text-slate-900">
              Sign in
            </Link>
            <Link
              href="/register"
              className="rounded-lg bg-teal-700 px-4 py-2 text-white hover:bg-teal-800"
            >
              Register Pharmacy
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-20">
        <section className="mx-auto max-w-3xl text-center">
          <span className="inline-block rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            Pan-India Pharmacy SaaS Infrastructure
          </span>
          <h1 className="mt-6 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Digital infrastructure for independent pharmacies.
          </h1>
          <p className="mt-5 text-lg text-slate-600">
            Manage your compliance vault, batch-level inventory, pricing, and public store profile
            on top of a shared, normalized medicine intelligence catalogue.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link
              href="/register"
              className="rounded-lg bg-teal-700 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-teal-800"
            >
              Start Onboarding
            </Link>
            <Link
              href="/pricing"
              className="rounded-lg border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              View Plans
            </Link>
          </div>
        </section>

        <section className="mt-20 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
                <Icon className="h-5 w-5" />
              </div>
              <h2 className="mt-4 text-base font-semibold text-slate-900">{title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{desc}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
