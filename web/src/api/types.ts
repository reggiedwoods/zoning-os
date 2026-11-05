import type { components } from "./schema";

type Schemas = components["schemas"];

export type AnswerRequest = Schemas["AnswerRequest"];
export type AnswerResponse = Schemas["AnswerResponse"];
export type Citation = Schemas["Citation"];
export type CorpusId = Schemas["CorpusId"];
export type CorpusList = Schemas["CorpusList"];
export type Corpus = Schemas["CorpusOut"];
export type DocumentPage = Schemas["Page_DocumentOut_"];
export type DocumentSummary = Schemas["DocumentOut"];
export type ErrorResponse = Schemas["ErrorResponse"];
export type IngestionRun = Schemas["IngestionRunOut"];
export type IngestionRunList = Schemas["IngestionRunList"];
export type PageText = Schemas["PageOut"];
export type PassageDetail = Schemas["PassageDetail"];
export type PassageHit = Schemas["PassageHit"];
export type Question = Schemas["QuestionOut"];
export type QuestionPage = Schemas["Page_QuestionOut_"];
export type SearchRequest = Schemas["SearchRequest"];
export type SearchResponse = Schemas["SearchResponse"];
export type User = Schemas["UserOut"];
export type UserList = Schemas["UserList"];
