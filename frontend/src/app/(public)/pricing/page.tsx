import Link from "next/link";
import { Check } from "lucide-react";

const PLANS = [
  {
    name: "Starter",
    price: "₹499",
    desc: "Digital profile, compliance vault, and core inventory for small pharmacies.",
    features: ["Up to 100 medicine listings", "1 staff member", "Public store & QR code", "Batch & expiry tracking"],
  },
  {
    name: "Professional",
    price: "₹1,499",
    desc: "Expanded catalogue capacity, bulk Excel import, and team roles.",
    featured: true,
    features: ["Up to 2,000 medicine listings", "5 staff members", "Bulk Excel/CSV import", "GST calculation & alerts"],
  },
  {
    name: "Business",
    price: "₹2,999",
    desc: "High-volume inventory, priority support, and advanced reporting.",
    features: ["Up to 10,000 medicine listings", "15 staff members", "Advanced reports", "Priority verification support"],
  },
];

export default function PricingPage() {
  return (
    <div className="min-h-screen bg-slate-50 px-6 py-16">
      <div className="mx-auto max-w-5xl">
        <div className="mb-4">
          <Link href="/" className="text-sm font-medium text-teal-700 hover:underline">
            ← Back to Home
          </Link>
        </div>
        <h1 className="text-3xl font-bold text-slate-900">Simple subscription plans</h1>
        <p className="mt-2 text-slate-600">
          One account per pharmacy. Your legal documents and data exports remain accessible even if a plan expires.
        </p>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {PLANS.map((plan) => (
            <div
              key={plan.name}
              className={`flex flex-col rounded-2xl border bg-white p-6 ${
                plan.featured ? "border-teal-600 ring-1 ring-teal-600" : "border-slate-200"
              }`}
            >
              <h2 className="text-lg font-semibold text-slate-900">{plan.name}</h2>
              <p className="mt-2 text-sm text-slate-600">{plan.desc}</p>
              <div className="mt-5 flex items-baseline gap-1">
                <span className="text-3xl font-bold text-slate-900">{plan.price}</span>
                <span className="text-sm text-slate-500">/month</span>
              </div>
              <ul className="mt-6 flex-1 space-y-2.5 text-sm text-slate-700">
                {plan.features.map((f) => (
                  <li key={f} className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-teal-600" />
                    {f}
                  </li>
                ))}
              </ul>
              <Link
                href="/register"
                className={`mt-8 rounded-lg px-4 py-2.5 text-center text-sm font-semibold ${
                  plan.featured
                    ? "bg-teal-700 text-white hover:bg-teal-800"
                    : "border border-slate-300 text-slate-700 hover:bg-slate-50"
                }`}
              >
                Get Started
              </Link>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
