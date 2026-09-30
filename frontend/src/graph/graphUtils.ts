export const transformGraphData = (apiData: any) => {
  return {
    nodes: apiData.nodes.map((n: any) => ({
      id: n.id,
      position: { x: Math.random() * 500, y: Math.random() * 500 },
      data: { label: n.label, type: n.type }
    })),
    edges: apiData.edges.map((e: any) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label
    }))
  };
};