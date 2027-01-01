"use client";

import { useState } from "react";
import { Download, Check, Share2, Copy } from "lucide-react";
import { getQRCodeUrl, getShareUrl } from "@/lib/domains";

interface QRCodeDisplayProps {
  slug: string;
  pharmacyName: string;
  size?: number;
  showDownload?: boolean;
  showShare?: boolean;
  className?: string;
}

export function QRCodeDisplay({
  slug,
  pharmacyName,
  size = 120,
  showDownload = true,
  showShare = true,
  className = "",
}: QRCodeDisplayProps) {
  const [copied, setCopied] = useState(false);
  const [shareUrl] = useState(() => getShareUrl(slug, pharmacyName).url);
  const svgUrl = getQRCodeUrl(slug, "svg");
  const pngUrl = getQRCodeUrl(slug, "png");

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback for older browsers
      const textarea = document.createElement("textarea");
      textarea.value = shareUrl;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleShare = async () => {
    const { url, title } = getShareUrl(slug, pharmacyName);
    if (navigator.share) {
      try {
        await navigator.share({ title, url });
        return;
      } catch {
        // User cancelled or error
      }
    }
    // Fallback to copy
    handleCopy();
  };

  const handleDownload = (format: "svg" | "png") => {
    const url = format === "svg" ? svgUrl : pngUrl;
    const a = document.createElement("a");
    a.href = url;
    a.download = `${slug}-qrcode.${format}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  return (
    <div className={`inline-flex flex-col items-center gap-3 ${className}`}>
      <div className="bg-white p-4 rounded-lg border border-slate-200 shadow-sm">
        <img
          src={svgUrl}
          alt={`QR code for ${pharmacyName}`}
          width={size}
          height={size}
          className="block"
        />
      </div>

      {(showDownload || showShare) && (
        <div className="flex items-center gap-2">
          {showDownload && (
            <>
              <button
                onClick={() => handleDownload("svg")}
                className="p-2 rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50 transition-colors"
                aria-label="Download QR code as SVG"
                title="Download SVG"
              >
                <Download className="h-4 w-4" />
              </button>
              <button
                onClick={() => handleDownload("png")}
                className="p-2 rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50 transition-colors"
                aria-label="Download QR code as PNG"
                title="Download PNG"
              >
                <Download className="h-4 w-4" />
              </button>
            </>
          )}

          {showShare && (
            <>
              <button
                onClick={handleShare}
                className="p-2 rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50 transition-colors"
                aria-label="Share pharmacy profile"
                title="Share"
              >
                <Share2 className="h-4 w-4" />
              </button>
              <button
                onClick={handleCopy}
                className="p-2 rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50 transition-colors"
                aria-label={copied ? "Copied!" : "Copy link"}
                title={copied ? "Copied!" : "Copy link"}
              >
                {copied ? <Check className="h-4 w-4 text-emerald-600" /> : <Copy className="h-4 w-4" />}
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}