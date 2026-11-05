import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { PassageDetail } from "../api/types";
import { Highlight } from "./Highlight";
import styles from "./PassagePanel.module.css";
import { QueryState } from "./QueryState";
import ui from "./ui.module.css";

interface Props {
  passageId: string;
  quote: string;
  onClose: () => void;
}

export function pageLink(documentId: string, page: number): string {
  return `/documents/${documentId}/pages/${page}`;
}

export function PassagePanel({ passageId, quote, onClose }: Props) {
  const passage = useQuery({
    queryKey: ["passage", passageId],
    queryFn: () => api<PassageDetail>(`/passages/${passageId}`),
  });
  return (
    <aside className={styles.panel} role="dialog" aria-label="Cited passage">
      <button type="button" className={ui.linkButton} onClick={onClose}>
        Close
      </button>
      <QueryState query={passage}>
        {(item) => (
          <>
            <h2>{item.citation_label}</h2>
            <p className={ui.meta}>
              {item.document_title}: {item.heading}
            </p>
            <p className={ui.pre}>
              <Highlight text={item.text} quote={quote} />
            </p>
            <div className={styles.actions}>
              <Link to={pageLink(item.document_id, item.page_start)}>Open full page</Link>
              {item.source_url && (
                <a href={item.source_url} target="_blank" rel="noopener noreferrer">
                  View on Municode
                </a>
              )}
            </div>
          </>
        )}
      </QueryState>
    </aside>
  );
}
