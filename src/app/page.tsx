import { Hero } from "@/components/site/hero";
import { Navbar } from "@/components/site/navbar";

export default function Home() {
  return (
    <>
      <Navbar />
      <main id="main">
        <Hero />
        {/* Phase 2: <BuildExplode /> (#build), the scroll-driven exploded PC */}
        {/* Phase 3: about, projects bento, contact, footer */}
      </main>
    </>
  );
}
