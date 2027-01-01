"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import { getStoreUrl } from "@/lib/domains";
import type { ApiEnvelope, InventoryItem, PharmacyProfile } from "@/types/api";

export default function DashboardOverviewPage() {
  const { data: pharmacy } = useQuery({
    queryKey: ["pharmacy-me"],
    queryFn: () => apiFetch<PharmacyProfile>("pharmacies/me/"),
  });

  const { data: completion } = useQuery({
    queryKey: ["pharmacy-completion"],
    queryFn: () =>
      apiFetch<ApiEnvelope<{ percentage: number }>>("pharmacies/me/completion/"),
  });

  const { data: inventory } = useQuery({
    queryKey: ["inventory-list"],
    queryFn: () => apiFetch<ApiEnvelope<InventoryItem[]>>("inventory/"),
  });

  const { data: lowStock } = useQuery({
    queryKey: ["inventory-low-stock"],
    queryFn: () => apiFetch<ApiEnvelope<InventoryItem[]>>("inventory/low-stock/"),
  });

  const totalListed = inventory?.meta?.count ?? inventory?.data?.length ?? 0;
  const lowCount = lowStock?.data?.length ?? 0;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {pharmacy?.pharmacy_name || "Pharmacy Dashboard"}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage your shared catalogue listings, batch stock, and legal verification.
          </p>
        </div>
        {pharmacy?.verification_status && (
          <StatusBadge status={pharmacy.verification_status} />
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">Listed Medicines</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">{totalListed}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">Low Stock Alerts</p>
          <p className="mt-2 text-2xl font-bold text-amber-600">{lowCount}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">Profile Completion</p>
          <p className="mt-2 text-2xl font-bold text-teal-700">
            {completion?.data?.percentage ?? 0}%
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">Public Store</p>
          <p className="mt-2 text-sm font-semibold text-slate-900">
            {pharmacy?.is_public ? (
              <>
                <a href={getStoreUrl(pharmacy.slug)} target="_blank" rel="noopener noreferrer" className="text-teal-700 hover:underline mr-3">
                  View store →
                </a>
                <Link href="/dashboard/public-store" className="text-teal-700 hover:underline">
                  Manage
                </Link>
              </>
            ) : (
              <Link href="/dashboard/public-store" className="text-teal-700 hover:underline">
                Set up public store →
              </Link>
            )}
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Link
          href="/dashboard/catalogue"
          className="rounded-xl border border-slate-200 bg-white p-5 hover:border-teal-400"
        >
          <h2 className="font-semibold text-slate-900">Browse Shared Catalogue</h2>
          <p className="mt-1 text-sm text-slate-600">
            Search verified medicines or submit a new product for review.
          </p>
        </Link>
        <Link
          href="/dashboard/inventory"
          className="rounded-xl border border-slate-200 bg-white p-5 hover:border-teal-400"
        >
          <h2 className="font-semibold text-slate-900">Manage Inventory & Batches</h2>
          <p className="mt-1 text-sm text-slate-600">
            Update MRP, selling price, batches, and track stock movements.
          </p>
        </Link>
        <Link
          href="/dashboard/compliance"
          className="rounded-xl border border-slate-200 bg-white p-5 hover:border-teal-400"
        >
          <h2 className="font-semibold text-slate-900">Compliance Documents</h2>
          <p className="mt-1 text-sm text-slate-600">
            Upload drug licences, GST certificates, and pharmacist records.
          </p>
        </Link>
      </div>
    </div>
  );
}