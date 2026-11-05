import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import type { CorpusId, CorpusList } from "../api/types";
import { QueryState } from "./QueryState";
import ui from "./ui.module.css";

export const CORPORA_KEY = ["corpora"] as const;

export function useCorpora() {
  return useQuery({ queryKey: CORPORA_KEY, queryFn: () => api<CorpusList>("/corpora") });
}

interface Props {
  selected: CorpusId[];
  onChange: (next: CorpusId[]) => void;
}

/** Choosing none means every code. */
export function CorpusChips({ selected, onChange }: Props) {
  const corpora = useCorpora();
  const toggle = (id: CorpusId) =>
    onChange(
      selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id],
    );
  return (
    <fieldset className={ui.field}>
      <legend>Codes (none selected means all)</legend>
      <QueryState query={corpora}>
        {({ items }) =>
          items.map((corpus) => (
            <label key={corpus.id}>
              <input
                type="checkbox"
                checked={selected.includes(corpus.id)}
                onChange={() => toggle(corpus.id)}
              />{" "}
              {corpus.short_label}
              {corpus.status === "empty" && (
                <span className={ui.muted}> (not loaded)</span>
              )}
            </label>
          ))
        }
      </QueryState>
    </fieldset>
  );
}
