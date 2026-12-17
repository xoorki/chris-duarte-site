import { BuildExplode } from "@/components/site/build-explode";
import { Hero } from "@/components/site/hero";
import { Navbar } from "@/components/site/navbar";

export default function Home() {
  return (
    <>
      <Navbar />
      <main id="main">
        <Hero />
        <BuildExplode />
        {/* Phase 3: about, projects bento, contact, footer */}
      </main>
    </>
  );
}
