"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useState } from "react";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, Medicine } from "@/types/api";

export default function CataloguePage() {
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [brand, setBrand] = useState("");
  const [generic, setGeneric] = useState("");
  const [strength, setStrength] = useState("");
  const [dosageForm, setDosageForm] = useState("Tablet");
  const [message, setMessage] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["medicines-search", query],
    queryFn: () =>
      apiFetch<ApiEnvelope<Medicine[]>>(
        `medicines/search/?q=${encodeURIComponent(query)}`
      ),
  });

  const submitMutation = useMutation({
    mutationFn: () =>
      apiFetch("catalogue/submissions/", {
        method: "POST",
        body: JSON.stringify({
          source_type: "pharmacy_submission",
          raw_data: {
            brand_name: brand,
            generic_name: generic,
            strength,
            dosage_form: dosageForm,
          },
        }),
      }),
    onSuccess: () => {
      setMessage("Submission received and queued for automated normalization & review.");
      setBrand("");
      setGeneric("");
      setStrength("");
      queryClient.invalidateQueries({ queryKey: ["catalogue-submissions"] });
    },
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Shared Medicine Catalogue</h1>
        <p className="mt-1 text-sm text-slate-600">
          Search central medicines and variants. Master records are read-only for pharmacies.
        </p>
      </div>

      <div className="relative max-w-lg">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by brand, generic name, or strength (e.g. paracetamol 500)..."
          className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-4 text-sm focus:border-teal-600 focus:outline-none"
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white">
        {isLoading ? (
          <p className="p-6 text-sm text-slate-500">Searching catalogue...</p>
        ) : (data?.data || []).length === 0 ? (
          <p className="p-6 text-sm text-slate-500">No medicines found.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {(data?.data || []).map((med) => (
              <div key={med.id} className="p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900">
                      {med.brand_name || med.generic_name}
                    </h2>
                    <p className="text-xs text-slate-500">
                      {med.generic_name} · {med.dosage_form} · {med.manufacturer_name || "Unknown Manufacturer"}
                    </p>
                  </div>
                  <StatusBadge status={med.catalogue_status} />
                </div>
                {med.variants.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {med.variants.map((v) => (
                      <span
                        key={v.id}
                        className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-700"
                      >
                        {v.variant_name}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-semibold text-slate-900">Submit Missing Medicine</h2>
        <p className="mt-1 text-sm text-slate-600">
          Submissions go through automated normalization, duplicate checks, and human review.
        </p>
        {message && (
          <div className="mt-3 rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-sm text-teal-800">
            {message}
          </div>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitMutation.mutate();
          }}
          className="mt-4 grid gap-3 sm:grid-cols-4"
        >
          <input
            placeholder="Brand name"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Generic name"
            value={generic}
            onChange={(e) => setGeneric(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Strength (e.g. 500 mg)"
            value={strength}
            onChange={(e) => setStrength(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Dosage form"
            value={dosageForm}
            onChange={(e) => setDosageForm(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="sm:col-span-4">
            <button
              type="submit"
              disabled={submitMutation.isPending}
              className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
            >
              {submitMutation.isPending ? "Submitting..." : "Submit for Review"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
