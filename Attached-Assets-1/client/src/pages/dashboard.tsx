import { Header } from "@/components/layout/header";
import { Footer } from "@/components/layout/footer";
import { HeroSection } from "@/components/dashboard/hero-section";
import { LiveBoard } from "@/components/dashboard/live-board";
import { LanLinks } from "@/components/dashboard/lan-links";
import { ModuleGrid } from "@/components/dashboard/module-grid";

export default function Dashboard() {
  return (
    <div className="min-h-screen flex flex-col bg-gray-50/50">
      <Header />
      
      <main className="container mx-auto px-4 pt-24 pb-8 flex-1">
        {/* Live Board Strip */}
        <LiveBoard />

        {/* Hero & Training Section */}
        <HeroSection />

        <LanLinks />

        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-800 border-l-4 border-primary pl-4 mb-1">
            Core Modules
          </h2>
          <p className="text-muted-foreground ml-5 text-sm">Select a module to access management tools</p>
        </div>

        {/* Main Grid */}
        <ModuleGrid />
      </main>

      <Footer />
    </div>
  );
}
