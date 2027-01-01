"use client";

import { useEffect, useRef, useState } from "react";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { PharmacyProfileButton } from "@/components/ui/PharmacyProfileButton";
import { getDirectionsUrl } from "@/lib/domains";
import { Navigation, MapPin } from "lucide-react";
import L from "leaflet";

// Fix default marker icons
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

interface PharmacyMapProps {
  pharmacies: Array<{
    id: string;
    pharmacy_name: string;
    slug: string;
    city: string;
    district: string;
    pincode: string;
    latitude: number | null;
    longitude: number | null;
    verification_status: string;
    distance_km: number | null;
    is_open_now: boolean | null;
  }>;
  center?: [number, number];
  zoom?: number;
  height?: string;
}

export function PharmacyMap({ pharmacies, center = [20.5937, 78.9629], zoom = 5, height = "500px" }: PharmacyMapProps) {
  const mapRef = useRef<L.Map | null>(null);
  const [selectedPharmacy, setSelectedPharmacy] = useState<PharmacyMapProps["pharmacies"][0] | null>(null);

  const validPharmacies = pharmacies.filter((p) => p.latitude !== null && p.longitude !== null);

  useEffect(() => {
    if (mapRef.current && validPharmacies.length > 0) {
      const group = new L.FeatureGroup();
      validPharmacies.forEach((p) => {
        if (p.latitude !== null && p.longitude !== null) {
          group.addLayer(L.marker([p.latitude, p.longitude]));
        }
      });
      mapRef.current.fitBounds(group.getBounds().pad(0.1));
    }
  }, [validPharmacies]);

  if (validPharmacies.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-slate-50 h-[500px] flex items-center justify-center">
        <div className="text-center p-6">
          <MapPin className="mx-auto h-12 w-12 text-slate-300" />
          <h3 className="mt-4 text-lg font-medium text-slate-900">No pharmacies with location data</h3>
          <p className="mt-1 text-sm text-slate-500">Pharmacies need latitude/longitude to appear on the map</p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-200 overflow-hidden" style={{ height }}>
      <MapContainer
        ref={mapRef}
        center={center}
        zoom={zoom}
        style={{ width: "100%", height: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {validPharmacies.map((pharmacy) => (
          <Marker
            key={pharmacy.id}
            position={[pharmacy.latitude!, pharmacy.longitude!]}
            eventHandlers={{
              click: () => setSelectedPharmacy(pharmacy),
            }}
          >
            <Popup>
              <div className="p-2 min-w-[200px]">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-slate-900">{pharmacy.pharmacy_name}</h3>
                    {pharmacy.verification_status === "verified" && (
                      <span className="inline-flex items-center gap-1 text-xs text-emerald-600 mt-0.5">
                        <span className="h-3 w-3 rounded-full bg-emerald-500" /> Verified
                      </span>
                    )}
                  </div>
                </div>
                <p className="mt-1 text-sm text-slate-600">{pharmacy.city}, {pharmacy.district} — {pharmacy.pincode}</p>
                {pharmacy.distance_km !== null && (
                  <p className="mt-1 text-sm text-teal-700">{pharmacy.distance_km.toFixed(1)} km away</p>
                )}
                {pharmacy.is_open_now !== null && (
                  <p className={`mt-1 text-sm ${pharmacy.is_open_now ? "text-emerald-600" : "text-rose-600"}`}>
                    {pharmacy.is_open_now ? "Open now" : "Closed"}
                  </p>
                )}
                <div className="mt-2 flex gap-2">
                  <PharmacyProfileButton
                    slug={pharmacy.slug}
                    pharmacyName={pharmacy.pharmacy_name}
                    variant="primary"
                    size="sm"
                    icon="external"
                  />
                  {getDirectionsUrl(pharmacy.latitude, pharmacy.longitude, pharmacy.pharmacy_name) && (
                    <a
                      href={getDirectionsUrl(pharmacy.latitude, pharmacy.longitude, pharmacy.pharmacy_name)!}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-600 text-xs hover:bg-slate-50 transition-colors"
                    >
                      <Navigation className="h-3.5 w-3.5" /> Directions
                    </a>
                  )}
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>

      {selectedPharmacy && (
        <div className="absolute bottom-4 left-4 right-4 md:left-auto md:right-4 md:w-80 md:bottom-auto md:top-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-lg p-4 animate-slide-up">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="font-semibold text-slate-900">{selectedPharmacy.pharmacy_name}</h3>
                {selectedPharmacy.verification_status === "verified" && (
                  <span className="inline-flex items-center gap-1 text-xs text-emerald-600 mt-0.5">
                    <span className="h-3 w-3 rounded-full bg-emerald-500" /> Verified
                  </span>
                )}
              </div>
              <button
                onClick={() => setSelectedPharmacy(null)}
                className="p-1 rounded hover:bg-slate-100 text-slate-500"
              >
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <p className="mt-1 text-sm text-slate-600">{selectedPharmacy.city}, {selectedPharmacy.district} — {selectedPharmacy.pincode}</p>
            {selectedPharmacy.distance_km !== null && (
              <p className="mt-1 text-sm text-teal-700">{selectedPharmacy.distance_km.toFixed(1)} km away</p>
            )}
            {selectedPharmacy.is_open_now !== null && (
              <p className={`mt-1 text-sm ${selectedPharmacy.is_open_now ? "text-emerald-600" : "text-rose-600"}`}>
                {selectedPharmacy.is_open_now ? "Open now" : "Closed"}
              </p>
            )}
            <div className="mt-3 flex gap-2">
              <PharmacyProfileButton
                slug={selectedPharmacy.slug}
                pharmacyName={selectedPharmacy.pharmacy_name}
                variant="primary"
                size="sm"
                icon="external"
              />
              {getDirectionsUrl(selectedPharmacy.latitude, selectedPharmacy.longitude, selectedPharmacy.pharmacy_name) && (
                <a
                  href={getDirectionsUrl(selectedPharmacy.latitude, selectedPharmacy.longitude, selectedPharmacy.pharmacy_name)!}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-600 text-xs hover:bg-slate-50 transition-colors"
                >
                  <Navigation className="h-3.5 w-3.5" /> Directions
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}