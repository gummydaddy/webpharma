"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, CatalogueSubmission, PharmacyDocument, PharmacyProfile } from "@/types/api";

export default function AdminDashboardPage() {
  const { data: pharmacies } = useQuery({
    queryKey: ["admin-pharmacies"],
    queryFn: () => apiFetch<ApiEnvelope<PharmacyProfile[]>>("admin/pharmacies/"),
  });
  const { data: complianceQueue } = useQuery({
    queryKey: ["admin-compliance-queue"],
    queryFn: () => apiFetch<ApiEnvelope<PharmacyDocument[]>>("admin/compliance/queue/"),
  });
  const { data: reviewQueue } = useQuery({
    queryKey: ["admin-review-queue"],
    queryFn: () => apiFetch<ApiEnvelope<CatalogueSubmission[]>>("catalogue/review-queue/"),
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Platform Admin Overview</h1>
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">Registered Pharmacies</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {pharmacies?.meta?.count ?? pharmacies?.data?.length ?? 0}
          </p>
        </div>
        <Link href="/admin/verification" className="rounded-xl border border-slate-200 bg-white p-5 hover:border-teal-400">
          <p className="text-xs font-medium uppercase text-slate-500">Pending Documents</p>
          <p className="mt-2 text-2xl font-bold text-amber-600">
            {complianceQueue?.meta?.count ?? complianceQueue?.data?.length ?? 0}
          </p>
        </Link>
        <Link href="/admin/submissions" className="rounded-xl border border-slate-200 bg-white p-5 hover:border-teal-400">
          <p className="text-xs font-medium uppercase text-slate-500">Catalogue Review Queue</p>
          <p className="mt-2 text-2xl font-bold text-teal-700">
            {reviewQueue?.meta?.count ?? reviewQueue?.data?.length ?? 0}
          </p>
        </Link>
      </div>
    </div>
  );
}
