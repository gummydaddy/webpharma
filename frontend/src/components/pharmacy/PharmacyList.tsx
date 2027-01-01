"use client";

import { PharmacyCard } from "./PharmacyCard";
import { PharmacyProfileButton } from "@/components/ui/PharmacyProfileButton";

interface PharmacyListProps {
  pharmacies: Array<{
    id: string;
    pharmacy_name: string;
    slug: string;
    description: string;
    logo: string;
    cover_image: string;
    city: string;
    district: string;
    state_code: string;
    pincode: string;
    latitude: number | null;
    longitude: number | null;
    verification_status: string;
    business_type: string;
    distance_km: number | null;
    is_open_now: boolean | null;
  }>;
  viewMode: "list" | "grid";
  onViewModeChange: (mode: "list" | "grid") => void;
}

export function PharmacyList({ pharmacies, viewMode, onViewModeChange }: PharmacyListProps) {
  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <p className="text-sm text-slate-600">
          {pharmacies.length} {pharmacies.length === 1 ? "pharmacy" : "pharmacies"} found
        </p>
        <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-1">
          <button
            onClick={() => onViewModeChange("list")}
            className={`p-2 rounded transition-colors ${viewMode === "list" ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
            aria-label="List view"
            title="List view"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          <button
            onClick={() => onViewModeChange("grid")}
            className={`p-2 rounded transition-colors ${viewMode === "grid" ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
            aria-label="Grid view"
            title="Grid view"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
            </svg>
          </button>
        </div>
      </div>

      {viewMode === "grid" ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {pharmacies.map((pharmacy) => (
            <PharmacyCard key={pharmacy.id} pharmacy={pharmacy} variant="card" />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {pharmacies.map((pharmacy) => (
            <PharmacyCard key={pharmacy.id} pharmacy={pharmacy} variant="compact" />
          ))}
        </div>
      )}

      {pharmacies.length === 0 && (
        <div className="text-center py-12">
          <svg className="mx-auto h-12 w-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h3 className="mt-4 text-lg font-medium text-slate-900">No pharmacies found</h3>
          <p className="mt-1 text-sm text-slate-500">Try adjusting your search or filters</p>
        </div>
      )}
    </div>
  );
}