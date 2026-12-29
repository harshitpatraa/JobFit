import { FileText } from "lucide-react";
import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { asApiError, resendVerification } from "../../lib/api";
import { useAuth } from "../../lib/AuthContext";

export function Navbar() {
  const { pathname } = useLocation();
  const { user, logout } = useAuth();
  const home = pathname === "/";
  const link = (id: string, label: string) => (home ? <a href={`#${id}`} className="hidden text-sm text-zinc-400 transition hover:text-white sm:block">{label}</a> : null);
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-black/60 backdrop-blur-xl">
      <nav className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6" aria-label="Main">
        <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight"><span className="grid h-7 w-7 place-items-center rounded-lg bg-white text-black"><FileText size={16} /></span>Resume Analyzer</Link>
        <div className="flex items-center gap-7">
          {link("features", "Features")}{link("how", "How it works")}{link("faq", "FAQ")}
          {user ? (
            <>
              <Link to="/history" className="text-sm text-zinc-400 transition hover:text-white">History</Link>
              <button type="button" onClick={logout} className="text-sm text-zinc-400 transition hover:text-white">Sign out</button>
            </>
          ) : <Link to="/login" className="text-sm text-zinc-400 transition hover:text-white">Sign in</Link>}
          <Link to="/analyze" className="btn-primary !py-2">Analyze resume</Link>
        </div>
      </nav>
    </header>
  );
}

export function VerifyBanner() {
  const { user } = useAuth();
  const [msg, setMsg] = useState<string | null>(null);
  if (!user || user.is_verified) return null;
  const resend = async () => { try { await resendVerification(); setMsg("Sent. Check your inbox."); } catch (e) { setMsg(asApiError(e).message); } };
  return (
    <div role="status" className="border-b border-white/10 bg-white/[0.04] px-6 py-2.5 text-center text-sm text-zinc-300">
      Confirm your email to secure your account. {msg ?? <button type="button" onClick={resend} className="underline underline-offset-4 hover:text-white">Resend the link</button>}
    </div>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-ink-line">
      <div className="mx-auto flex max-w-6xl flex-col justify-between gap-2 px-6 py-8 text-sm text-zinc-500 sm:flex-row">
        <span>Resume Analyzer</span><span>Scores are guidance, not a guarantee of any hiring outcome.</span>
      </div>
    </footer>
  );
}
