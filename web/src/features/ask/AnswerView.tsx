import { useState } from "react";
import { Link } from "react-router-dom";
import type { Citation, PassageHit } from "../../api/types";
import { PassageList } from "../../components/PassageList";
import { PassagePanel } from "../../components/PassagePanel";
import ui from "../../components/ui.module.css";
import { answerParts } from "../../utils/highlight";

export interface AnswerViewProps {
  status: "answered" | "insufficient_evidence" | "unavailable";
  text: string | null;
  citations: Citation[];
  passages: PassageHit[];
  notice: string | null;
}

function AnswerText({
  text,
  citations,
  onOpen,
}: {
  text: string;
  citations: Citation[];
  onOpen: (c: Citation) => void;
}) {
  const byNumber = new Map(citations.map((citation) => [citation.number, citation]));
  return (
    <p>
      {answerParts(text).map((part) => {
        if (part.kind === "text") return <span key={part.start}>{part.text}</span>;
        const citation = byNumber.get(part.number);
        if (!citation) return null;
        return (
          <button
            key={part.start}
            type="button"
            className={ui.linkButton}
            aria-label={`Citation ${part.number}: ${citation.citation_label}`}
            onClick={() => onOpen(citation)}
          >
            [{part.number}]
          </button>
        );
      })}
    </p>
  );
}

export function AnswerView({
  status,
  text,
  citations,
  passages,
  notice,
}: AnswerViewProps) {
  const [open, setOpen] = useState<Citation | null>(null);

  if (status === "insufficient_evidence") {
    return (
      <section aria-label="Answer">
        <h2>The selected codes don't address this</h2>
        <p className={ui.muted}>
          No passage supports an answer. These were the closest matches.
        </p>
        <PassageList passages={passages} />
      </section>
    );
  }
  if (status === "unavailable") {
    return (
      <section aria-label="Answer" className={ui.alert}>
        <h2>An answer isn't available for this question</h2>
        <p>
          The answer service declined this question. <Link to="/search">Try Search</Link>{" "}
          to read the passages directly.
        </p>
      </section>
    );
  }
  return (
    <section aria-label="Answer">
      <h2>Answer</h2>
      {text && <AnswerText text={text} citations={citations} onOpen={setOpen} />}
      <h3>Citations</h3>
      <ol>
        {citations.map((citation) => (
          <li key={citation.number}>
            <button
              type="button"
              className={ui.linkButton}
              onClick={() => setOpen(citation)}
            >
              {citation.citation_label}
            </button>{" "}
            <span className={ui.meta}>{citation.heading}</span>
          </li>
        ))}
      </ol>
      {notice && <p className={ui.notice}>{notice}</p>}
      {open && (
        <PassagePanel
          passageId={open.passage_id}
          quote={open.quote}
          onClose={() => setOpen(null)}
        />
      )}
    </section>
  );
}
