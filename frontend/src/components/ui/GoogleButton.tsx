import { useEffect, useRef } from "react";

declare global { interface Window { google?: { accounts: { id: {
  initialize: (o: { client_id: string; callback: (r: { credential: string }) => void }) => void;
  renderButton: (el: HTMLElement, o: Record<string, unknown>) => void } } } } }

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;

/** Renders Google's official button only when VITE_GOOGLE_CLIENT_ID is set. */
export default function GoogleButton({ onCredential }: { onCredential: (c: string) => void }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!CLIENT_ID) return;
    const init = () => {
      if (!window.google || !box.current) return;
      window.google.accounts.id.initialize({ client_id: CLIENT_ID, callback: (r) => onCredential(r.credential) });
      window.google.accounts.id.renderButton(box.current, { theme: "filled_black", size: "large", shape: "pill", width: 320 });
    };
    if (window.google) return init();
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.onload = init;
    document.head.appendChild(s);
  }, [onCredential]);
  if (!CLIENT_ID) return null;
  return <div className="flex flex-col items-center gap-4"><div ref={box} /><div className="flex w-full items-center gap-3 text-xs text-zinc-600"><span className="h-px flex-1 bg-ink-line" />or<span className="h-px flex-1 bg-ink-line" /></div></div>;
}
