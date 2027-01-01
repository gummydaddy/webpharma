import { Suspense } from "react";
import Link from "next/link";
import { PharmacyDirectoryClient } from "./PharmacyDirectoryClient";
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

export default async function PharmaciesPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const params = await searchParams;
  const [pharmaciesRes, cities] = await Promise.all([
    fetchPharmacies(params),
    fetchCities(),
  ]);

  return (
    <PharmacyDirectoryClient
      initialPharmacies={pharmaciesRes.data}
      initialCities={cities}
      searchParams={params}
    />
  );
}