import { ArrowUpRight, FileSpreadsheet } from "lucide-react";
import type { AnswerSource } from "./contract";

export function AnswerSources({ sources }: { sources: AnswerSource[] }) {
  if (sources.length === 0) return null;

  return (
    <div className="answer-sources">
      <p className="sources-heading">Javob manbalari</p>
      <ul className="source-list">
        {sources.map((source) => (
          <li key={source.id} className="source">
            <span className="source-icon" aria-hidden="true">
              <FileSpreadsheet size={17} />
            </span>
            <div className="source-content">
              <div className="source-label">
                <span>Excel katagi</span>
                <code>{source.cells}</code>
                <span className="source-id">{source.id}</span>
              </div>
              <a
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="source-link"
              >
                {source.section}
                <ArrowUpRight aria-hidden="true" size={15} />
                <span className="sr-only"> (yangi sahifada ochiladi)</span>
              </a>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
