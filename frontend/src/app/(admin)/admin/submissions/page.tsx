"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, CatalogueSubmission } from "@/types/api";

export default function AdminSubmissionsPage() {
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["admin-review-queue"],
    queryFn: () => apiFetch<ApiEnvelope<CatalogueSubmission[]>>("catalogue/review-queue/"),
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`catalogue/review/${id}/approve/`, {
        method: "POST",
        body: JSON.stringify({ notes: "Approved from admin review queue" }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-review-queue"] }),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`catalogue/review/${id}/reject/`, {
        method: "POST",
        body: JSON.stringify({ notes: "Rejected — insufficient metadata" }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-review-queue"] }),
  });

  const items = data?.data || [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Catalogue Submission Review Queue</h1>
      <div className="rounded-xl border border-slate-200 bg-white">
        {isLoading ? (
          <p className="p-6 text-sm text-slate-500">Loading submissions...</p>
        ) : items.length === 0 ? (
          <p className="p-6 text-sm text-slate-500">No submissions waiting for review.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((sub) => (
              <div key={sub.id} className="flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <p className="text-sm font-semibold text-slate-900">
                    {String(sub.normalized_data?.brand_name || sub.normalized_data?.generic_name || sub.id)}
                  </p>
                  <p className="text-xs text-slate-500">
                    Confidence: {sub.confidence_score ?? "—"} · Duplicates: {sub.possible_duplicates?.length ?? 0}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={sub.status} />
                  <button
                    onClick={() => approveMutation.mutate(sub.id)}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => rejectMutation.mutate(sub.id)}
                    className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
