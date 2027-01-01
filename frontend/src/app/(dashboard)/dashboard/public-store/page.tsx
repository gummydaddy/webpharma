"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ExternalLink, Download, Share2, Copy, Check, AlertCircle, Loader2, Image as ImageIcon, Eye } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { getStoreUrl, getQRCodeUrl, getShareUrl } from "@/lib/domains";
import { QRCodeDisplay } from "@/components/ui/QRCodeDisplay";
import { PharmacyProfileButton } from "@/components/ui/PharmacyProfileButton";

interface PharmacyProfile {
  id: string;
  pharmacy_name: string;
  slug: string;
  description: string;
  logo: string;
  cover_image: string;
  business_type: string;
  contact_number: string;
  whatsapp_number: string;
  email: string;
  address_line_1: string;
  city: string;
  district: string;
  state_code: string;
  pincode: string;
  verification_status: string;
  is_public: boolean;
}

interface PublicStoreSettings {
  show_operating_hours: boolean;
  show_contact_number: boolean;
  show_whatsapp: boolean;
  show_medicine_catalogue: boolean;
  show_prices: boolean;
}

interface SettingsFormData {
  show_operating_hours: boolean;
  show_contact_number: boolean;
  show_whatsapp: boolean;
  show_medicine_catalogue: boolean;
  show_prices: boolean;
}

export default function PublicStoreManagementPage() {
  const router = useRouter();
  const [pharmacy, setPharmacy] = useState<PharmacyProfile | null>(null);
  const [settings, setSettings] = useState<SettingsFormData>({
    show_operating_hours: true,
    show_contact_number: true,
    show_whatsapp: true,
    show_medicine_catalogue: true,
    show_prices: false,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [qrFormat, setQrFormat] = useState<"svg" | "png">("svg");
  const [previewImage, setPreviewImage] = useState<"logo" | "cover">("cover");

  const fetchData = async () => {
    try {
      const [pharmacyRes, settingsRes] = await Promise.all([
        apiFetch<PharmacyProfile>("pharmacies/me/"),
        apiFetch<SettingsFormData>("public/stores/settings/"),
      ]);
      setPharmacy(pharmacyRes);
      setSettings(settingsRes);
    } catch (error) {
      console.error("Failed to load data:", error);
      setMessage({ type: "error", text: "Failed to load pharmacy data" });
    } finally {
      setLoading(false);
    }
  };

  const handleSettingsChange = (key: keyof SettingsFormData, value: boolean) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
  };

  const handleSaveSettings = async () => {
    setSaving(true);
    setMessage(null);
    try {
      await apiFetch<SettingsFormData>("public/stores/settings/", {
        method: "PUT",
        body: JSON.stringify(settings),
      });
      setMessage({ type: "success", text: "Public store settings updated successfully" });
    } catch (error) {
      console.error("Failed to save settings:", error);
      setMessage({ type: "error", text: "Failed to save settings" });
    } finally {
      setSaving(false);
    }
  };

  const handleProfileUpdate = async (field: string, value: string) => {
    if (!pharmacy) return;
    try {
      await apiFetch<PharmacyProfile>("pharmacies/me/", {
        method: "PATCH",
        body: JSON.stringify({ [field]: value }),
      });
      setPharmacy((prev) => (prev ? { ...prev, [field]: value } : null));
      setMessage({ type: "success", text: `${field} updated` });
    } catch (error) {
      console.error(`Failed to update ${field}:`, error);
      setMessage({ type: "error", text: `Failed to update ${field}` });
    }
  };

  const handleImageUpload = async (field: "logo" | "cover_image", file: File) => {
    // In a real implementation, this would upload to R2/S3 via presigned URL
    // For now, we'll simulate with a data URL
    const reader = new FileReader();
    reader.onload = async () => {
      const dataUrl = reader.result as string;
      await handleProfileUpdate(field, dataUrl);
    };
    reader.readAsDataURL(file);
  };

  const handleDownloadQR = (format: "svg" | "png") => {
    if (!pharmacy) return;
    const url = getQRCodeUrl(pharmacy.slug, format);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${pharmacy.slug}-qrcode.${format}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  const handleShare = async () => {
    if (!pharmacy) return;
    const { url, title } = getShareUrl(pharmacy.slug, pharmacy.pharmacy_name);
    if (navigator.share) {
      try {
        await navigator.share({ title, url });
      } catch {}
    } else {
      await navigator.clipboard.writeText(url);
      setMessage({ type: "success", text: "Link copied to clipboard" });
    }
  };

  const handleCopyLink = async () => {
    if (!pharmacy) return;
    const url = getStoreUrl(pharmacy.slug);
    await navigator.clipboard.writeText(url);
    setMessage({ type: "success", text: "Link copied to clipboard" });
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-8 bg-slate-200 rounded w-1/4" />
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="h-32 bg-slate-200 rounded" />
            <div className="h-32 bg-slate-200 rounded" />
          </div>
          <div className="h-32 bg-slate-200 rounded" />
        </div>
      </div>
    );
  }

  if (!pharmacy) {
    return (
      <div className="mx-auto max-w-4xl text-center py-12">
        <AlertCircle className="mx-auto h-12 w-12 text-slate-300" />
        <h2 className="mt-4 text-xl font-semibold text-slate-900">Unable to load pharmacy</h2>
        <p className="mt-1 text-sm text-slate-500">Please try again later</p>
      </div>
    );
  }

  const storeUrl = getStoreUrl(pharmacy.slug);
  const qrUrl = getQRCodeUrl(pharmacy.slug, qrFormat);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Public Store Management</h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage how your pharmacy appears to customers on the public storefront
          </p>
        </div>
        <div className="flex items-center gap-2">
          <PharmacyProfileButton
            slug={pharmacy.slug}
            pharmacyName={pharmacy.pharmacy_name}
            variant="outline"
            size="sm"
            openInNewTab
          />
          {pharmacy.is_public && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 border border-emerald-200">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Published
            </span>
          )}
        </div>
      </div>

      {message && (
        <div className={`rounded-lg p-4 flex items-center gap-3 ${
          message.type === "success" ? "bg-emerald-50 border border-emerald-200 text-emerald-700" : "bg-rose-50 border border-rose-200 text-rose-700"
        }`}>
          {message.type === "success" ? <Check className="h-5 w-5 flex-shrink-0" /> : <AlertCircle className="h-5 w-5 flex-shrink-0" />}
          <p className="text-sm">{message.text}</p>
          <button onClick={() => setMessage(null)} className="ml-auto text-sm hover:underline">Dismiss</button>
        </div>
      )}

      {/* Tabs */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <nav className="border-b border-slate-200" aria-label="Public store management tabs">
          <ul className="flex flex-wrap -mb-px" role="tablist">
            {[
              { id: "preview", label: "Preview", icon: Eye },
              { id: "profile", label: "Profile", icon: ImageIcon },
              { id: "settings", label: "Visibility", icon: Eye },
              { id: "qr", label: "QR Code", icon: Download },
            ].map((tab) => (
              <li key={tab.id} role="presentation">
                <button
                  role="tab"
                  className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    tab.id === "preview"
                      ? "border-teal-700 text-teal-700"
                      : "border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300"
                  }`}
                >
                  <tab.icon className="inline h-4 w-4 mr-2" />
                  {tab.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        <div className="p-6">
          {/* Preview Tab */}
          <div role="tabpanel" id="preview-panel">
            <div className="space-y-6">
              {/* Store URL */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">Public Store URL</label>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={storeUrl}
                    readOnly
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm bg-slate-50"
                  />
                  <button
                    onClick={handleCopyLink}
                    className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 transition-colors text-sm font-medium"
                  >
                    Copy
                  </button>
                  <a
                    href={storeUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-4 py-2 rounded-lg bg-teal-700 text-white hover:bg-teal-800 transition-colors text-sm font-medium"
                  >
                    Open
                  </a>
                </div>
              </div>

              {/* Preview Card */}
              <div className="rounded-lg border border-slate-200 overflow-hidden">
                {pharmacy.cover_image && (
                  <img src={pharmacy.cover_image} alt="" className="w-full h-48 object-cover" />
                )}
                <div className="p-6">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      {pharmacy.logo && (
                        <img src={pharmacy.logo} alt="" className="h-16 w-16 rounded-xl border border-slate-200 object-cover mb-3" />
                      )}
                      <div className="flex flex-wrap items-baseline gap-3">
                        <h3 className="text-2xl font-bold text-slate-900">{pharmacy.pharmacy_name}</h3>
                        {pharmacy.verification_status === "verified" && (
                          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-700 border border-emerald-200">
                            <span className="h-4 w-4 rounded-full bg-emerald-500" /> Verified
                          </span>
                        )}
                        <span className="text-sm text-slate-500 capitalize">{pharmacy.business_type.replace("_", " ")}</span>
                      </div>
                      {pharmacy.description && <p className="mt-3 text-sm text-slate-600">{pharmacy.description}</p>}
                    </div>
                    <QRCodeDisplay slug={pharmacy.slug} pharmacyName={pharmacy.pharmacy_name} size={100} showShare={false} />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Profile Tab */}
          <div role="tabpanel" id="profile-panel" className="hidden">
            <div className="space-y-6">
              <h3 className="text-lg font-semibold text-slate-900">Pharmacy Profile</h3>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Pharmacy Name</label>
                  <input
                    type="text"
                    value={pharmacy.pharmacy_name}
                    onChange={(e) => handleProfileUpdate("pharmacy_name", e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Business Type</label>
                  <select
                    value={pharmacy.business_type}
                    onChange={(e) => handleProfileUpdate("business_type", e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                  >
                    <option value="retail">Retail Pharmacy</option>
                    <option value="wholesale">Wholesale Pharmacy</option>
                    <option value="retail_wholesale">Retail & Wholesale</option>
                    <option value="hospital">Hospital Pharmacy</option>
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-slate-700 mb-1">Description</label>
                  <textarea
                    value={pharmacy.description}
                    onChange={(e) => handleProfileUpdate("description", e.target.value)}
                    rows={4}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
                    placeholder="Describe your pharmacy..."
                  />
                </div>
              </div>

              <div className="pt-4 border-t border-slate-200">
                <h4 className="text-lg font-semibold text-slate-900 mb-4">Images</h4>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-2">Logo</label>
                    {pharmacy.logo && (
                      <div className="relative w-24 h-24 rounded-lg border border-slate-200 overflow-hidden mb-2">
                        <img src={pharmacy.logo} alt="Logo" className="w-full h-full object-cover" />
                      </div>
                    )}
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => e.target.files?.[0] && handleImageUpload("logo", e.target.files[0])}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-2">Cover Image</label>
                    {pharmacy.cover_image && (
                      <div className="relative w-full h-32 rounded-lg border border-slate-200 overflow-hidden mb-2">
                        <img src={pharmacy.cover_image} alt="Cover" className="w-full h-full object-cover" />
                      </div>
                    )}
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => e.target.files?.[0] && handleImageUpload("cover_image", e.target.files[0])}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100"
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Settings Tab */}
          <div role="tabpanel" id="settings-panel" className="hidden">
            <div className="space-y-6">
              <h3 className="text-lg font-semibold text-slate-900">Visibility Settings</h3>
              <p className="text-sm text-slate-500">Control what information is shown on your public storefront</p>

              <div className="rounded-lg border border-slate-200 p-4 space-y-4">
                {[
                  { key: "show_operating_hours", label: "Operating Hours", description: "Show your pharmacy's opening hours" },
                  { key: "show_contact_number", label: "Contact Number", description: "Display your phone number" },
                  { key: "show_whatsapp", label: "WhatsApp Number", description: "Display your WhatsApp number" },
                  { key: "show_medicine_catalogue", label: "Medicine Catalogue", description: "Show your listed medicines" },
                  { key: "show_prices", label: "Medicine Prices", description: "Display selling prices in the catalogue" },
                ].map(({ key, label, description }) => (
                  <div key={key} className="flex items-center justify-between">
                    <div>
                      <label className="block text-sm font-medium text-slate-900">{label}</label>
                      <p className="text-xs text-slate-500">{description}</p>
                    </div>
                    <button
                      role="switch"
                      aria-checked={settings[key as keyof SettingsFormData]}
                      onClick={() => handleSettingsChange(key as keyof SettingsFormData, !settings[key as keyof SettingsFormData])}
                      className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 ${
                        settings[key as keyof SettingsFormData] ? "bg-teal-600" : "bg-slate-200"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          settings[key as keyof SettingsFormData] ? "translate-x-6" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </div>
                ))}
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={saving}
                className="w-full sm:w-auto px-6 py-2.5 rounded-lg bg-teal-700 text-white font-medium hover:bg-teal-800 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
              >
                {saving ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  "Save Settings"
                )}
              </button>
            </div>
          </div>

          {/* QR Code Tab */}
          <div role="tabpanel" id="qr-panel" className="hidden">
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-lg font-semibold text-slate-900">QR Code</h3>
                  <p className="text-sm text-slate-500">Share your public store profile with a scannable QR code</p>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-lg border border-slate-200 bg-slate-50">
                <div className="flex items-center gap-4">
                  <span className="text-sm font-medium text-slate-700">Format:</span>
                  <div className="flex gap-2">
                    {["svg", "png"].map((fmt) => (
                      <button
                        key={fmt}
                        onClick={() => setQrFormat(fmt as "svg" | "png")}
                        className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                          qrFormat === fmt
                            ? "bg-teal-700 text-white"
                            : "bg-white text-slate-700 border border-slate-300 hover:bg-slate-50"
                        }`}
                      >
                        {fmt.toUpperCase()}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleDownloadQR(qrFormat)}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 transition-colors text-sm font-medium"
                  >
                    <Download className="h-4 w-4" /> Download
                  </button>
                  <button
                    onClick={handleShare}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 transition-colors text-sm font-medium"
                  >
                    <Share2 className="h-4 w-4" /> Share
                  </button>
                  <button
                    onClick={handleCopyLink}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-700 text-white hover:bg-teal-800 transition-colors text-sm font-medium"
                  >
                    <Copy className="h-4 w-4" /> Copy Link
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-center gap-6">
                <div className="bg-white p-6 rounded-lg border border-slate-200">
                  <img src={qrUrl} alt={`QR code for ${pharmacy.pharmacy_name}`} className="h-64 w-64" />
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 p-4 bg-slate-50">
                <h4 className="font-medium text-slate-900 mb-2">How to use</h4>
                <ul className="text-sm text-slate-600 space-y-1">
                  <li>• Print and display at your pharmacy counter</li>
                  <li>• Add to business cards and promotional materials</li>
                  <li>• Share on WhatsApp or social media</li>
                  <li>• Customers scan to view your profile, medicines, and get directions</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}