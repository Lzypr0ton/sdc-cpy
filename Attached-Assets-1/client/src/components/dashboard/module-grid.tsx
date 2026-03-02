import { 
  Users, 
  TrendingUp, 
  FileText, 
  GraduationCap, 
  BookOpen, 
  MonitorPlay 
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const appHost = typeof window !== "undefined" ? window.location.hostname : "localhost";

const modules = [
  {
    title: "Intern Allocation",
    desc: "Manage intern placements and departments",
    icon: Users,
    color: "text-blue-600",
    bg: "bg-blue-50",
    url: `http://${appHost}:9001`, // Streamlit
  },
  {
    title: "Livedashboard",
    desc: "Employee KPIs and appraisal data",
    icon: TrendingUp,
    color: "text-green-600",
    bg: "bg-green-50",
    url: `http://${appHost}:9003`,
  },
  {
    title: "Student Records",
    desc: "Attendance and academic history",
    icon: FileText,
    color: "text-orange-600",
    bg: "bg-orange-50",
    url: `http://${appHost}:9004`,
  },
  {
    title: "Tests Management",
    desc: "Schedule and grade assessments",
    icon: GraduationCap,
    color: "text-purple-600",
    bg: "bg-purple-50",
    url: `http://${appHost}:9005`,
  },
  {
    title: "Training System",
    desc: "Course materials and feedback",
    icon: BookOpen,
    color: "text-indigo-600",
    bg: "bg-indigo-50",
    url: `http://${appHost}:9002`, // Django
  },
  {
    title: "Display System",
    desc: "Manage digital signage content",
    icon: MonitorPlay,
    color: "text-red-600",
    bg: "bg-red-50",
    url: "https://displaylive.netlify.app",
  },
];


export function ModuleGrid() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-12">
      {modules.map((mod, i) => (
        <Card 
           key={i}
            onClick={() => window.open(mod.url, "_blank")}
              className="group hover:shadow-lg transition-all duration-300 border-l-4 hover:-translate-y-1 cursor-pointer"
            style={{ borderLeftColor: i % 2 === 0 ? 'var(--color-primary)' : 'var(--color-accent)' }}
           >

          <CardContent className="p-6 flex items-start gap-4">
            <div className={cn("p-3 rounded-lg transition-colors group-hover:bg-white shadow-xs", mod.bg)}>
              <mod.icon className={cn("h-8 w-8", mod.color)} />
            </div>
            <div>
              <h3 className="text-lg font-bold text-gray-800 mb-1 group-hover:text-primary transition-colors">
                {mod.title}
              </h3>
              <p className="text-sm text-muted-foreground leading-snug">
                {mod.desc}
              </p>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
