"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import type { ApiEnvelope, SubscriptionPlan } from "@/types/api";

export default function SubscriptionPage() {
  const queryClient = useQueryClient();

  const { data: plansRes } = useQuery({
    queryKey: ["subscription-plans"],
    queryFn: () => apiFetch<ApiEnvelope<SubscriptionPlan[]>>("subscriptions/plans/"),
  });

  const { data: currentRes } = useQuery({
    queryKey: ["subscription-current"],
    queryFn: () =>
      apiFetch<ApiEnvelope<{ subscription: { status: string; plan: SubscriptionPlan } | null }>>("subscriptions/current/"),
  });

  const checkoutMutation = useMutation({
    mutationFn: ({ planSlug, billingCycle }: { planSlug: string; billingCycle: "monthly" | "annual" }) =>
      apiFetch("subscriptions/checkout/", {
        method: "POST",
        body: JSON.stringify({ plan_slug: planSlug, billing_cycle: billingCycle }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscription-current"] });
    },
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
          <div key={plan.id} className="rounded-xl border border-slate-200 bg-white p-5 flex flex-col">
            <h2 className="text-lg font-semibold text-slate-900">{plan.name}</h2>
            <p className="mt-1 text-sm text-slate-600">{plan.description}</p>
            <p className="mt-4 text-2xl font-bold text-slate-900">₹{plan.monthly_price}/mo</p>
            <p className="mt-2 text-xs text-slate-500">
              Up to {plan.max_medicines.toLocaleString()} medicines · {plan.max_staff} staff
            </p>
            <div className="mt-auto pt-4 space-y-2">
              <button
                onClick={() => checkoutMutation.mutate({ planSlug: plan.slug, billingCycle: "monthly" })}
                disabled={checkoutMutation.isPending}
                className="w-full rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
              >
                {checkoutMutation.isPending ? "Subscribing..." : `Subscribe Monthly — ₹${plan.monthly_price}/mo`}
              </button>
              <button
                onClick={() => checkoutMutation.mutate({ planSlug: plan.slug, billingCycle: "annual" })}
                disabled={checkoutMutation.isPending}
                className="w-full rounded-lg border border-slate-300 text-slate-700 px-4 py-2 text-sm font-semibold hover:bg-slate-50 disabled:opacity-60"
              >
                Subscribe Annually — ₹{plan.annual_price}/yr
              </button>
            </div>
          </div>
        ))}
      </div>

      {checkoutMutation.isError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          Failed to initiate checkout: {checkoutMutation.error instanceof Error ? checkoutMutation.error.message : "Unknown error"}
        </div>
      )}
    </div>
  );
}