import { Link } from "react-router-dom";
import type { PassageHit } from "../api/types";
import { pageLink } from "./PassagePanel";
import ui from "./ui.module.css";

export function PassageList({ passages }: { passages: PassageHit[] }) {
  if (passages.length === 0) return <p className={ui.muted}>No passages found.</p>;
  return (
    <ol className={ui.list}>
      {passages.map((passage) => (
        <li key={passage.id} className={ui.card}>
          <h3>
            <Link to={pageLink(passage.document_id, passage.page_start)}>
              {passage.citation_label}
            </Link>
          </h3>
          <p className={ui.meta}>{passage.heading}</p>
          <p>{passage.text}</p>
        </li>
      ))}
    </ol>
  );
}
