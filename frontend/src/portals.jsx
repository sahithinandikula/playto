import React, { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api/v1";

const statusStyles = {
  draft: "bg-slate-100 text-slate-700 ring-slate-200",
  submitted: "bg-blue-50 text-blue-700 ring-blue-200",
  under_review: "bg-amber-50 text-amber-700 ring-amber-200",
  approved: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  rejected: "bg-rose-50 text-rose-700 ring-rose-200",
  more_info_requested: "bg-violet-50 text-violet-700 ring-violet-200"
};

function formatStatus(status) {
  return status ? status.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase()) : "Unknown";
}

async function apiFetch(path, { token, body, method = "GET", isForm = false } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Token ${token}`;
  if (body && !isForm) headers["Content-Type"] = "application/json";

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined
  });

  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { error: text.startsWith("<!DOCTYPE") ? "Server returned an HTML error page." : "Server returned an invalid response." };
  }
  if (!response.ok) {
    throw new Error(data?.error || "Request failed.");
  }
  return data;
}

function LoginForm({ expectedRole, storageKey, onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const auth = await apiFetch("/auth/login/", {
        method: "POST",
        body: { username, password }
      });
      if (auth.role !== expectedRole) {
        throw new Error(`This portal requires a ${expectedRole} account.`);
      }
      localStorage.setItem(storageKey, JSON.stringify(auth));
      onLogin(auth);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md items-center px-5">
      <form onSubmit={submit} className="w-full rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-6">
          <p className="text-sm font-semibold uppercase tracking-wide text-payblue">Playto Pay</p>
          <h1 className="mt-1 text-2xl font-semibold text-ink">
            {expectedRole === "merchant" ? "Merchant Portal" : "Reviewer Dashboard"}
          </h1>
        </div>
        <label className="field-label" htmlFor={`${expectedRole}-username`}>Username</label>
        <input
          id={`${expectedRole}-username`}
          className="field-input"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          autoComplete="username"
          required
        />
        <label className="field-label mt-4" htmlFor={`${expectedRole}-password`}>Password</label>
        <input
          id={`${expectedRole}-password`}
          className="field-input"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          required
        />
        {error && <p className="mt-4 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
        <button className="btn-primary mt-6 w-full" disabled={loading}>
          {loading ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </div>
  );
}

function StatusBadge({ status }) {
  return (
    <span className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ring-1 ${statusStyles[status] || statusStyles.draft}`}>
      {formatStatus(status)}
    </span>
  );
}

function Header({ title, auth, onLogout }) {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-payblue">Playto Pay</p>
          <h1 className="text-xl font-semibold text-ink">{title}</h1>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm text-slate-600">{auth.username}</span>
          <button className="btn-secondary" onClick={onLogout}>Sign out</button>
        </div>
      </div>
    </header>
  );
}

export function MerchantPortal() {
  const storageKey = "playtopay_merchant_auth";
  const [auth, setAuth] = useState(() => JSON.parse(localStorage.getItem(storageKey) || "null"));
  const [submission, setSubmission] = useState(null);
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const canSubmit = submission && ["draft", "more_info_requested"].includes(submission.status);
  const steps = ["Personal", "Business", "Documents"];

  useEffect(() => {
    if (!auth) return;
    loadSubmission();
  }, [auth]);

  async function loadSubmission() {
    setError("");
    try {
      const data = await apiFetch("/kyc/my-submission/", { token: auth.token });
      setSubmission(data);
      setForm({
        full_name: data.full_name || "",
        email: data.email || "",
        phone: data.phone || "",
        business_name: data.business_name || "",
        business_type: data.business_type || "",
        monthly_volume_usd: data.monthly_volume_usd || "0.00"
      });
    } catch (err) {
      setError(err.message);
    }
  }

  function logout() {
    localStorage.removeItem(storageKey);
    setAuth(null);
    setSubmission(null);
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function saveDraft() {
    setSaving(true);
    setError("");
    const payload = new FormData();
    Object.entries(form).forEach(([key, value]) => payload.append(key, value ?? ""));
    ["pan_document", "aadhaar_document", "bank_statement"].forEach((key) => {
      if (form[key]) payload.append(key, form[key]);
    });

    try {
      const data = await apiFetch("/kyc/my-submission/", {
        token: auth.token,
        method: "PUT",
        body: payload,
        isForm: true
      });
      setSubmission(data);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setSaving(false);
    }
  }

  async function submitKyc() {
    setSaving(true);
    setError("");
    try {
      await saveDraft();
      const data = await apiFetch("/kyc/my-submission/submit/", {
        token: auth.token,
        method: "POST"
      });
      setSubmission(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!auth) {
    return <LoginForm expectedRole="merchant" storageKey={storageKey} onLogin={setAuth} />;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header title="Merchant Portal" auth={auth} onLogout={logout} />
      <main className="mx-auto grid max-w-7xl gap-6 px-5 py-6 lg:grid-cols-[280px_1fr]">
        <aside className="rounded-lg border border-slate-200 bg-white p-5">
          <div className="mb-5 flex items-center justify-between">
            <span className="text-sm font-medium text-slate-600">Current status</span>
            {submission && <StatusBadge status={submission.status} />}
          </div>
          <div className="space-y-2">
            {steps.map((label, index) => (
              <button
                key={label}
                className={`w-full rounded-md px-3 py-2 text-left text-sm font-medium ${step === index ? "bg-blue-50 text-payblue" : "text-slate-600 hover:bg-slate-50"}`}
                onClick={() => setStep(index)}
              >
                {index + 1}. {label}
              </button>
            ))}
          </div>
          {submission?.status === "more_info_requested" && (
            <div className="mt-5 rounded-md border border-violet-200 bg-violet-50 p-3">
              <p className="text-sm font-semibold text-violet-800">Reviewer note</p>
              <p className="mt-1 text-sm text-violet-700">{submission.reviewer_note || "Additional information requested."}</p>
            </div>
          )}
        </aside>

        <section className="rounded-lg border border-slate-200 bg-white p-6">
          {error && <p className="mb-4 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
          {step === 0 && (
            <div className="grid gap-4 md:grid-cols-2">
              <TextField label="Full name" value={form.full_name} onChange={(v) => updateField("full_name", v)} />
              <TextField label="Email" value={form.email} onChange={(v) => updateField("email", v)} />
              <TextField label="Phone" value={form.phone} onChange={(v) => updateField("phone", v)} />
            </div>
          )}
          {step === 1 && (
            <div className="grid gap-4 md:grid-cols-2">
              <TextField label="Business name" value={form.business_name} onChange={(v) => updateField("business_name", v)} />
              <TextField label="Business type" value={form.business_type} onChange={(v) => updateField("business_type", v)} />
              <TextField label="Monthly volume USD" type="number" value={form.monthly_volume_usd} onChange={(v) => updateField("monthly_volume_usd", v)} />
            </div>
          )}
          {step === 2 && (
            <div className="grid gap-4 md:grid-cols-3">
              <FileField label="PAN document" currentUrl={submission?.pan_document_url} onChange={(file) => updateField("pan_document", file)} />
              <FileField label="Aadhaar document" currentUrl={submission?.aadhaar_document_url} onChange={(file) => updateField("aadhaar_document", file)} />
              <FileField label="Bank statement" currentUrl={submission?.bank_statement_url} onChange={(file) => updateField("bank_statement", file)} />
            </div>
          )}
          <div className="mt-8 flex flex-wrap gap-3">
            <button className="btn-secondary" onClick={() => setStep(Math.max(step - 1, 0))} disabled={step === 0}>Back</button>
            <button className="btn-secondary" onClick={() => setStep(Math.min(step + 1, steps.length - 1))} disabled={step === steps.length - 1}>Next</button>
            <button className="btn-secondary" onClick={saveDraft} disabled={!canSubmit || saving}>{saving ? "Saving..." : "Save"}</button>
            <button className="btn-primary" onClick={submitKyc} disabled={!canSubmit || saving}>Submit KYC</button>
          </div>
        </section>
      </main>
    </div>
  );
}

function TextField({ label, value, onChange, type = "text" }) {
  return (
    <label>
      <span className="field-label">{label}</span>
      <input className="field-input" type={type} value={value || ""} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function FileField({ label, currentUrl, onChange }) {
  return (
    <label className="block rounded-lg border border-slate-200 p-4">
      <span className="field-label">{label}</span>
      {currentUrl && (
        <a className="mb-3 block text-sm font-medium text-payblue hover:underline" href={currentUrl} target="_blank" rel="noreferrer">
          View uploaded file
        </a>
      )}
      <input
        className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-md file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-sm file:font-medium file:text-slate-700"
        type="file"
        accept="application/pdf,image/jpeg,image/png"
        onChange={(event) => onChange(event.target.files?.[0])}
      />
    </label>
  );
}

export function ReviewerDashboard() {
  const storageKey = "playtopay_reviewer_auth";
  const [auth, setAuth] = useState(() => JSON.parse(localStorage.getItem(storageKey) || "null"));
  const [metrics, setMetrics] = useState(null);
  const [queue, setQueue] = useState([]);
  const [selected, setSelected] = useState(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!auth) return;
    loadReviewerData();
  }, [auth]);

  async function loadReviewerData() {
    setError("");
    try {
      const [metricsData, queueData] = await Promise.all([
        apiFetch("/reviewer/metrics/", { token: auth.token }),
        apiFetch("/reviewer/queue/", { token: auth.token })
      ]);
      setMetrics(metricsData);
      setQueue(queueData);
      if (selected) {
        const refreshed = queueData.find((item) => item.id === selected.id);
        setSelected(refreshed || null);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  async function chooseSubmission(submission) {
    setError("");
    try {
      const data = await apiFetch(`/reviewer/queue/${submission.id}/`, { token: auth.token });
      setSelected(data);
      setNote(data.reviewer_note || "");
    } catch (err) {
      setError(err.message);
    }
  }

  async function transition(status) {
    if (!selected) return;
    setError("");
    try {
      const data = await apiFetch(`/reviewer/queue/${selected.id}/transition/`, {
        token: auth.token,
        method: "POST",
        body: { status, reviewer_note: note }
      });
      setSelected(data);
      await loadReviewerData();
    } catch (err) {
      setError(err.message);
    }
  }

  function logout() {
    localStorage.removeItem(storageKey);
    setAuth(null);
    setSelected(null);
  }

  if (!auth) {
    return <LoginForm expectedRole="reviewer" storageKey={storageKey} onLogin={setAuth} />;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header title="Reviewer Dashboard" auth={auth} onLogout={logout} />
      <main className="mx-auto max-w-7xl px-5 py-6">
        {error && <p className="mb-4 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
        <div className="grid gap-3 md:grid-cols-3">
          <Metric label="Queue count" value={metrics?.in_queue ?? 0} />
          <Metric label="Avg time" value={`${metrics?.avg_time_in_queue_hours ?? 0}h`} />
          <Metric label="Approval rate" value={`${metrics?.approval_rate_7d ?? 0}%`} />
        </div>
        <div className="mt-6 grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
          <section className="overflow-hidden rounded-lg border border-slate-200 bg-white">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  <Th>Merchant</Th>
                  <Th>Business</Th>
                  <Th>Status</Th>
                  <Th>Submitted</Th>
                  <Th>SLA</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {queue.map((submission) => (
                  <tr
                    key={submission.id}
                    className="cursor-pointer hover:bg-blue-50"
                    onClick={() => chooseSubmission(submission)}
                  >
                    <Td>{submission.merchant_username}</Td>
                    <Td>{submission.business_name || "Pending"}</Td>
                    <Td><StatusBadge status={submission.status} /></Td>
                    <Td>{submission.submitted_at ? new Date(submission.submitted_at).toLocaleString() : "Not submitted"}</Td>
                    <Td>{submission.sla_breached && <span className="rounded-full bg-rose-100 px-2 py-1 text-xs font-bold text-rose-700">SLA BREACHED</span>}</Td>
                  </tr>
                ))}
                {queue.length === 0 && (
                  <tr>
                    <td className="px-4 py-8 text-center text-sm text-slate-500" colSpan="5">No submissions in queue.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>
          <ReviewerDetail submission={selected} note={note} setNote={setNote} transition={transition} />
        </div>
      </main>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-ink">{value}</p>
    </div>
  );
}

function ReviewerDetail({ submission, note, setNote, transition }) {
  const canReview = submission?.status === "under_review";
  const canStartReview = submission?.status === "submitted";

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      {!submission ? (
        <p className="text-sm text-slate-500">Select a submission to review.</p>
      ) : (
        <>
          <div className="mb-4 flex items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-ink">{submission.business_name || submission.full_name}</h2>
              <p className="text-sm text-slate-500">{submission.email}</p>
            </div>
            <StatusBadge status={submission.status} />
          </div>
          <dl className="grid gap-3 text-sm md:grid-cols-2">
            <Info label="Full name" value={submission.full_name} />
            <Info label="Phone" value={submission.phone} />
            <Info label="Business type" value={submission.business_type} />
            <Info label="Monthly volume" value={`$${submission.monthly_volume_usd}`} />
          </dl>
          <div className="mt-5 grid gap-2 text-sm">
            <DocLink label="PAN document" url={submission.pan_document_url} />
            <DocLink label="Aadhaar document" url={submission.aadhaar_document_url} />
            <DocLink label="Bank statement" url={submission.bank_statement_url} />
          </div>
          <label className="mt-5 block">
            <span className="field-label">Reviewer note</span>
            <textarea
              className="field-input min-h-28"
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
          </label>
          <div className="mt-4 flex flex-wrap gap-2">
            {canStartReview && <button className="btn-primary" onClick={() => transition("under_review")}>Start review</button>}
            <button className="btn-success" disabled={!canReview} onClick={() => transition("approved")}>Approve</button>
            <button className="btn-danger" disabled={!canReview} onClick={() => transition("rejected")}>Reject</button>
            <button className="btn-secondary" disabled={!canReview} onClick={() => transition("more_info_requested")}>Request Info</button>
          </div>
        </>
      )}
    </section>
  );
}

function Info({ label, value }) {
  return (
    <div>
      <dt className="font-medium text-slate-500">{label}</dt>
      <dd className="mt-1 text-slate-900">{value || "Not provided"}</dd>
    </div>
  );
}

function DocLink({ label, url }) {
  return url ? (
    <a className="font-medium text-payblue hover:underline" href={url} target="_blank" rel="noreferrer">{label}</a>
  ) : (
    <span className="text-slate-500">{label}: not uploaded</span>
  );
}

function Th({ children }) {
  return <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">{children}</th>;
}

function Td({ children }) {
  return <td className="px-4 py-3 text-sm text-slate-700">{children}</td>;
}
