"use client";

import Link from "next/link";
import { MapPin, ShieldCheck, Navigation, Clock, ExternalLink } from "lucide-react";
import { PharmacyProfileButton } from "@/components/ui/PharmacyProfileButton";
import { getDirectionsUrl } from "@/lib/domains";

interface PharmacyCardProps {
  pharmacy: {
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
  };
  variant?: "card" | "compact";
}

const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

function formatDistance(km: number | null): string {
  if (km === null) return "";
  if (km < 1) return `${Math.round(km * 1000)} m away`;
  return `${km.toFixed(1)} km away`;
}

export function PharmacyCard({ pharmacy, variant = "card" }: PharmacyCardProps) {
  const directionsUrl = getDirectionsUrl(pharmacy.latitude, pharmacy.longitude, pharmacy.pharmacy_name);

  if (variant === "compact") {
    return (
      <Link
        href={`/store/${pharmacy.slug}`}
        className="flex items-center gap-3 p-3 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
      >
        {pharmacy.logo && (
          <img src={pharmacy.logo} alt="" className="h-12 w-12 rounded-lg border border-slate-200 object-cover flex-shrink-0" />
        )}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="font-medium text-slate-900 truncate">{pharmacy.pharmacy_name}</h3>
            {pharmacy.verification_status === "verified" && (
              <ShieldCheck className="h-4 w-4 text-emerald-600 flex-shrink-0" />
            )}
          </div>
          <p className="text-xs text-slate-500 truncate">{pharmacy.city}, {pharmacy.district}</p>
          {pharmacy.distance_km !== null && (
            <p className="text-xs text-teal-700">{formatDistance(pharmacy.distance_km)}</p>
          )}
        </div>
        <PharmacyProfileButton slug={pharmacy.slug} pharmacyName={pharmacy.pharmacy_name} variant="ghost" size="sm" />
      </Link>
    );
  }

  return (
    <article className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden hover:shadow-md transition-shadow">
      {pharmacy.cover_image && (
        <div className="relative h-32 w-full overflow-hidden">
          <img
            src={pharmacy.cover_image}
            alt=""
            className="absolute inset-0 w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-slate-900/60 to-transparent" />
          <div className="absolute bottom-0 left-0 right-0 p-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {pharmacy.logo && (
                  <img src={pharmacy.logo} alt="" className="h-8 w-8 rounded border border-white/50 object-cover" />
                )}
                <div>
                  <h3 className="text-white font-semibold truncate">{pharmacy.pharmacy_name}</h3>
                  <p className="text-slate-200 text-xs">{pharmacy.city}, {pharmacy.district}</p>
                </div>
              </div>
              {pharmacy.verification_status === "verified" && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500 px-2 py-1 text-xs font-medium text-white">
                  <ShieldCheck className="h-3 w-3" /> Verified
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="p-4">
        {!pharmacy.cover_image && (
          <div className="flex items-start gap-3 mb-4">
            {pharmacy.logo && (
              <img src={pharmacy.logo} alt="" className="h-12 w-12 rounded-lg border border-slate-200 object-cover flex-shrink-0" />
            )}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <h3 className="font-semibold text-slate-900 truncate">{pharmacy.pharmacy_name}</h3>
                {pharmacy.verification_status === "verified" && (
                  <ShieldCheck className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                )}
              </div>
              <p className="text-sm text-slate-500 capitalize mt-0.5">{pharmacy.business_type.replace("_", " ")}</p>
            </div>
          </div>
        )}

        {pharmacy.description && (
          <p className="text-sm text-slate-600 line-clamp-2 mb-3">{pharmacy.description}</p>
        )}

        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 mb-4">
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {pharmacy.city}, {pharmacy.district} — {pharmacy.pincode}
          </span>
          {pharmacy.distance_km !== null && (
            <span className="inline-flex items-center gap-1 text-teal-700">
              <Navigation className="h-3.5 w-3.5" />
              {formatDistance(pharmacy.distance_km)}
            </span>
          )}
          {pharmacy.is_open_now !== null && (
            <span className={`inline-flex items-center gap-1 ${pharmacy.is_open_now ? "text-emerald-600" : "text-rose-600"}`}>
              <Clock className="h-3.5 w-3.5" />
              {pharmacy.is_open_now ? "Open now" : "Closed"}
            </span>
          )}
        </div>

        <div className="flex items-center justify-between pt-3 border-t border-slate-100">
          <PharmacyProfileButton
            slug={pharmacy.slug}
            pharmacyName={pharmacy.pharmacy_name}
            variant="primary"
            size="sm"
            icon="external"
          />
          {directionsUrl && (
            <a
              href={directionsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-600 text-xs hover:bg-slate-50 transition-colors"
            >
              <ExternalLink className="h-3.5 w-3.5" /> Directions
            </a>
          )}
        </div>
      </div>
    </article>
  );
}