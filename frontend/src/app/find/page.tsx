"use client";
import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { leadsApi } from "@/lib/api";
import { SearchJob } from "@/types";
import { Search, MapPin, Building2, Loader2, CheckCircle2, XCircle, Clock, ArrowRight } from "lucide-react";
import toast from "react-hot-toast";
import { format } from "date-fns";
import Link from "next/link";

const BUSINESS_TYPES = [
  "Restaurant", "Dentist", "Plumber", "Electrician", "Gym / Fitness Studio",
  "Hair Salon", "Auto Repair Shop", "Law Firm", "Real Estate Agency",
  "Accounting Firm", "Veterinarian", "Chiropractor", "Photography Studio",
  "Wedding Venue", "Landscaping Company", "Construction Company",
  "HVAC Company", "Cleaning Service", "Bakery", "Coffee Shop",
];

function JobStatusCard({ job }: { job: SearchJob }) {
  const icons = {
    pending: <Clock size={15} className="text-[#94a3b8]" />,
    running: <Loader2 size={15} className="text-[#3b82f6] animate-spin" />,
    completed: <CheckCircle2 size={15} className="text-[#10b981]" />,
    failed: <XCircle size={15} className="text-[#ef4444]" />,
  };

  const colors = {
    pending: "#94a3b8",
    running: "#3b82f6",
    completed: "#10b981",
    failed: "#ef4444",
  };

  const color = colors[job.status] || "#94a3b8";

  return (
    <div className="card p-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: `${color}20` }}
        >
          {icons[job.status]}
        </div>
        <div>
          <p className="text-sm font-medium">
            {job.business_type} in {job.city}, {job.country}
          </p>
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5">
            {job.status === "completed"
              ? `${job.leads_found} found · ${job.leads_qualified} qualified`
              : job.status === "running"
              ? "Searching and analyzing…"
              : job.status === "failed"
              ? job.error_message || "Search failed"
              : "Queued"}
          </p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <span className="text-xs text-[var(--color-text-faint)]">
          {format(new Date(job.created_at), "HH:mm")}
        </span>
        {job.status === "completed" && job.leads_found > 0 && (
          <Link
            href={`/leads?job=${job.id}`}
            className="text-xs text-[var(--color-brand)] hover:underline flex items-center gap-1"
          >
            View leads <ArrowRight size={11} />
          </Link>
        )}
      </div>
    </div>
  );
}

export default function FindLeadsPage() {
  const qc = useQueryClient();
  const [city, setCity] = useState("");
  const [country, setCountry] = useState("United States");
  const [businessType, setBusinessType] = useState("");
  const [customType, setCustomType] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);

  const { data: jobs = [] } = useQuery({
    queryKey: ["search-jobs"],
    queryFn: leadsApi.listJobs,
    refetchInterval: 5_000,
  });

  // Poll active job
  const { data: activeJob } = useQuery({
    queryKey: ["job", activeJobId],
    queryFn: () => leadsApi.getJob(activeJobId!),
    enabled: !!activeJobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "running" || status === "pending" ? 2000 : false;
    },
  });

  useEffect(() => {
    if (activeJob?.status === "completed") {
      toast.success(`Found ${activeJob.leads_found} leads (${activeJob.leads_qualified} qualified)`);
      qc.invalidateQueries({ queryKey: ["leads"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["search-jobs"] });
    }
  }, [activeJob?.status]);

  const searchMutation = useMutation({
    mutationFn: leadsApi.search,
    onSuccess: (job) => {
      setActiveJobId(job.id);
      toast.success("Search started! Analyzing businesses…");
      qc.invalidateQueries({ queryKey: ["search-jobs"] });
    },
    onError: () => toast.error("Failed to start search"),
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const type = businessType === "__custom__" ? customType : businessType;
    if (!city || !country || !type) {
      toast.error("Please fill in all fields");
      return;
    }
    searchMutation.mutate({ city, country, business_type: type });
  };

  const isRunning = activeJob?.status === "running" || activeJob?.status === "pending";

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Find Leads</h1>
        <p className="text-sm text-[var(--color-text-muted)] mt-0.5">
          Search for businesses and let AI analyze their websites for you.
        </p>
      </div>

      {/* Search Form */}
      <div className="card p-6">
        <form onSubmit={handleSearch} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">City</label>
              <div className="relative">
                <MapPin size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-faint)]" />
                <input
                  className="input pl-8"
                  placeholder="e.g. Austin, Chicago, London"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                />
              </div>
            </div>
            <div>
              <label className="label">Country</label>
              <input
                className="input"
                placeholder="e.g. United States"
                value={country}
                onChange={(e) => setCountry(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="label">Business Type</label>
            <div className="relative">
              <Building2 size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-faint)]" />
              <select
                className="input pl-8 appearance-none"
                value={businessType}
                onChange={(e) => setBusinessType(e.target.value)}
                style={{ background: "var(--color-surface-2)" }}
              >
                <option value="">Select a business type…</option>
                {BUSINESS_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
                <option value="__custom__">Custom type…</option>
              </select>
            </div>
          </div>

          {businessType === "__custom__" && (
            <div>
              <label className="label">Custom Business Type</label>
              <input
                className="input"
                placeholder="e.g. Wedding photographer, Tax advisor…"
                value={customType}
                onChange={(e) => setCustomType(e.target.value)}
              />
            </div>
          )}

          <div
            className="rounded-lg p-4 text-xs space-y-1"
            style={{ background: "rgba(16,185,129,0.06)", border: "1px solid rgba(16,185,129,0.15)" }}
          >
            <p className="font-medium text-[#10b981]">What happens next:</p>
            <p className="text-[var(--color-text-muted)]">① Scrape businesses from Google Maps, Yelp, Yellow Pages</p>
            <p className="text-[var(--color-text-muted)]">② AI analyzes each website and scores the lead (1–10)</p>
            <p className="text-[var(--color-text-muted)]">③ Email addresses extracted from websites</p>
            <p className="text-[var(--color-text-muted)]">④ Qualified leads saved to your database</p>
          </div>

          <button
            type="submit"
            className="btn-primary w-full flex items-center justify-center gap-2 py-2.5"
            disabled={searchMutation.isPending || isRunning}
          >
            {isRunning ? (
              <>
                <Loader2 size={15} className="animate-spin" />
                Searching and analyzing…
              </>
            ) : (
              <>
                <Search size={15} />
                Start Lead Search
              </>
            )}
          </button>
        </form>

        {/* Active job progress */}
        {activeJob && (activeJob.status === "running" || activeJob.status === "pending") && (
          <div
            className="mt-4 rounded-lg p-4"
            style={{ background: "rgba(59,130,246,0.06)", border: "1px solid rgba(59,130,246,0.15)" }}
          >
            <div className="flex items-center gap-2 mb-2">
              <Loader2 size={14} className="text-[#3b82f6] animate-spin" />
              <span className="text-sm font-medium text-[#60a5fa]">Searching in progress…</span>
            </div>
            <div
              className="h-1.5 rounded-full overflow-hidden"
              style={{ background: "rgba(59,130,246,0.15)" }}
            >
              <div
                className="h-full rounded-full animate-pulse-soft"
                style={{ width: "60%", background: "#3b82f6" }}
              />
            </div>
            <p className="text-xs text-[var(--color-text-muted)] mt-2">
              This takes 2–5 minutes depending on results found
            </p>
          </div>
        )}
      </div>

      {/* Recent jobs */}
      {jobs.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-medium text-[var(--color-text-muted)] uppercase tracking-wider">
            Recent Searches
          </h2>
          {jobs.slice(0, 8).map((job: SearchJob) => (
            <JobStatusCard key={job.id} job={job} />
          ))}
        </div>
      )}
    </div>
  );
}
