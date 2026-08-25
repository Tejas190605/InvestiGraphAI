import { AppShell } from "@/components/layout/app-shell";
import { CreateCaseForm } from "@/features/cases/create-case-form";

export default function NewCasePage() {
  return (
    <AppShell>
      <CreateCaseForm />
    </AppShell>
  );
}
