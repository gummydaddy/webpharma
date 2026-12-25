"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, PharmacyDocument } from "@/types/api";

export default function AdminVerificationPage() {
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["admin-compliance-queue"],
    queryFn: () => apiFetch<ApiEnvelope<PharmacyDocument[]>>("admin/compliance/queue/"),
  });

  const verifyMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`admin/compliance/${id}/verify/`, { method: "POST", body: "{}" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-compliance-queue"] }),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`admin/compliance/${id}/reject/`, {
        method: "POST",
        body: JSON.stringify({ rejection_reason: "Document could not be verified. Please re-upload." }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-compliance-queue"] }),
  });

  const items = data?.data || [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Compliance Verification Queue</h1>
      <div className="rounded-xl border border-slate-200 bg-white">
        {isLoading ? (
          <p className="p-6 text-sm text-slate-500">Loading queue...</p>
        ) : items.length === 0 ? (
          <p className="p-6 text-sm text-slate-500">No pending documents.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((doc) => (
              <div key={doc.id} className="flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <p className="text-sm font-semibold capitalize text-slate-900">
                    {doc.document_type.replace(/_/g, " ")}
                  </p>
                  <p className="text-xs text-slate-500">
                    {doc.document_number || "No number"} · {doc.file_key}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={doc.verification_status} />
                  <button
                    onClick={() => verifyMutation.mutate(doc.id)}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    Verify
                  </button>
                  <button
                    onClick={() => rejectMutation.mutate(doc.id)}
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
