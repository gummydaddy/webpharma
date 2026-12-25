"use client";

import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, SubscriptionPlan } from "@/types/api";

export default function SubscriptionPage() {
  const { data: plansRes } = useQuery({
    queryKey: ["subscription-plans"],
    queryFn: () => apiFetch<ApiEnvelope<SubscriptionPlan[]>>("subscriptions/plans/"),
  });

  const { data: currentRes } = useQuery({
    queryKey: ["subscription-current"],
    queryFn: () => apiFetch<ApiEnvelope<{ subscription: { status: string; plan: SubscriptionPlan } | null }>>("subscriptions/current/"),
  });

  const plans = plansRes?.data || [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Subscription & Billing</h1>
        <p className="mt-1 text-sm text-slate-600">
          Subscriptions activate only after verified payment webhook confirmation.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <p className="text-xs font-medium uppercase text-slate-500">Current Plan</p>
        <p className="mt-1 text-lg font-semibold text-slate-900">
          {currentRes?.data?.subscription
            ? `${currentRes.data.subscription.plan.name} (${currentRes.data.subscription.status})`
            : "No active subscription"}
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {plans.map((plan) => (
          <div key={plan.id} className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="text-lg font-semibold text-slate-900">{plan.name}</h2>
            <p className="mt-1 text-sm text-slate-600">{plan.description}</p>
            <p className="mt-4 text-2xl font-bold text-slate-900">₹{plan.monthly_price}/mo</p>
            <p className="mt-2 text-xs text-slate-500">
              Up to {plan.max_medicines.toLocaleString()} medicines · {plan.max_staff} staff
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
