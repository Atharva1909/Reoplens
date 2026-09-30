export interface QueryRequest {
  question: string;
}

export interface RelevantFile {
  path: string;
  score: number;
}

export interface RelevantEntity {
  id: string;
  name: string;
  type: string;
  score: number;
  snippet?: string;
  filePath: string;
  startLine: number;
  endLine: number;
}

export interface QueryResult {
  answer: string;
  relevantFiles: RelevantFile[];
  relevantEntities: RelevantEntity[];
  relationshipPaths: string[];
}

export interface QueryResponse extends QueryResult {
  queryTimeMs: number;
}
