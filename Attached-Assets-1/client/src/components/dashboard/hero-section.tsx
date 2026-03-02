import { useState, useEffect, useCallback } from "react";
import useEmblaCarousel from "embla-carousel-react";
import Autoplay from "embla-carousel-autoplay";
import { ChevronRight, Calendar, MapPin, Clock, User } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export function HeroSection() {
  const [emblaRef] = useEmblaCarousel({ loop: true }, [
    Autoplay({ delay: 5000, stopOnInteraction: false })
  ]);

  const slides = [
    { src: "/images/slider-1.png", title: "Empowering Future Engineers" },
    { src: "/images/slider-2.png", title: "Advanced Manufacturing Excellence" },
    { src: "/images/slider-3.png", title: "Digital Transformation in Auto" },
  ];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
      {/* Slider - Takes up 2/3 width */}
      <div className="lg:col-span-2 relative overflow-hidden rounded-lg shadow-md group h-[400px]">
        <div className="absolute inset-0 z-10 bg-linear-to-t from-black/60 to-transparent pointer-events-none" />
        
        <div className="overflow-hidden h-full" ref={emblaRef}>
          <div className="flex h-full">
            {slides.map((slide, index) => (
              <div className="flex-[0_0_100%] min-w-0 relative h-full" key={index}>
                <img
                  src={slide.src}
                  alt={slide.title}
                  className="w-full h-full object-cover"
                />
                <div className="absolute bottom-8 left-8 z-20">
                  <h2 className="text-3xl font-bold text-white mb-2 drop-shadow-md">{slide.title}</h2>
                  <p className="text-white/90 text-lg drop-shadow-sm">Leading the way in automotive innovation and training.</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Upcoming Training Panel - Takes up 1/3 width */}
      <Card className="h-[400px] flex flex-col shadow-md border-t-4 border-t-accent">
        <CardHeader className="pb-2 bg-gray-50 border-b">
          <CardTitle className="flex items-center gap-2 text-primary">
            <Calendar className="h-5 w-5 text-accent" />
            Upcoming Training
          </CardTitle>
        </CardHeader>
        <CardContent className="flex-1 overflow-auto p-0">
          <div className="divide-y divide-gray-100">
            {[
              { title: "EV Systems Overview", date: "Feb 10, 2025", time: "10:00 AM", venue: "Hall A" },
              { title: "Safety Compliance", date: "Feb 12, 2025", time: "02:00 PM", venue: "Lab 3" },
              { title: "Leadership Workshop", date: "Feb 15, 2025", time: "09:00 AM", venue: "Conf Room 1" },
              { title: "Advanced CAD Tools", date: "Feb 18, 2025", time: "11:30 AM", venue: "Comp Lab" },
            ].map((item, i) => (
              <div key={i} className="p-4 hover:bg-gray-50 transition-colors group cursor-pointer">
                <div className="flex justify-between items-start mb-1">
                  <h4 className="font-bold text-gray-800 group-hover:text-primary transition-colors">{item.title}</h4>
                  <Badge variant="outline" className="text-xs bg-white text-gray-500 border-gray-200">{item.date}</Badge>
                </div>
                <div className="flex items-center gap-4 text-xs text-muted-foreground mt-2">
                  <span className="flex items-center gap-1"><Clock className="h-3 w-3" /> {item.time}</span>
                  <span className="flex items-center gap-1"><MapPin className="h-3 w-3" /> {item.venue}</span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
        <div className="p-3 border-t bg-gray-50 text-center">
          <button className="text-xs font-bold text-primary hover:text-accent flex items-center justify-center gap-1 mx-auto uppercase tracking-wide">
            View Full Calendar <ChevronRight className="h-3 w-3" />
          </button>
        </div>
      </Card>
    </div>
  );
}
