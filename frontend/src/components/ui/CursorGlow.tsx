import { useEffect, useRef } from "react";

/** Soft white glow that trails the pointer. Skipped on touch devices and for reduced motion. */
export default function CursorGlow() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const skip = window.matchMedia("(pointer: coarse), (prefers-reduced-motion: reduce)").matches;
    if (skip || !ref.current) return;
    const el = ref.current;
    let raf = 0, x = 0, y = 0;
    const move = (e: PointerEvent) => {
      x = e.clientX; y = e.clientY;
      if (!raf) raf = requestAnimationFrame(() => { el.style.transform = `translate(${x - 300}px, ${y - 300}px)`; el.style.opacity = "1"; raf = 0; });
    };
    window.addEventListener("pointermove", move, { passive: true });
    return () => { window.removeEventListener("pointermove", move); cancelAnimationFrame(raf); };
  }, []);
  return (
    <div ref={ref} aria-hidden className="pointer-events-none fixed left-0 top-0 z-0 h-[600px] w-[600px] rounded-full opacity-0 transition-opacity duration-500"
      style={{ background: "radial-gradient(circle, rgba(255,255,255,0.07) 0%, transparent 62%)", willChange: "transform" }} />
  );
}
