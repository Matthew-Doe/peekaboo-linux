import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { runPeekabooTool, toolDefinitions } from "./tools.js";

const server = new Server(
  { name: "peekaboo-linux", version: "0.1.0" },
  { capabilities: { tools: {} } },
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: toolDefinitions }));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const output = await runPeekabooTool(request.params.name, request.params.arguments ?? {});
  return {
    content: [{ type: "text", text: output }],
  };
});

const transport = new StdioServerTransport();
await server.connect(transport);

