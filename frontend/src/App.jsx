import { Navigate, Route, Routes } from "react-router-dom";
import LandingPage from "./LandingPage";
import { MerchantPortal, ReviewerDashboard } from "./portals";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/merchant" element={<MerchantPortal />} />
      <Route path="/reviewer" element={<ReviewerDashboard />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
