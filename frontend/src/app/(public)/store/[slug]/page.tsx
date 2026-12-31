import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { MapPin, Phone, ShieldCheck } from "lucide-react";
import { SERVER_API_URL } from "@/lib/config";
import { ROOT_DOMAIN } from "@/lib/domains";

interface PublicStoreData {
  pharmacy_name: string;
  slug: string;
  description: string;
  logo: string;
  cover_image: string;
  city: string;
  district: string;
  state_code: string;
  pincode: string;
  is_verified: boolean;
  contact_number: string | null;
  whatsapp_number: string | null;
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

async function getStoreProfile(slug: string): Promise<PublicStoreData | null> {
  const profileRes = await fetch(`${SERVER_API_URL}/public/stores/${slug}/`, { cache: "no-store" });
  if (!profileRes.ok) return null;
  const profileJson = await profileRes.json();
  return profileJson.data as PublicStoreData;
}

async function getStoreMedicines(slug: string): Promise<PublicMedicine[]> {
  const medsRes = await fetch(`${SERVER_API_URL}/public/stores/${slug}/medicines/`, { cache: "no-store" });
  if (!medsRes.ok) return [];
  const medsJson = await medsRes.json();
  return (medsJson.data || []) as PublicMedicine[];
}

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
  const description =
    profile.description || `${profile.pharmacy_name} public medicine storefront.`;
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

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-12">
      <div className="mx-auto max-w-4xl">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold text-slate-900">{profile.pharmacy_name}</h1>
                {profile.is_verified && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 border border-emerald-200">
                    <ShieldCheck className="h-3.5 w-3.5" /> Verified Profile
                  </span>
                )}
              </div>
              {profile.description && (
                <p className="mt-2 text-sm text-slate-600">{profile.description}</p>
              )}
              <div className="mt-4 flex flex-wrap gap-4 text-sm text-slate-600">
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-teal-700" />
                  {profile.city}, {profile.district} — {profile.pincode}
                </span>
                {profile.contact_number && (
                  <span className="inline-flex items-center gap-1.5">
                    <Phone className="h-4 w-4 text-teal-700" />
                    {profile.contact_number}
                  </span>
                )}
              </div>
            </div>
            <img
              src={`${SERVER_API_URL}/public/stores/${profile.slug}/qr/`}
              alt={`QR code for ${profile.pharmacy_name}`}
              className="h-24 w-24 rounded-lg border border-slate-200 p-1"
            />
          </div>
        </div>

        <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-lg font-semibold text-slate-900">Listed Medicines</h2>
          <p className="mt-1 text-xs text-slate-500">
            Informational catalogue only. Prescription and statutory dispensing requirements apply at the store.
          </p>
          {medicines.length === 0 ? (
            <p className="mt-6 text-sm text-slate-500">No medicines are publicly displayed yet.</p>
          ) : (
            <div className="mt-4 divide-y divide-slate-100">
              {medicines.map((m) => (
                <div key={m.variant_id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{m.variant_name}</p>
                    <p className="text-xs text-slate-500">
                      {m.generic_name} · {m.strength} · {m.dosage_form}
                    </p>
                  </div>
                  {m.selling_price && (
                    <span className="text-sm font-semibold text-teal-700">₹{m.selling_price}</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
