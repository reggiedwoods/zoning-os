import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "../../api/client";
import type { AnswerResponse, CorpusId } from "../../api/types";
import { CorpusChips } from "../../components/CorpusChips";
import { ErrorState } from "../../components/ErrorState";
import ui from "../../components/ui.module.css";
import { AnswerView } from "./AnswerView";

export const MIN_QUESTION = 3;
export const MAX_QUESTION = 1000;

export function AskPage() {
  const queryClient = useQueryClient();
  const [question, setQuestion] = useState("");
  const [corpora, setCorpora] = useState<CorpusId[]>([]);
  const ask = useMutation({
    mutationFn: () =>
      api<AnswerResponse>("/answers", { method: "POST", body: { question, corpora } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["questions"] }),
  });
  const valid = question.trim().length >= MIN_QUESTION;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (valid) ask.mutate();
  };

  return (
    <main>
      <h1>Ask the codes</h1>
      <form onSubmit={submit}>
        <label className={ui.field}>
          Question
          <textarea
            className={ui.input}
            value={question}
            maxLength={MAX_QUESTION}
            rows={3}
            onChange={(event) => setQuestion(event.target.value)}
          />
        </label>
        <CorpusChips selected={corpora} onChange={setCorpora} />
        <button type="submit" className={ui.button} disabled={!valid || ask.isPending}>
          {ask.isPending ? "Asking…" : "Ask"}
        </button>
      </form>
      {ask.isError && <ErrorState error={ask.error} />}
      {ask.data && (
        <AnswerView
          key={ask.data.question_id}
          status={ask.data.answer_status}
          text={ask.data.answer_text}
          citations={ask.data.citations}
          passages={ask.data.passages}
          notice={ask.data.notice}
        />
      )}
    </main>
  );
}
