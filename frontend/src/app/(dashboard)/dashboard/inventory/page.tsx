"use client";

import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, InventoryItem } from "@/types/api";

export default function InventoryPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["inventory-list"],
    queryFn: () => apiFetch<ApiEnvelope<InventoryItem[]>>("inventory/"),
  });

  const items = data?.data || [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Pharmacy Inventory</h1>
          <p className="mt-1 text-sm text-slate-600">
            Independent MRP, selling price, and unexpired sellable stock across your batches.
          </p>
        </div>
        <a
          href="/api/proxy/inventory/export/"
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <Download className="h-4 w-4" /> Export CSV
        </a>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Medicine Variant</th>
              <th className="px-4 py-3">MRP</th>
              <th className="px-4 py-3">Selling Price</th>
              <th className="px-4 py-3">Sellable Stock</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  Loading inventory...
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  No inventory listings yet. Add medicines from the shared catalogue.
                </td>
              </tr>
            ) : (
              items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {item.variant.variant_name}
                    <p className="text-xs font-normal text-slate-500">
                      {item.variant.strength} · {item.variant.dosage_form}
                    </p>
                  </td>
                  <td className="px-4 py-3">₹{item.mrp}</td>
                  <td className="px-4 py-3 font-semibold text-teal-700">₹{item.selling_price}</td>
                  <td className="px-4 py-3">{item.available_stock}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={item.is_active ? "active" : "draft"} />
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
