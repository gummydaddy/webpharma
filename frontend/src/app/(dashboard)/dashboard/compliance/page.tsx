"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, PharmacyDocument } from "@/types/api";

export default function CompliancePage() {
  const queryClient = useQueryClient();
  const [docType, setDocType] = useState("retail_drug_license");
  const [docNumber, setDocNumber] = useState("");
  const [fileKey, setFileKey] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["compliance-documents"],
    queryFn: () => apiFetch<ApiEnvelope<PharmacyDocument[]>>("compliance/documents/"),
  });

  const uploadMutation = useMutation({
    mutationFn: () =>
      apiFetch("compliance/documents/", {
        method: "POST",
        body: JSON.stringify({
          document_type: docType,
          document_number: docNumber,
          file_key: fileKey || `private/pharmacy-documents/${docType}.pdf`,
        }),
      }),
    onSuccess: () => {
      setDocNumber("");
      setFileKey("");
      queryClient.invalidateQueries({ queryKey: ["compliance-documents"] });
    },
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Legal & Compliance Vault</h1>
        <p className="mt-1 text-sm text-slate-600">
          Your legal documents are stored privately and remain accessible even if your subscription expires.
        </p>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-base font-semibold text-slate-900">Register Compliance Document</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            uploadMutation.mutate();
          }}
          className="mt-4 grid gap-3 sm:grid-cols-3"
        >
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="retail_drug_license">Retail Drug Licence</option>
            <option value="wholesale_drug_license">Wholesale Drug Licence</option>
            <option value="gst_certificate">GST Certificate</option>
            <option value="pan">PAN</option>
            <option value="pharmacist_registration">Pharmacist Registration</option>
            <option value="shop_establishment">Shop Establishment</option>
          </select>
          <input
            placeholder="Document number"
            value={docNumber}
            onChange={(e) => setDocNumber(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Private storage key (presigned upload)"
            value={fileKey}
            onChange={(e) => setFileKey(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="sm:col-span-3">
            <button
              type="submit"
              disabled={uploadMutation.isPending}
              className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
            >
              {uploadMutation.isPending ? "Saving..." : "Submit Document"}
            </button>
          </div>
        </form>
      </section>

      <div className="rounded-xl border border-slate-200 bg-white">
        {isLoading ? (
          <p className="p-6 text-sm text-slate-500">Loading documents...</p>
        ) : (data?.data || []).length === 0 ? (
          <p className="p-6 text-sm text-slate-500">No documents uploaded yet.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {(data?.data || []).map((doc) => (
              <div key={doc.id} className="flex flex-wrap items-center justify-between gap-2 p-5">
                <div>
                  <p className="text-sm font-semibold capitalize text-slate-900">
                    {doc.document_type.replace(/_/g, " ")}
                  </p>
                  <p className="text-xs text-slate-500">
                    {doc.document_number || "No number"} · Expiry: {doc.expiry_date || "N/A"}
                  </p>
                  {doc.rejection_reason && (
                    <p className="mt-1 text-xs text-rose-600">Reason: {doc.rejection_reason}</p>
                  )}
                </div>
                <StatusBadge status={doc.verification_status} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
