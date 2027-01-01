import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { MapPin, Phone, ShieldCheck, Clock, Mail, Navigation, MessageSquare, Share2, ExternalLink } from "lucide-react";
import { SERVER_API_URL } from "@/lib/config";
import { ROOT_DOMAIN } from "@/lib/domains";
<<<<<<< Updated upstream
=======
import { QRCodeDisplay } from "@/components/ui/QRCodeDisplay";
>>>>>>> Stashed changes

interface OperatingHour {
  weekday: number;
  opens_at: string | null;
  closes_at: string | null;
  is_closed: boolean;
}

interface PublicSettings {
  show_operating_hours: boolean;
  show_contact_number: boolean;
  show_whatsapp: boolean;
  show_medicine_catalogue: boolean;
  show_prices: boolean;
}

interface PublicStoreProfile {
  id: string;
  pharmacy_name: string;
  slug: string;
  description: string;
  logo: string;
  cover_image: string;
<<<<<<< Updated upstream
=======
  business_type: string;
  contact_number: string | null;
  whatsapp_number: string | null;
  email: string | null;
  address_line_1: string;
  address_line_2: string | null;
>>>>>>> Stashed changes
  city: string;
  district: string;
  state_code: string;
  pincode: string;
  latitude: number | null;
  longitude: number | null;
  verification_status: string;
  is_public: boolean;
  is_verified: boolean;
  operating_hours: OperatingHour[];
  public_settings: PublicSettings;
}

interface PublicMedicine {
  variant_id: string;
  brand_name: string;
  generic_name: string;
  variant_name: string;
  strength: string;
  dosage_form: string;
  mrp?: string;
  selling_price?: string;
}

<<<<<<< Updated upstream
async function getStoreProfile(slug: string): Promise<PublicStoreData | null> {
  const profileRes = await fetch(`${SERVER_API_URL}/public/stores/${slug}/`, { cache: "no-store" });
  if (!profileRes.ok) return null;
  const profileJson = await profileRes.json();
  return profileJson.data as PublicStoreData;
=======
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

function formatTime(timeStr: string | null): string {
  if (!timeStr) return "";
  const [hour, minute] = timeStr.split(":");
  const h = parseInt(hour, 10);
  const ampm = h >= 12 ? "PM" : "AM";
  const displayHour = h % 12 || 12;
  return `${displayHour}:${minute} ${ampm}`;
}

async function getStoreProfile(slug: string): Promise<PublicStoreProfile | null> {
  const profileRes = await fetch(`${SERVER_API_URL}/public/stores/${slug}/`, { cache: "no-store" });
  if (!profileRes.ok) return null;
  const profileJson = await profileRes.json();
  return profileJson.data as PublicStoreProfile;
>>>>>>> Stashed changes
}

async function getStoreMedicines(slug: string): Promise<PublicMedicine[]> {
  const medsRes = await fetch(`${SERVER_API_URL}/public/stores/${slug}/medicines/`, { cache: "no-store" });
  if (!medsRes.ok) return [];
  const medsJson = await medsRes.json();
  return (medsJson.data || []) as PublicMedicine[];
}

<<<<<<< Updated upstream
=======
function getDirectionsUrl(latitude: number | null, longitude: number | null, label?: string): string | null {
  if (latitude === null || longitude === null) return null;
  const dest = `${latitude},${longitude}`;
  const query = label ? `?query=${encodeURIComponent(label)}` : "";
  return `https://www.google.com/maps/dir/?api=1&destination=${dest}${query}`;
}

function getCallUrl(phone: string): string {
  return `tel:${phone.replace(/[\s\-+]/g, "")}`;
}

function getWhatsAppUrl(phone: string): string {
  return `https://wa.me/${phone.replace(/[\s\-+]/g, "")}`;
}

>>>>>>> Stashed changes
export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const profile = await getStoreProfile(slug);
  if (!profile) {
    return { title: "Store not found" };
  }
<<<<<<< Updated upstream
  const description =
    profile.description || `${profile.pharmacy_name} public medicine storefront.`;
=======
  const description = profile.description || `${profile.pharmacy_name} public medicine storefront.`;
>>>>>>> Stashed changes
  const canonical = ROOT_DOMAIN ? `https://${slug}.${ROOT_DOMAIN}/` : undefined;
  return {
    title: profile.pharmacy_name,
    description,
    alternates: canonical ? { canonical } : undefined,
    openGraph: {
      title: profile.pharmacy_name,
      description,
      type: "website",
      url: canonical,
      images: profile.cover_image ? [profile.cover_image] : undefined,
    },
<<<<<<< Updated upstream
=======
    other: {
      "business:contact_data:street_address": profile.address_line_1,
      "business:contact_data:locality": profile.city,
      "business:contact_data:region": profile.district,
      "business:contact_data:postal_code": profile.pincode,
      "business:contact_data:country_name": "India",
    },
>>>>>>> Stashed changes
  };
}

export default async function PublicStorePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const [profile, medicines] = await Promise.all([
    getStoreProfile(slug),
    getStoreMedicines(slug),
  ]);
  if (!profile) notFound();
<<<<<<< Updated upstream
=======

  const settings = profile.public_settings || {
    show_operating_hours: true,
    show_contact_number: true,
    show_whatsapp: true,
    show_medicine_catalogue: true,
    show_prices: false,
  };

  const directionsUrl = getDirectionsUrl(profile.latitude, profile.longitude, profile.pharmacy_name);
>>>>>>> Stashed changes

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Hero Section with Cover Image */}
      {profile.cover_image && (
        <div className="relative h-64 sm:h-80 w-full overflow-hidden">
          <img
            src={profile.cover_image}
            alt={`${profile.pharmacy_name} storefront`}
            className="absolute inset-0 w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-slate-900/80 via-slate-900/20 to-transparent" />
          <div className="absolute bottom-0 left-0 right-0 p-6 sm:p-8">
            <div className="mx-auto max-w-4xl">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  {profile.logo && (
                    <img
                      src={profile.logo}
                      alt={`${profile.pharmacy_name} logo`}
                      className="h-16 w-16 sm:h-20 sm:w-20 rounded-xl border-2 border-white shadow-lg object-cover mb-3"
                    />
                  )}
                  <div className="flex flex-wrap items-baseline gap-3">
                    <h1 className="text-3xl sm:text-4xl font-bold text-white">{profile.pharmacy_name}</h1>
                    {profile.is_verified && (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500 px-3 py-1 text-sm font-medium text-white">
                        <ShieldCheck className="h-4 w-4" /> Verified
                      </span>
                    )}
                    <span className="text-sm text-slate-300 capitalize">{profile.business_type.replace("_", " ")}</span>
                  </div>
                </div>
                <QRCodeDisplay slug={profile.slug} pharmacyName={profile.pharmacy_name} size={100} showShare={false} />
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="mx-auto max-w-4xl px-6 py-8 sm:py-12 -mt-6 sm:-mt-8 relative z-10">
        {/* Sticky Action Bar (Mobile) */}
        <div className="hidden sm:block mb-6">
          <div className="sticky top-4 z-20">
            <div className="mx-auto max-w-4xl">
              <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4 flex-wrap">
                  {settings.show_contact_number && profile.contact_number && (
                    <a
                      href={getCallUrl(profile.contact_number)}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-700 text-white text-sm font-medium hover:bg-teal-800 transition-colors"
                    >
                      <Phone className="h-4 w-4" /> Call
                    </a>
                  )}
                  {settings.show_whatsapp && profile.whatsapp_number && (
                    <a
                      href={getWhatsAppUrl(profile.whatsapp_number)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700 transition-colors"
                    >
                      <MessageSquare className="h-4 w-4" /> WhatsApp
                    </a>
                  )}
                  {directionsUrl && (
                    <a
                      href={directionsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50 transition-colors"
                    >
                      <Navigation className="h-4 w-4" /> Directions
                    </a>
                  )}
                </div>
                <button
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50 transition-colors"
                  onClick={() => {
                    const { url, title } = { url: window.location.href, title: profile.pharmacy_name };
                    if (navigator.share) {
                      navigator.share({ title, url }).catch(() => {});
                    } else {
                      navigator.clipboard.writeText(url);
                    }
                  }}
                >
                  <Share2 className="h-4 w-4" /> Share
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Profile Card */}
        <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          {/* Header without cover image */}
          {!profile.cover_image && (
            <div className="p-6 sm:p-8 border-b border-slate-200">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  {profile.logo && (
                    <img
                      src={profile.logo}
                      alt={`${profile.pharmacy_name} logo`}
                      className="h-16 w-16 rounded-xl border border-slate-200 object-cover mb-3"
                    />
                  )}
                  <div className="flex flex-wrap items-baseline gap-3">
                    <h1 className="text-3xl font-bold text-slate-900">{profile.pharmacy_name}</h1>
                    {profile.is_verified && (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-700 border border-emerald-200">
                        <ShieldCheck className="h-4 w-4" /> Verified Profile
                      </span>
                    )}
                    <span className="text-sm text-slate-500 capitalize">{profile.business_type.replace("_", " ")}</span>
                  </div>
                  {profile.description && <p className="mt-3 text-sm text-slate-600">{profile.description}</p>}
                </div>
                <QRCodeDisplay slug={profile.slug} pharmacyName={profile.pharmacy_name} size={100} showShare={false} />
              </div>
            </div>
          )}

          <div className="p-6 sm:p-8">
            {/* Action Bar (Desktop) */}
            <div className="sm:hidden mb-6 flex flex-wrap gap-3">
              {settings.show_contact_number && profile.contact_number && (
                <a
                  href={getCallUrl(profile.contact_number)}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-700 text-white text-sm font-medium hover:bg-teal-800 transition-colors"
                >
                  <Phone className="h-4 w-4" /> Call
                </a>
              )}
              {settings.show_whatsapp && profile.whatsapp_number && (
                <a
                  href={getWhatsAppUrl(profile.whatsapp_number)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700 transition-colors"
                >
                  <MessageSquare className="h-4 w-4" /> WhatsApp
                </a>
              )}
              {directionsUrl && (
                <a
                  href={directionsUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50 transition-colors"
                >
                  <Navigation className="h-4 w-4" /> Directions
                </a>
              )}
              <button
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50 transition-colors"
                onClick={() => {
                  const { url, title } = { url: window.location.href, title: profile.pharmacy_name };
                  if (navigator.share) navigator.share({ title, url }).catch(() => {});
                  else navigator.clipboard.writeText(url);
                }}
              >
                <Share2 className="h-4 w-4" /> Share
              </button>
            </div>

            {/* About Section */}
            {profile.description && (
              <section className="mb-8">
                <h2 className="text-lg font-semibold text-slate-900 mb-3">About</h2>
                <p className="text-sm text-slate-600 leading-relaxed">{profile.description}</p>
              </section>
            )}

            {/* Operating Hours */}
            {settings.show_operating_hours && profile.operating_hours.length > 0 && (
              <section className="mb-8">
                <h2 className="text-lg font-semibold text-slate-900 mb-3 flex items-center gap-2">
                  <Clock className="h-5 w-5 text-teal-700" /> Operating Hours
                </h2>
                <div className="rounded-lg border border-slate-200 overflow-hidden">
                  {profile.operating_hours.map((hour) => (
                    <div
                      key={hour.weekday}
                      className={`flex items-center justify-between px-4 py-3 border-b border-slate-100 last:border-b-0 ${hour.is_closed ? "bg-slate-50" : ""}`}
                    >
                      <span className="text-sm font-medium text-slate-900">{WEEKDAYS[hour.weekday]}</span>
                      <span className="text-sm text-slate-600">
                        {hour.is_closed ? (
                          <span className="text-rose-600">Closed</span>
                        ) : hour.opens_at && hour.closes_at ? (
                          `${formatTime(hour.opens_at)} - ${formatTime(hour.closes_at)}`
                        ) : (
                          <span className="text-slate-400">Hours not set</span>
                        )}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Contact Information */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-slate-900 mb-3 flex items-center gap-2">
                <MapPin className="h-5 w-5 text-teal-700" /> Contact & Location
              </h2>
              <div className="space-y-3">
                <div className="flex items-start gap-3">
                  <MapPin className="h-5 w-5 text-teal-700 mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="text-sm font-medium text-slate-900">{profile.address_line_1}</p>
                    {profile.address_line_2 && <p className="text-sm text-slate-600">{profile.address_line_2}</p>}
                    <p className="text-sm text-slate-600">{profile.city}, {profile.district} — {profile.pincode}</p>
                    {directionsUrl && (
                      <a
                        href={directionsUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mt-1 inline-flex items-center gap-1 text-sm text-teal-700 hover:underline"
                      >
                        <ExternalLink className="h-3.5 w-3.5" /> Get Directions
                      </a>
                    )}
                  </div>
                </div>

                {settings.show_contact_number && profile.contact_number && (
                  <a href={getCallUrl(profile.contact_number)} className="flex items-center gap-3 group">
                    <Phone className="h-5 w-5 text-teal-700 flex-shrink-0" />
                    <div>
                      <p className="text-xs text-slate-500">Phone</p>
                      <p className="text-sm font-medium text-slate-900 group-hover:text-teal-700 transition-colors">{profile.contact_number}</p>
                    </div>
                  </a>
                )}

                {settings.show_whatsapp && profile.whatsapp_number && (
                  <a
                    href={getWhatsAppUrl(profile.whatsapp_number)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-3 group"
                  >
                    <MessageSquare className="h-5 w-5 text-emerald-600 flex-shrink-0" />
                    <div>
                      <p className="text-xs text-slate-500">WhatsApp</p>
                      <p className="text-sm font-medium text-slate-900 group-hover:text-emerald-600 transition-colors">{profile.whatsapp_number}</p>
                    </div>
                  </a>
                )}

                {profile.email && (
                  <a href={`mailto:${profile.email}`} className="flex items-center gap-3 group">
                    <Mail className="h-5 w-5 text-slate-500 flex-shrink-0" />
                    <div>
                      <p className="text-xs text-slate-500">Email</p>
                      <p className="text-sm font-medium text-slate-900 group-hover:text-slate-700 transition-colors">{profile.email}</p>
                    </div>
                  </a>
                )}
              </div>
            </section>
          </div>
        </div>

        {/* Medicine Catalogue */}
        {settings.show_medicine_catalogue && (
          <section className="mt-8">
            <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
              <div className="p-6 border-b border-slate-200">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">Listed Medicines</h2>
                    <p className="mt-1 text-xs text-slate-500">
                      Informational catalogue only. Prescription and statutory dispensing requirements apply at the store.
                    </p>
                  </div>
                  <span className="text-sm text-slate-500">{medicines.length} items</span>
                </div>
              </div>

              {medicines.length === 0 ? (
                <div className="p-12 text-center">
                  <p className="text-sm text-slate-500">No medicines are publicly displayed yet.</p>
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {medicines.map((m) => (
                    <div key={m.variant_id} className="p-4 sm:p-6 hover:bg-slate-50/50 transition-colors">
                      <div className="flex flex-wrap items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-slate-900 truncate">{m.variant_name}</p>
                          <p className="mt-1 text-xs text-slate-500">
                            {m.generic_name} · {m.strength} · {m.dosage_form}
                          </p>
                          <p className="mt-1 text-xs text-slate-400">{m.brand_name}</p>
                        </div>
                        {settings.show_prices && m.selling_price && (
                          <div className="text-right flex-shrink-0">
                            <p className="text-sm font-semibold text-teal-700">₹{m.selling_price}</p>
                            {m.mrp && <p className="text-xs text-slate-400 line-through">MRP ₹{m.mrp}</p>}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        )}

        {/* Footer */}
        <div className="mt-12 text-center text-xs text-slate-400">
          <p>This is a public information page. Prices and availability may vary.</p>
        </div>
      </div>
    </div>
  );
}