export enum EntityType {
  CLASS = 'class',
  FUNCTION = 'function',
  METHOD = 'method',
  VARIABLE = 'variable',
  IMPORT = 'import',
  FILE = 'file'
}

export interface CodeEntity {
  id: string;
  name: string;
  type: EntityType;
  filePath: string;
  startLine: number;
  endLine: number;
  snippet?: string;
}

export interface EntityDetail extends CodeEntity {
  callers: CodeEntity[];
  callees: CodeEntity[];
  parent?: CodeEntity;
}
