import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type LanLinksResponse = {
  ip: string | null;
  links: {
    dashboard: string;
    internAllocation: string;
    trainingManagement: string;
    liveboard: string;
  };
};

export function LanLinks() {
  const { data, isLoading, isError } = useQuery<LanLinksResponse>({
    queryKey: ["/api/lan-links"],
  });

  if (isLoading) {
    return (
      <Card className="mb-6 border-blue-200 bg-blue-50/50">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">LAN Access Links</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Detecting local network address...
        </CardContent>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card className="mb-6 border-amber-200 bg-amber-50/50">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">LAN Access Links</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Could not detect LAN IP. Use:
          <span className="ml-1 font-medium">http://&lt;your-local-ip&gt;:9000</span>
        </CardContent>
      </Card>
    );
  }

  const items = [
    { label: "Dashboard", url: data.links.dashboard },
    { label: "Intern Allocation", url: data.links.internAllocation },
    { label: "Training Management", url: data.links.trainingManagement },
    { label: "Liveboard", url: data.links.liveboard },
  ];

  return (
    <Card className="mb-6 border-blue-200 bg-blue-50/50">
      <CardHeader className="pb-2">
        <CardTitle className="text-base">LAN Access Links</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        <p className="text-muted-foreground">
          Share these links with users on the same Wi-Fi/LAN.
          {data.ip ? ` Detected IP: ${data.ip}` : ""}
        </p>
        <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
          {items.map((item) => (
            <a
              key={item.label}
              href={item.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-md border bg-white px-3 py-2 font-medium text-blue-700 hover:bg-blue-100"
            >
              {item.label}: {item.url}
            </a>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
