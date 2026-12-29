import { motion } from "framer-motion";
import { useNavigate, Link } from "react-router-dom";
import Dropzone from "../components/dashboard/Dropzone";
import HeroXray from "../components/landing/HeroXray";
import { Faq, Features, Stack, Workflow } from "../components/landing/Sections";
import { Footer } from "../components/ui/Chrome";
import { useResume } from "../lib/ResumeContext";

export default function Landing() {
  const { run, analyzing } = useResume();
  const nav = useNavigate();
  const go = (f: File) => { nav("/analyze"); void run(f); };

  return (
    <>
      <section className="relative mx-auto grid max-w-6xl items-center gap-16 px-6 pb-28 pt-20 lg:grid-cols-[1.05fr_1fr] lg:pt-28">
        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}>
          <h1 className="text-balance text-4xl font-semibold leading-[1.05] tracking-[-0.04em] sm:text-6xl">
            Analyze Your Resume Like a Recruiter. Improve It Like an AI Career Coach.
          </h1>
          <p className="mt-6 max-w-lg text-lg leading-relaxed text-zinc-400">
            Upload a resume to see your ATS score, the skills a job posting wants that you're missing, and the exact bullets to rewrite.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link to="/analyze" className="btn-primary">Analyze my resume</Link>
            <a href="#how" className="btn-ghost">See how it works</a>
          </div>
        </motion.div>
        <HeroXray />
      </section>

      <section id="upload" className="mx-auto max-w-3xl scroll-mt-24 px-6 pb-12">
        <Dropzone onFile={go} disabled={analyzing} />
      </section>

      <Features />
      <Workflow />
      <Stack />
      <Faq />
      <Footer />
    </>
  );
}
