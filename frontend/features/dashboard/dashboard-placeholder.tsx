const foundationItems = [
  "Versioned FastAPI health interface",
  "PostgreSQL, Neo4j, and Ollama diagnostics",
  "Structured request IDs and error responses",
];

export function DashboardPlaceholder() {
  return (
    <section className="mx-auto max-w-5xl">
      <p className="text-sm font-medium text-[#3dd3b2]">System foundation</p>
      <h2 className="mt-3 text-3xl font-semibold tracking-tight text-white">Investigation workspace, ready for its first case.</h2>
      <p className="mt-4 max-w-2xl text-base leading-7 text-slate-400">Phase 1 establishes the secure, observable platform base. Case, evidence, graph, and analytics workflows are deliberately not active yet.</p>
      <div className="mt-10 grid gap-4 md:grid-cols-3">
        {foundationItems.map((item, index) => <article className="rounded-lg border border-slate-800 bg-[#172131] p-5" key={item}><p className="text-xs font-semibold text-slate-500">0{index + 1}</p><h3 className="mt-4 font-medium text-slate-100">{item}</h3></article>)}
      </div>
    </section>
  );
}
