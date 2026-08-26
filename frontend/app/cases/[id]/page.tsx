import { AppShell } from "@/components/layout/app-shell";
import { CaseDetail } from "@/features/cases/case-detail";

export const dynamic = "force-dynamic";

export default async function CaseDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <AppShell>
      <CaseDetail id={id} />
    </AppShell>
  );
}
