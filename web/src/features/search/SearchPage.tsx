import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "../../api/client";
import type { CorpusId, SearchResponse } from "../../api/types";
import { CorpusChips } from "../../components/CorpusChips";
import { ErrorState } from "../../components/ErrorState";
import { PassageList } from "../../components/PassageList";
import ui from "../../components/ui.module.css";
import { MIN_QUESTION } from "../ask/AskPage";

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [corpora, setCorpora] = useState<CorpusId[]>([]);
  const search = useMutation({
    mutationFn: () =>
      api<SearchResponse>("/search", { method: "POST", body: { query, corpora } }),
  });
  const valid = query.trim().length >= MIN_QUESTION;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (valid) search.mutate();
  };

  return (
    <main>
      <h1>Search the codes</h1>
      <form onSubmit={submit}>
        <label className={ui.field}>
          Search terms
          <input
            className={ui.input}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <CorpusChips selected={corpora} onChange={setCorpora} />
        <button type="submit" className={ui.button} disabled={!valid || search.isPending}>
          Search
        </button>
      </form>
      {search.isError && <ErrorState error={search.error} />}
      {search.data && <PassageList passages={search.data.passages} />}
    </main>
  );
}
