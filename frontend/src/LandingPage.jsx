import { Link } from "react-router-dom";

export default function LandingPage() {
  return (
    <main className="min-h-screen bg-slate-950 px-5 py-10 text-white">
      <section className="mx-auto flex min-h-[calc(100vh-5rem)] max-w-5xl flex-col items-center justify-center">
        <div className="mb-10 text-center">
          <p className="text-sm font-semibold uppercase tracking-wide text-blue-300">Playto Pay</p>
          <h1 className="mt-3 text-4xl font-semibold">KYC Onboarding</h1>
        </div>

        <div className="grid w-full gap-6 md:grid-cols-2">
          <div className="rounded-lg bg-white p-8 text-slate-950 shadow-xl">
            <h2 className="text-2xl font-semibold">Merchant Portal</h2>
            <p className="mt-3 text-sm leading-6 text-slate-600">
              Complete business profile details, upload verification documents, and submit KYC for review.
            </p>
            <Link className="btn-primary mt-8 inline-flex" to="/merchant">
              Open Merchant Portal
            </Link>
          </div>

          <div className="rounded-lg bg-white p-8 text-slate-950 shadow-xl">
            <h2 className="text-2xl font-semibold">Reviewer Dashboard</h2>
            <p className="mt-3 text-sm leading-6 text-slate-600">
              Review submitted merchants, monitor SLA status, and approve, reject, or request more information.
            </p>
            <Link className="btn-primary mt-8 inline-flex" to="/reviewer">
              Open Reviewer Dashboard
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
