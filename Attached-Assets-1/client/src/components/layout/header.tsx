import { Link, useLocation } from "wouter";
import { cn } from "@/lib/utils";

export function Header() {
  const [location] = useLocation();
  const appHost = typeof window !== "undefined" ? window.location.hostname : "localhost";

  return (
    <header className="fixed top-0 left-0 right-0 z-50 bg-white shadow-md border-b border-gray-200 h-16">
      <div className="container mx-auto px-4 h-full flex items-center justify-between">
        
        {/* Left: Branding */}
        <div className="flex items-center gap-3">
          <img 
            src="/images/logo.png" 
            alt="SDC Logo" 
            className="h-10 w-10 object-contain"
          />
          <div className="flex flex-col">
            <span className="text-primary font-bold text-lg leading-tight tracking-wide">
              TATA MOTORS
            </span>
            <span className="text-muted-foreground text-xs font-semibold tracking-wider">
              SELF DEVELOPMENT CENTRE
            </span>
          </div>
        </div>

        {/* Center: Title (Desktop only) */}
        <div className="hidden md:block absolute left-1/2 transform -translate-x-1/2">
          <h1 className="text-primary font-bold text-xl uppercase tracking-widest border-b-2 border-accent pb-1">
          </h1>
        </div>

        {/* Right: Navigation */}
        <nav className="hidden md:flex items-center gap-1">
          {[
            { label: "Dashboard", href: "/" },
            { label: "Training Calendar", href: "/trainings", external: "https://displaylive.netlify.app/" },
            { label: "Internship", href: "/internship", external: `http://${appHost}:9001` },
            { label: "Live Board", href: "/calendar-full", external: `http://${appHost}:9003` },
            { label: "Library", href: "/library" },
            { label: "Hall Booking", href: "/hall-booking", external: "https://displaylive.netlify.app/" },
          ].map(({ label, href, external }) => {
            if (external) {
              return (
                <a
                  key={label}
                  href={external}
                  target="_blank"
                  rel="noreferrer"
                  className={cn(
                    "px-3 py-2 text-sm font-medium rounded-md transition-all duration-200 cursor-pointer",
                    location === href
                      ? "text-primary bg-blue-50 font-bold"
                      : "text-gray-700 hover:text-primary hover:bg-gray-50"
                  )}
                >
                  {label}
                </a>
              );
            }

            return (
              <Link key={label} href={href}>
                <span
                  className={cn(
                    "px-3 py-2 text-sm font-medium rounded-md transition-all duration-200 cursor-pointer",
                    location === href
                      ? "text-primary bg-blue-50 font-bold"
                      : "text-gray-700 hover:text-primary hover:bg-gray-50"
                  )}
                >
                  {label}
                </span>
              </Link>
            );
          })}

          {/* Login Button */}
          <Link href="/login">
            <span className="ml-2 px-4 py-2 bg-primary text-white text-sm font-bold rounded hover:bg-blue-800 transition-colors shadow-sm cursor-pointer">
              Login
            </span>
          </Link>
        </nav>
      </div>
    </header>
  );
}
