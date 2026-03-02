import { Switch, Route } from "wouter";
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";

import Dashboard from "@/pages/dashboard";
import Trainings from "@/pages/trainings";
import Internship from "@/pages/internship";
import Library from "@/pages/library";
import HallBooking from "@/pages/hall-booking";
import Login from "@/pages/login";
import FullCalendarView from "@/pages/calendar-full";
import NotFound from "@/pages/not-found";

function Router() {
  return (
    <Switch>
      <Route path="/" component={Dashboard} />
      <Route path="/trainings" component={Trainings} />
      <Route path="/internship" component={Internship} />
      <Route path="/library" component={Library} />
      <Route path="/hall-booking" component={HallBooking} />
      <Route path="/login" component={Login} />
      <Route path="/calendar-full" component={FullCalendarView} />
      <Route component={NotFound} />
    </Switch>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Toaster />
        <Router />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
