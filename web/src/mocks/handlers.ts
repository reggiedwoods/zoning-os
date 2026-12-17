import { http, HttpResponse } from "msw";
import type {
  AnswerResponse,
  Citation,
  Corpus,
  CorpusId,
  DocumentSummary,
  IngestionRun,
  PageText,
  PassageHit,
  Question,
  User,
} from "../api/types";
import fixtureData from "./fixtures.json";

interface Fixtures {
  users: User[];
  corpora: Corpus[];
  documents: DocumentSummary[];
  pages: PageText[];
  passages: PassageHit[];
  ingestion_runs: IngestionRun[];
}

// Typed here, so `tsc` fails if the exported fixtures stop matching the contract.
export const fixtures: Fixtures = fixtureData as Fixtures;

const API = "*/api/v1";
const NOTICE =
  "Not legal advice. IBC and IRC text is the 2021 model code. Massachusetts amends it in 780 CMR, which this tool does not include. Confirm with the building or zoning official.";
const STOP_WORDS = new Set([
  "the",
  "a",
  "an",
  "of",
  "for",
  "in",
  "is",
  "what",
  "and",
  "to",
]);

let questions: (Question & { user_id: string })[] = [];
let nextId = 1;

export function resetMockDb(): void {
  questions = [];
  nextId = 1;
}

function error(status: number, code: string, message: string) {
  return HttpResponse.json(
    { error: { code, message, request_id: `mock-${status}` } },
    { status },
  );
}

function currentUser(request: Request): User | undefined {
  const id = request.headers.get("X-User-Id");
  return fixtures.users.find((user) => user.id === id);
}

function words(text: string): Set<string> {
  return new Set(
    text
      .toLowerCase()
      .split(/[^a-z0-9.]+/)
      .filter((word) => word.length > 1 && !STOP_WORDS.has(word)),
  );
}

function rank(query: string, corpora: CorpusId[] | undefined): PassageHit[] {
  const wanted = words(query);
  const allowed = corpora?.length ? corpora : null;
  return fixtures.passages
    .filter((passage) => !allowed || allowed.includes(passage.corpus))
    .map((passage) => {
      const shared = [...words(`${passage.heading} ${passage.text}`)].filter((w) =>
        wanted.has(w),
      );
      return { passage, score: shared.length };
    })
    .filter((item) => item.score > 0)
    .sort((a, b) => b.score - a.score)
    .map(({ passage, score }) => ({ ...passage, score }));
}

function firstSentence(text: string): string {
  return text.split(/(?<=[.;:])\s+/)[0] ?? text;
}

function citationFor(passage: PassageHit, number: number): Citation {
  return {
    number,
    passage_id: passage.id,
    corpus: passage.corpus,
    document_id: passage.document_id,
    document_title: passage.document_title,
    section_id: passage.section_id,
    heading: passage.heading,
    page_start: passage.page_start,
    page_end: passage.page_end,
    quote: firstSentence(passage.text),
    source_url: passage.source_url,
    citation_label: passage.citation_label,
  };
}

function answer(
  question: string,
  corpora: CorpusId[] | undefined,
  user: User,
): AnswerResponse {
  const passages = rank(question, corpora).slice(0, 8);
  const top = passages.slice(0, 2);
  const answered = top.length > 0;
  const citations = top.map((passage, index) => citationFor(passage, index + 1));
  const text = answered
    ? citations
        .map((c) => `According to ${c.citation_label}: ${c.quote}[${c.number}]`)
        .join(" ")
    : null;
  const id = `00000000-0000-7000-8000-${String(nextId++).padStart(12, "0")}`;
  questions.unshift({
    id,
    user_id: user.id,
    question,
    corpora: corpora ?? [],
    answer_status: answered ? "answered" : "insufficient_evidence",
    answer_text: text,
    citations,
    created_at: new Date().toISOString(),
  });
  return {
    question_id: id,
    answer_status: answered ? "answered" : "insufficient_evidence",
    answer_text: text,
    citations,
    passages,
    notice: answered ? NOTICE : null,
  };
}

interface AskBody {
  question?: unknown;
  query?: unknown;
  corpora?: CorpusId[];
}

function validText(value: unknown): value is string {
  return typeof value === "string" && value.trim().length >= 3 && value.length <= 1000;
}

export const handlers = [
  http.get(`${API}/users`, () => HttpResponse.json({ items: fixtures.users })),
  http.get(`${API}/me`, ({ request }) => {
    const user = currentUser(request);
    return user ? HttpResponse.json(user) : error(401, "unauthorized", "Unknown user");
  }),
  http.get(`${API}/corpora`, () => HttpResponse.json({ items: fixtures.corpora })),
  http.get(`${API}/documents`, ({ request }) => {
    const corpus = new URL(request.url).searchParams.get("corpus");
    const items = fixtures.documents.filter((doc) => !corpus || doc.corpus === corpus);
    return HttpResponse.json({ items, page: 1, total: items.length });
  }),
  http.get(`${API}/documents/:documentId/pages/:page`, ({ params }) => {
    const page = fixtures.pages.find(
      (item) =>
        item.document_id === params.documentId &&
        item.page_number === Number(params.page),
    );
    return page ? HttpResponse.json(page) : error(404, "not_found", "Page not found");
  }),
  http.get(`${API}/passages/:passageId`, ({ params }) => {
    const passage = fixtures.passages.find((item) => item.id === params.passageId);
    if (!passage) return error(404, "not_found", "Passage not found");
    return HttpResponse.json({ ...passage, previous_id: null, next_id: null });
  }),
  http.post(`${API}/search`, async ({ request }) => {
    const body = (await request.json()) as AskBody;
    if (!validText(body.query)) return error(422, "validation_error", "Invalid request");
    return HttpResponse.json({ passages: rank(body.query, body.corpora) });
  }),
  http.post(`${API}/answers`, async ({ request }) => {
    const user = currentUser(request);
    if (!user) return error(401, "unauthorized", "Unknown user");
    const body = (await request.json()) as AskBody;
    if (!validText(body.question))
      return error(422, "validation_error", "Invalid request");
    return HttpResponse.json(answer(body.question.trim(), body.corpora, user));
  }),
  http.get(`${API}/questions`, ({ request }) => {
    const user = currentUser(request);
    if (!user) return error(401, "unauthorized", "Unknown user");
    const items = questions
      .filter((item) => item.user_id === user.id)
      .map(({ user_id: _owner, ...item }) => item);
    return HttpResponse.json({ items, page: 1, total: items.length });
  }),
  http.get(`${API}/questions/:questionId`, ({ request, params }) => {
    const user = currentUser(request);
    const found = questions.find((item) => item.id === params.questionId);
    if (!user || found?.user_id !== user.id) return error(404, "not_found", "Not found");
    const { user_id: _owner, ...item } = found;
    return HttpResponse.json(item);
  }),
  http.get(`${API}/admin/ingestion-runs`, ({ request }) => {
    const user = currentUser(request);
    if (!user) return error(401, "unauthorized", "Unknown user");
    if (user.role !== "admin") return error(403, "forbidden", "Admins only");
    return HttpResponse.json({ items: fixtures.ingestion_runs });
  }),
];
