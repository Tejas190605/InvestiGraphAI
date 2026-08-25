import { AppShell } from "@/components/layout/app-shell";
import { CaseList } from "@/features/cases/case-list";

export default function CasesPage() {
  return (
    <AppShell>
      <CaseList />
    </AppShell>
  );
}
