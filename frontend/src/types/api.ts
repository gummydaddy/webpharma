export interface ApiEnvelope<T> {
  success: boolean;
  message: string;
  data: T;
  meta?: {
    count?: number;
    page?: number;
    page_size?: number;
    total_pages?: number;
  };
}

export interface MedicineVariant {
  id: string;
  medicine: string;
  variant_name: string;
  strength: string;
  dosage_form: string;
  route: string;
  pack_size: string | null;
  pack_unit: string;
  barcode: string;
  hsn_code: string;
  is_active: boolean;
}

export interface Medicine {
  id: string;
  brand_name: string;
  generic_name: string;
  description: string;
  manufacturer_name: string | null;
  dosage_form: string;
  category_name: string;
  catalogue_status: string;
  prescription_classification: string;
  variants: MedicineVariant[];
}

export interface PharmacyProfile {
  id: string;
  pharmacy_name: string;
  slug: string;
  description: string;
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

export interface PharmacyDocument {
  id: string;
  document_type: string;
  document_number: string;
  issuing_authority: string;
  issue_date: string | null;
  expiry_date: string | null;
  file_key: string;
  verification_status: string;
  rejection_reason: string;
}

export interface InventoryItem {
  id: string;
  medicine_variant: string;
  variant: MedicineVariant;
  mrp: string;
  selling_price: string;
  purchase_price: string | null;
  available_stock: number;
  low_stock_threshold: number;
  is_active: boolean;
  allow_public_display: boolean;
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  slug: string;
  description: string;
  monthly_price: string;
  annual_price: string;
  max_medicines: number;
  max_staff: number;
  features: Record<string, boolean>;
}

export interface CatalogueSubmission {
  id: string;
  source_type: string;
  raw_data: Record<string, unknown>;
  normalized_data: Record<string, unknown>;
  possible_duplicates: Array<{
    medicine_id: string;
    variant_id: string;
    brand_name: string;
    generic_name: string;
    match_type: string;
    score: number;
  }>;
  status: string;
  confidence_score: string | null;
  created_at: string;
}
