import { useState, useEffect } from "react";
import { format } from "date-fns";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export function LiveBoard() {
  const [currentTime, setCurrentTime] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <Card className="mb-8 shadow-sm border-0 bg-primary text-primary-foreground overflow-hidden relative">
      <div className="absolute right-0 top-0 h-full w-1/2 bg-white/5 skew-x-12 transform translate-x-1/4" />
      
      <CardContent className="p-6 flex flex-col md:flex-row items-center justify-between relative z-10">
        {/* Left: Time & Status */}
        <div className="flex items-center gap-8 mb-6 md:mb-0">
          <div className="text-center md:text-left">
            <div className="text-5xl font-mono font-bold tracking-tight mb-1">
              {format(currentTime, "HH:mm:ss")}
            </div>
            <div className="text-primary-foreground/80 uppercase tracking-widest text-sm font-semibold">
              {format(currentTime, "EEEE, MMMM do, yyyy")}
            </div>
          </div>
          
          <div className="hidden md:block w-px h-16 bg-white/20" />
          
          <div className="hidden md:block">
            <h3 className="text-lg font-bold mb-1">Live Status</h3>
            <div className="flex gap-2">
              <Badge className="bg-green-500 hover:bg-green-600 text-white border-0">Systems Online</Badge>
              <Badge className="bg-accent hover:bg-red-600 text-white border-0 animate-pulse">Live Training: 2</Badge>
            </div>
          </div>
        </div>

        {/* Right: Ticker / Alert */}
        <div className="bg-white/10 rounded-lg p-4 backdrop-blur-xs w-full md:w-auto max-w-md border border-white/10">
          <h4 className="text-xs font-bold text-accent-foreground uppercase tracking-wider mb-2 opacity-80">Latest Notice</h4>
          <p className="text-sm font-medium leading-relaxed">
            Annual maintenance scheduled for Server Room B on Feb 20th. Please save all work by 5 PM.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
