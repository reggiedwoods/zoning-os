import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { IngestionRunList } from "../../api/types";
import { QueryState } from "../../components/QueryState";
import ui from "../../components/ui.module.css";

export function IngestionPage() {
  const runs = useQuery({
    queryKey: ["ingestion-runs"],
    queryFn: () => api<IngestionRunList>("/admin/ingestion-runs"),
  });
  return (
    <main>
      <h1>Ingestion</h1>
      <QueryState query={runs}>
        {({ items }) =>
          items.length === 0 ? (
            <p className={ui.muted}>Nothing has been ingested. Run make ingest.</p>
          ) : (
            <table className={ui.table}>
              <thead>
                <tr>
                  <th scope="col">Source</th>
                  <th scope="col">Status</th>
                  <th scope="col">Passages</th>
                  <th scope="col">Pages without text</th>
                  <th scope="col">Skipped export rows</th>
                  <th scope="col">Seconds</th>
                </tr>
              </thead>
              <tbody>
                {items.map((run) => (
                  <tr key={run.id}>
                    <td>{run.document_title ?? run.source_key}</td>
                    <td>{run.status}</td>
                    <td>{run.passage_count}</td>
                    <td>{run.empty_pages.join(", ") || "None"}</td>
                    <td>{run.skipped_nodes.join(", ") || "None"}</td>
                    <td>{run.duration_seconds?.toFixed(1) ?? "Not finished"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        }
      </QueryState>
    </main>
  );
}
