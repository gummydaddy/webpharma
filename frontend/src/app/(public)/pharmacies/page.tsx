"use client";

import { useState, useEffect } from "react";
import { Suspense } from "react";
import { Search, MapPin, Filter, Grid, List } from "lucide-react";
import Link from "next/link";
import { PharmacyList } from "@/components/pharmacy/PharmacyList";
import { PharmacyMap } from "@/components/pharmacy/PharmacyMap";
import { PharmacyFilters } from "@/components/pharmacy/PharmacyFilters";
import { PharmacyProfileButton } from "@/components/ui/PharmacyProfileButton";
import { SERVER_API_URL } from "@/lib/config";

interface PharmacyListItem {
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
}

interface PharmacyListResponse {
  success: boolean;
  message: string;
  data: PharmacyListItem[];
  meta?: {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
  };
}

async function fetchPharmacies(searchParams: { [key: string]: string | string[] | undefined }): Promise<PharmacyListResponse> {
  const params = new URLSearchParams();
  Object.entries(searchParams).forEach(([key, value]) => {
    if (value) params.append(key, Array.isArray(value) ? value[0] : value);
  });
  const res = await fetch(`${SERVER_API_URL}/public/stores/?${params.toString()}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch pharmacies");
  return res.json();
}

async function fetchCities(): Promise<string[]> {
  const res = await fetch(`${SERVER_API_URL}/public/stores/?page_size=1000`, { cache: "no-store" });
  if (!res.ok) return [];
  const data = await res.json();
  const cities = new Set((data.data as PharmacyListItem[]).map((p) => p.city).filter(Boolean));
  return Array.from(cities).sort();
}

export const metadata = {
  title: "Find Pharmacies | WebPharma",
  description: "Search and discover verified pharmacies near you. View profiles, medicines, and get directions.",
};

async function PharmacyDirectoryContent({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const params = await searchParams;
  const [pharmacies, setPharmacies] = useState<PharmacyListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<"list" | "grid" | "map">("grid");
  const [showFilters, setShowFilters] = useState(false);
  const [cities, setCities] = useState<string[]>([]);

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      try {
        const [pharmaciesRes, citiesRes] = await Promise.all([
          fetchPharmacies(params),
          fetchCities(),
        ]);
        setPharmacies(pharmaciesRes.data);
        setCities(citiesRes);
      } catch (error) {
        console.error("Failed to load pharmacies:", error);
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, [JSON.stringify(params)]);

  const validPharmacies = pharmacies.filter((p) => p.latitude !== null && p.longitude !== null);
  const center = validPharmacies.length > 0
    ? [validPharmacies[0].latitude!, validPharmacies[0].longitude!]
    : [20.5937, 78.9629];

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white sticky top-0 z-40">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <Link href="/" className="text-xl font-bold tracking-tight text-teal-700">
            WebPharma
          </Link>
          <nav className="flex items-center gap-6 text-sm font-medium text-slate-600">
            <Link href="/pharmacies" className="text-teal-700" aria-current="page">
              Find Pharmacies
            </Link>
            <Link href="/login" className="hover:text-slate-900">
              Sign in
            </Link>
            <Link
              href="/register"
              className="rounded-lg bg-teal-700 px-4 py-2 text-white hover:bg-teal-800"
            >
              Register Pharmacy
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        {/* Page Title */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Find Pharmacies</h1>
          <p className="mt-1 text-sm text-slate-600">
            Search verified pharmacies, view profiles, and get directions
          </p>
        </div>

        <div className="grid gap-8 lg:grid-cols-4">
          {/* Sidebar Filters */}
          <aside className="lg:col-span-1">
            <div className="sticky top-24 space-y-4">
              <button
                onClick={() => setShowFilters(!showFilters)}
                className="w-full flex items-center justify-between gap-2 px-4 py-3 rounded-lg border border-slate-200 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <span className="flex items-center gap-2">
                  <Filter className="h-5 w-5" />
                  Filters
                </span>
                <span className="text-xs text-slate-500">{showFilters ? "Hide" : "Show"}</span>
              </button>

              {showFilters && (
                <PharmacyFilters />
              )}

              {/* Quick city links */}
              {cities.length > 0 && (
                <div className="bg-white rounded-xl border border-slate-200 p-4">
                  <h3 className="font-medium text-slate-900 mb-3">Popular Cities</h3>
                  <div className="flex flex-wrap gap-2">
                    {cities.slice(0, 10).map((city) => (
                      <Link
                        key={city}
                        href={`/pharmacies?city=${encodeURIComponent(city)}`}
                        className="px-3 py-1.5 rounded-full border border-slate-200 text-sm text-slate-600 hover:bg-teal-50 hover:border-teal-200 hover:text-teal-700 transition-colors"
                      >
                        {city}
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </aside>

          {/* Main Content */}
          <div className="lg:col-span-3 space-y-6">
            {/* View Mode Toggle */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {viewMode === "map" && validPharmacies.length > 0 && (
                  <span className="text-sm text-slate-500">
                    Showing {validPharmacies.length} pharmacies on map
                  </span>
                )}
                {viewMode !== "map" && (
                  <span className="text-sm text-slate-500">
                    Showing {pharmacies.length} pharmacies
                  </span>
                )}
              </div>
              <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-1">
                <button
                  onClick={() => setViewMode("list")}
                  className={`p-2 rounded transition-colors ${viewMode === "list" ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                  aria-label="List view"
                >
                  <List className="h-5 w-5" />
                </button>
                <button
                  onClick={() => setViewMode("grid")}
                  className={`p-2 rounded transition-colors ${viewMode === "grid" ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                  aria-label="Grid view"
                >
                  <Grid className="h-5 w-5" />
                </button>
                {validPharmacies.length > 0 && (
                  <button
                    onClick={() => setViewMode("map")}
                    className={`p-2 rounded transition-colors ${viewMode === "map" ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}
                    aria-label="Map view"
                  >
                    <MapPin className="h-5 w-5" />
                  </button>
                )}
              </div>
            </div>

            {/* Results */}
            {loading ? (
              <div className="space-y-4">
                {[...Array(6)].map((_, i) => (
                  <div key={i} className="animate-pulse rounded-xl border border-slate-200 bg-white p-4">
                    <div className="flex gap-4">
                      <div className="h-16 w-16 rounded-lg bg-slate-200" />
                      <div className="flex-1 space-y-3">
                        <div className="h-5 bg-slate-200 rounded w-3/4" />
                        <div className="h-4 bg-slate-200 rounded w-1/2" />
                        <div className="h-4 bg-slate-200 rounded w-1/3" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : viewMode === "map" ? (
              <Suspense fallback={<div className="h-[500px] flex items-center justify-center">Loading map...</div>}>
                <PharmacyMap pharmacies={pharmacies} center={center as [number, number]} />
              </Suspense>
            ) : (
              <PharmacyList
                pharmacies={pharmacies}
                viewMode={viewMode}
                onViewModeChange={setViewMode}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}