export interface GraphNode {
  id: string;
  label: string;
  type: string;
  filePath?: string;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  label: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface GraphFilter {
  nodeTypes?: string[];
  edgeTypes?: string[];
  search?: string;
  depth?: number;
}
