import { Link } from "react-router-dom";
import { useCorpora } from "../../components/CorpusChips";
import { QueryState } from "../../components/QueryState";
import ui from "../../components/ui.module.css";

export function LibraryPage() {
  const corpora = useCorpora();
  return (
    <main>
      <h1>Library</h1>
      <p className={ui.muted}>What has been indexed, page by page.</p>
      <QueryState query={corpora}>
        {({ items }) => (
          <ul className={ui.list}>
            {items.map((corpus) => (
              <li key={corpus.id} className={ui.card}>
                <h2>
                  <Link to={`/library/${corpus.id}`}>{corpus.label}</Link>
                </h2>
                <p className={ui.meta}>
                  {corpus.status === "ready"
                    ? `${corpus.document_count} document(s), ${corpus.passage_count} passages`
                    : "Not loaded yet. Run make ingest."}
                </p>
              </li>
            ))}
          </ul>
        )}
      </QueryState>
    </main>
  );
}
