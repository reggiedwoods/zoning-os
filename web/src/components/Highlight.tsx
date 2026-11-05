import { highlight } from "../utils/highlight";
import styles from "./Highlight.module.css";

export function Highlight({ text, quote }: { text: string; quote: string }) {
  return (
    <>
      {highlight(text, quote).map((segment) =>
        segment.highlighted ? (
          <mark key={segment.start} className={styles.mark}>
            {segment.text}
          </mark>
        ) : (
          <span key={segment.start}>{segment.text}</span>
        ),
      )}
    </>
  );
}
