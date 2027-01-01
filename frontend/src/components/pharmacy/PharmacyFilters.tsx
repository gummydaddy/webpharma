"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { X, MapPin, SlidersHorizontal } from "lucide-react";

interface PharmacyFiltersProps {
  className?: string;
}

export function PharmacyFilters({ className = "" }: PharmacyFiltersProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const getParam = (key: string) => searchParams.get(key) || "";
  const setParam = (key: string, value: string) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set(key, value);
    else params.delete(key);
    router.push(`/pharmacies?${params.toString()}`);
  };

  const clearAll = () => {
    router.push("/pharmacies");
  };

  const hasFilters = ["q", "city", "district", "state_code", "pincode", "lat", "lng", "radius_km", "open_now"]
    .some(key => searchParams.get(key));

  return (
    <div className={`bg-white rounded-xl border border-slate-200 p-4 sm:p-6 ${className}`}>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
          <SlidersHorizontal className="h-5 w-5 text-teal-700" />
          Filters
        </h2>
        {hasFilters && (
          <button
            onClick={clearAll}
            className="text-sm text-teal-700 hover:underline flex items-center gap-1"
          >
            <X className="h-3.5 w-3.5" /> Clear all
          </button>
        )}
      </div>

      <div className="space-y-4">
        {/* Search */}
        <div>
          <label htmlFor="search" className="block text-sm font-medium text-slate-700 mb-1">
            Search pharmacies
          </label>
          <input
            id="search"
            type="text"
            value={getParam("q")}
            onChange={(e) => setParam("q", e.target.value)}
            placeholder="Name, medicine, area..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
          />
        </div>

        {/* Location filters */}
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="city" className="block text-sm font-medium text-slate-700 mb-1">City</label>
            <input
              id="city"
              type="text"
              value={getParam("city")}
              onChange={(e) => setParam("city", e.target.value)}
              placeholder="e.g., Lucknow"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="district" className="block text-sm font-medium text-slate-700 mb-1">District</label>
            <input
              id="district"
              type="text"
              value={getParam("district")}
              onChange={(e) => setParam("district", e.target.value)}
              placeholder="e.g., Lucknow"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="state_code" className="block text-sm font-medium text-slate-700 mb-1">State Code</label>
            <input
              id="state_code"
              type="text"
              value={getParam("state_code")}
              onChange={(e) => setParam("state_code", e.target.value)}
              placeholder="e.g., 09"
              maxLength={2}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="pincode" className="block text-sm font-medium text-slate-700 mb-1">Pincode</label>
            <input
              id="pincode"
              type="text"
              value={getParam("pincode")}
              onChange={(e) => setParam("pincode", e.target.value)}
              placeholder="e.g., 226001"
              maxLength={6}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
        </div>

        {/* Distance / Near me */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1 flex items-center gap-1">
            <MapPin className="h-4 w-4" /> Near me
          </label>
          <div className="grid gap-2 sm:grid-cols-3">
            <input
              type="text"
              value={getParam("lat")}
              onChange={(e) => setParam("lat", e.target.value)}
              placeholder="Latitude"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
            <input
              type="text"
              value={getParam("lng")}
              onChange={(e) => setParam("lng", e.target.value)}
              placeholder="Longitude"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
            <input
              type="text"
              value={getParam("radius_km")}
              onChange={(e) => setParam("radius_km", e.target.value)}
              placeholder="Radius (km)"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Use browser geolocation or enter coordinates manually
          </p>
        </div>

        {/* Open now */}
        <div>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={getParam("open_now") === "true"}
              onChange={(e) => setParam("open_now", e.target.checked ? "true" : "")}
              className="rounded border-slate-300 text-teal-700 focus:ring-teal-500"
            />
            <span className="text-sm text-slate-700">Open now</span>
          </label>
        </div>
      </div>
    </div>
  );
}