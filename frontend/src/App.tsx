import { MotionConfig } from "framer-motion";
import { lazy, Suspense } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import CursorGlow from "./components/ui/CursorGlow";
import { Navbar, VerifyBanner } from "./components/ui/Chrome";
import { Forgot, Login, Register, Reset, Verify } from "./pages/Auth";
import Landing from "./pages/Landing";

const Analyze = lazy(() => import("./pages/Analyze")); // code-split: charts load only on the dashboard
const History = lazy(() => import("./pages/History"));

export default function App() {
  const { pathname } = useLocation();
  return (
    <MotionConfig reducedMotion="user">
      <CursorGlow />
      <div className="relative z-10 min-h-screen">
        <Navbar />
        <VerifyBanner />
        <Suspense fallback={<div className="p-12 text-sm text-zinc-500">Loading…</div>}>
          <Routes location={pathname}>
            <Route path="/" element={<Landing />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/history" element={<History />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/forgot" element={<Forgot />} />
            <Route path="/reset" element={<Reset />} />
            <Route path="/verify" element={<Verify />} />
            <Route path="*" element={<Landing />} />
          </Routes>
        </Suspense>
      </div>
    </MotionConfig>
  );
}
