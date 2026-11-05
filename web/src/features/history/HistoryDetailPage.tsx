import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { Question } from "../../api/types";
import { QueryState } from "../../components/QueryState";
import { AnswerView } from "../ask/AnswerView";

export function HistoryDetailPage() {
  const { questionId = "" } = useParams();
  const question = useQuery({
    queryKey: ["question", questionId],
    queryFn: () => api<Question>(`/questions/${questionId}`),
  });
  return (
    <main>
      <Link to="/history">Back to your questions</Link>
      <QueryState query={question}>
        {(item) => (
          <>
            <h1>{item.question}</h1>
            <AnswerView
              status={item.answer_status}
              text={item.answer_text}
              citations={item.citations}
              passages={[]}
              notice={null}
            />
          </>
        )}
      </QueryState>
    </main>
  );
}
