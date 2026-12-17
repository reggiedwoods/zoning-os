import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { PageText } from "../../api/types";
import { pageLink } from "../../components/PassagePanel";
import { QueryState } from "../../components/QueryState";
import ui from "../../components/ui.module.css";

export function PageViewer() {
  const { documentId = "", page = "1" } = useParams();
  const number = Number(page);
  const pageQuery = useQuery({
    queryKey: ["page", documentId, number],
    queryFn: () => api<PageText>(`/documents/${documentId}/pages/${number}`),
  });
  return (
    <main>
      <QueryState query={pageQuery}>
        {(item) => (
          <>
            <Link to={`/library/${item.corpus}`}>Back to {item.document_title}</Link>
            <h1>
              Page {item.page_number} of {item.page_count}
            </h1>
            {item.label && <h2>{item.label}</h2>}
            <nav aria-label="Pages" className={ui.meta}>
              {item.page_number > 1 && (
                <Link to={pageLink(item.document_id, item.page_number - 1)}>
                  Previous page
                </Link>
              )}{" "}
              {item.page_number < item.page_count && (
                <Link to={pageLink(item.document_id, item.page_number + 1)}>
                  Next page
                </Link>
              )}
            </nav>
            <pre className={ui.pre}>{item.text}</pre>
            {item.source_url && (
              <a href={item.source_url} target="_blank" rel="noopener noreferrer">
                View on Municode
              </a>
            )}
          </>
        )}
      </QueryState>
    </main>
  );
}
