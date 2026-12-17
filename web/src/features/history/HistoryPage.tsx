import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { QuestionPage } from "../../api/types";
import { QueryState } from "../../components/QueryState";
import ui from "../../components/ui.module.css";

export const STATUS_LABELS = {
  answered: "Answered",
  insufficient_evidence: "Not addressed by the codes",
  unavailable: "Unavailable",
} as const;

export function HistoryPage() {
  const history = useQuery({
    queryKey: ["questions", 1],
    queryFn: () => api<QuestionPage>("/questions"),
  });
  return (
    <main>
      <h1>Your questions</h1>
      <QueryState query={history}>
        {({ items }) =>
          items.length === 0 ? (
            <p className={ui.muted}>
              You haven't asked anything yet. <Link to="/ask">Ask a question</Link>.
            </p>
          ) : (
            <ul className={ui.list}>
              {items.map((item) => (
                <li key={item.id} className={ui.card}>
                  <Link to={`/history/${item.id}`}>{item.question}</Link>
                  <p className={ui.meta}>
                    {STATUS_LABELS[item.answer_status]},{" "}
                    {new Date(item.created_at).toLocaleString()}
                  </p>
                </li>
              ))}
            </ul>
          )
        }
      </QueryState>
    </main>
  );
}
