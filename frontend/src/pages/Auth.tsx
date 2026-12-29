import { Loader2 } from "lucide-react";
import { FormEvent, ReactNode, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Field, inputCls } from "../components/dashboard/shared";
import { ErrorNote } from "../components/ui/bits";
import GoogleButton from "../components/ui/GoogleButton";
import { asApiError, forgotPassword, resetPassword, verifyEmail } from "../lib/api";
import { useAuth } from "../lib/AuthContext";

function Shell({ title, sub, children }: { title: string; sub?: string; children: ReactNode }) {
  return (
    <main className="mx-auto flex max-w-md flex-col px-6 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
      {sub && <p className="mt-2 text-zinc-400">{sub}</p>}
      <div className="g-border card mt-8 space-y-5 p-6">{children}</div>
    </main>
  );
}

function useSubmit(fn: () => Promise<void>) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try { await fn(); } catch (err) { setError(asApiError(err).message); } finally { setBusy(false); }
  };
  return { busy, error, submit };
}

const Submit = ({ busy, children }: { busy: boolean; children: ReactNode }) => (
  <button className="btn-primary w-full" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />}{children}</button>
);

export function Login() {
  const { login, google } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState(""), [pw, setPw] = useState("");
  const f = useSubmit(async () => { await login(email, pw); nav("/history"); });
  const [gErr, setGErr] = useState<string | null>(null);
  return (
    <Shell title="Sign in" sub="Save your analyses and track how your score improves.">
      <GoogleButton onCredential={(c) => google(c).then(() => nav("/history")).catch((e) => setGErr(asApiError(e).message))} />
      {(f.error || gErr) && <ErrorNote message={(f.error || gErr) as string} />}
      <form onSubmit={f.submit} className="space-y-4">
        <Field label="Email" htmlFor="email"><input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} /></Field>
        <Field label="Password" htmlFor="pw"><input id="pw" type="password" required autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} className={inputCls} /></Field>
        <Submit busy={f.busy}>Sign in</Submit>
      </form>
      <div className="flex justify-between text-sm text-zinc-400">
        <Link to="/forgot" className="hover:text-white">Forgot password?</Link>
        <Link to="/register" className="hover:text-white">Create an account</Link>
      </div>
    </Shell>
  );
}

export function Register() {
  const { register, google } = useAuth();
  const nav = useNavigate();
  const [name, setName] = useState(""), [email, setEmail] = useState(""), [pw, setPw] = useState("");
  const f = useSubmit(async () => { await register(email, pw, name || undefined); nav("/history"); });
  const [gErr, setGErr] = useState<string | null>(null);
  return (
    <Shell title="Create your account" sub="Free. We'll email you a link to confirm your address.">
      <GoogleButton onCredential={(c) => google(c).then(() => nav("/history")).catch((e) => setGErr(asApiError(e).message))} />
      {(f.error || gErr) && <ErrorNote message={(f.error || gErr) as string} />}
      <form onSubmit={f.submit} className="space-y-4">
        <Field label="Name (optional)" htmlFor="name"><input id="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} className={inputCls} maxLength={120} /></Field>
        <Field label="Email" htmlFor="email"><input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} /></Field>
        <Field label="Password" htmlFor="pw"><input id="pw" type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} className={inputCls} />
          <p className="mt-1.5 text-xs text-zinc-500">8 to 72 characters.</p></Field>
        <Submit busy={f.busy}>Create account</Submit>
      </form>
      <p className="text-sm text-zinc-400">Already have an account? <Link to="/login" className="text-white underline underline-offset-4">Sign in</Link></p>
    </Shell>
  );
}

export function Forgot() {
  const [email, setEmail] = useState(""), [sent, setSent] = useState(false);
  const f = useSubmit(async () => { await forgotPassword(email); setSent(true); });
  return (
    <Shell title="Reset your password">
      {sent ? <p className="text-sm text-zinc-300">If an account exists for {email}, a reset link is on its way. It expires in 30 minutes.</p> : (
        <form onSubmit={f.submit} className="space-y-4">
          {f.error && <ErrorNote message={f.error} />}
          <Field label="Email" htmlFor="email"><input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} /></Field>
          <Submit busy={f.busy}>Send reset link</Submit>
        </form>
      )}
      <Link to="/login" className="block text-sm text-zinc-400 hover:text-white">Back to sign in</Link>
    </Shell>
  );
}

export function Reset() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const nav = useNavigate();
  const [pw, setPw] = useState(""), [done, setDone] = useState(false);
  const f = useSubmit(async () => { await resetPassword(token, pw); setDone(true); setTimeout(() => nav("/login"), 1800); });
  return (
    <Shell title="Choose a new password">
      {!token ? <ErrorNote message="This reset link is missing its token. Request a new one." /> : done ? <p className="text-sm text-zinc-300">Password updated. Taking you to sign in…</p> : (
        <form onSubmit={f.submit} className="space-y-4">
          {f.error && <ErrorNote message={f.error} />}
          <Field label="New password" htmlFor="pw"><input id="pw" type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} className={inputCls} /></Field>
          <Submit busy={f.busy}>Update password</Submit>
        </form>
      )}
    </Shell>
  );
}

export function Verify() {
  const [params] = useSearchParams();
  const { setUser, user } = useAuth();
  const [state, setState] = useState<"working" | "ok" | "bad">("working");
  useEffect(() => {
    const t = params.get("token");
    if (!t) return setState("bad");
    verifyEmail(t).then((u) => { setState("ok"); if (user?.id === u.id) setUser(u); }).catch(() => setState("bad"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (
    <Shell title="Email verification">
      {state === "working" && <p className="text-sm text-zinc-400">Checking your link…</p>}
      {state === "ok" && <p className="text-sm text-zinc-300">Your email is confirmed. <Link to="/history" className="text-white underline underline-offset-4">Continue</Link></p>}
      {state === "bad" && <ErrorNote message="This link is invalid or has expired. Sign in and use “Resend” from the banner to get a new one." />}
    </Shell>
  );
}
