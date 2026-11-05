import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { DocumentPage } from "../../api/types";
import { pageLink } from "../../components/PassagePanel";
import { QueryState } from "../../components/QueryState";
import ui from "../../components/ui.module.css";

export function CorpusPage() {
  const { corpus = "" } = useParams();
  const documents = useQuery({
    queryKey: ["documents", corpus, 1],
    queryFn: () => api<DocumentPage>(`/documents?corpus=${encodeURIComponent(corpus)}`),
  });
  return (
    <main>
      <Link to="/library">Back to the library</Link>
      <QueryState query={documents}>
        {({ items }) =>
          items.length === 0 ? (
            <p className={ui.muted}>No documents in this corpus yet.</p>
          ) : (
            <ul className={ui.list}>
              {items.map((document) => (
                <li key={document.id} className={ui.card}>
                  <h1>
                    <Link to={pageLink(document.id, 1)}>{document.title}</Link>
                  </h1>
                  <p className={ui.meta}>
                    Edition {document.edition}. {document.page_count} pages,{" "}
                    {document.passage_count} passages. Ingested{" "}
                    {new Date(document.ingested_at).toLocaleString()}.
                  </p>
                  <p className={ui.meta}>sha256 {document.sha256}</p>
                </li>
              ))}
            </ul>
          )
        }
      </QueryState>
    </main>
  );
}
