import { AppShell } from "@/components/layout/app-shell";
import { ServiceStatusPanel } from "@/features/status/service-status-panel";

export default function StatusPage() {
  return <AppShell><ServiceStatusPanel /></AppShell>;
}
