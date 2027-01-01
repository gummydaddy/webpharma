"use client";

import Link from "next/link";
import { ExternalLink, MapPin, QrCode } from "lucide-react";
import { getStoreUrl } from "@/lib/domains";

interface PharmacyProfileButtonProps {
  slug: string;
  pharmacyName: string;
  variant?: "primary" | "secondary" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
  icon?: "external" | "map" | "qr";
  className?: string;
  openInNewTab?: boolean;
}

const variantStyles: Record<string, string> = {
  primary: "bg-teal-700 text-white hover:bg-teal-800",
  secondary: "bg-slate-100 text-slate-900 hover:bg-slate-200",
  outline: "border border-slate-300 text-slate-700 hover:bg-slate-50",
  ghost: "text-slate-600 hover:text-slate-900 hover:bg-slate-100",
};

const sizeStyles: Record<string, string> = {
  sm: "px-3 py-1.5 text-xs",
  md: "px-4 py-2 text-sm",
  lg: "px-6 py-3 text-base",
};

const iconComponents = {
  external: ExternalLink,
  map: MapPin,
  qr: QrCode,
};

export function PharmacyProfileButton({
  slug,
  pharmacyName,
  variant = "primary",
  size = "md",
  icon = "external",
  className = "",
  openInNewTab = true,
}: PharmacyProfileButtonProps) {
  const url = getStoreUrl(slug);
  const Icon = iconComponents[icon];

  if (openInNewTab) {
    return (
      <a
        href={url}
        target="_blank"
        rel="noopener noreferrer"
        className={`inline-flex items-center gap-2 rounded-lg font-medium transition-colors ${variantStyles[variant]} ${sizeStyles[size]} ${className}`}
        aria-label={`View ${pharmacyName} public profile`}
      >
        <Icon className="h-4 w-4" aria-hidden="true" />
        <span>View Profile</span>
      </a>
    );
  }

  return (
    <Link
      href={url}
      className={`inline-flex items-center gap-2 rounded-lg font-medium transition-colors ${variantStyles[variant]} ${sizeStyles[size]} ${className}`}
      aria-label={`View ${pharmacyName} public profile`}
    >
      <Icon className="h-4 w-4" aria-hidden="true" />
      <span>View Profile</span>
    </Link>
  );
}