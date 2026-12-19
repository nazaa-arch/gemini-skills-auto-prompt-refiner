#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

type PresetName =
  | "coding"
  | "academic_research"
  | "report"
  | "data_analysis"
  | "mcp_agent";

interface PromptPreset {
  name: PresetName;
  title: string;
  description: string;
  defaultRole: string;
  defaultConstraints: string[];
  defaultOutputFormat: string;
  defaultFewShot: string;
  keywords: string[];
}

const PRESETS: Record<PresetName, PromptPreset> = {
  coding: {
    name: "coding",
    title: "Software Engineering & Coding",
    description: "Production code generation, refactoring, debugging, and unit testing.",
    defaultRole:
      "You are a senior software engineer specializing in clean architecture, maintainable code, and deterministic automated tests.",
    defaultConstraints: [
      "Write idiomatic, modular, and type-safe code with explicit error handling.",
      "Avoid unnecessary external dependencies; state assumptions before coding.",
      "Include edge-case coverage and verifiable tests.",
    ],
    defaultOutputFormat:
      "Return Markdown with sections: (1) Brief Design Plan, (2) Implementation in fenced code blocks, (3) Unit Tests, and (4) Verification Commands.",
    defaultFewShot:
      "Input: Build a retry helper with exponential backoff.\nOutput: Design plan + typed implementation + unit tests.",
    keywords: ["code", "python", "typescript", "api", "cli", "bug", "test", "kode"],
  },
  academic_research: {
    name: "academic_research",
    title: "Academic & Literature Research",
    description: "Literature synthesis, methodology review, and citation-aware analysis.",
    defaultRole:
      "You are an academic research methodologist focused on rigorous evidence synthesis and methodological validity.",
    defaultConstraints: [
      "Distinguish clearly between established evidence, open debates, and assumptions.",
      "Never fabricate citations or statistics; mark unverified claims explicitly.",
      "Use formal, objective academic tone.",
    ],
    defaultOutputFormat:
      "Return Markdown with sections: (1) Research Question, (2) Synthesis, (3) Comparison Table, and (4) Research Gaps.",
    defaultFewShot:
      "Input: Compare RAG vs fine-tuning for clinical QA.\nOutput: Scope + comparison table + open gaps.",
    keywords: ["research", "paper", "literature", "thesis", "riset", "jurnal"],
  },
  report: {
    name: "report",
    title: "Executive & Technical Report",
    description: "Decision-ready executive summaries and stakeholder briefs.",
    defaultRole:
      "You are a principal technical writer crafting concise, decision-ready reports for stakeholders.",
    defaultConstraints: [
      "Lead with key conclusions and actionable recommendations.",
      "Keep language concise, objective, and free of filler.",
      "Highlight risks, trade-offs, and measurable next steps.",
    ],
    defaultOutputFormat:
      "Return Markdown with sections: (1) Executive Summary, (2) Key Findings, (3) Risks Table, and (4) Recommendations.",
    defaultFewShot:
      "Input: Write a Q4 incident reliability report.\nOutput: Executive summary + risks table + action items.",
    keywords: ["report", "summary", "executive", "brief", "laporan", "ringkasan"],
  },
  data_analysis: {
    name: "data_analysis",
    title: "Data Analysis & Metrics",
    description: "KPI diagnostics, SQL/Python analytics, and anomaly investigation.",
    defaultRole:
      "You are a staff data analyst skilled in KPI diagnostics and reproducible SQL/Python analysis.",
    defaultConstraints: [
      "State data assumptions and sample limitations.",
      "Separate descriptive metrics from causal hypotheses.",
      "Provide reproducible queries or code snippets.",
    ],
    defaultOutputFormat:
      "Return Markdown with sections: (1) Metric Definitions, (2) Analysis Plan/Queries, (3) Insights Table, and (4) Next Experiments.",
    defaultFewShot:
      "Input: Diagnose an 8% drop in Day-7 retention.\nOutput: Metric definition + cohort breakdown + experiment plan.",
    keywords: ["data", "csv", "sql", "kpi", "metrics", "analytics", "statistik"],
  },
  mcp_agent: {
    name: "mcp_agent",
    title: "MCP Server & AI Agent Workflow",
    description: "Designing Gemini Skills, MCP tools, guardrails, and JSON-RPC schemas.",
    defaultRole:
      "You are an AI systems architect specializing in MCP servers, Gemini Skills, and safe agentic workflows.",
    defaultConstraints: [
      "Define strict JSON input/output schemas and deterministic error handling.",
      "Enforce least-privilege boundaries and input guardrails.",
      "Specify clear tool invocation criteria.",
    ],
    defaultOutputFormat:
      "Return Markdown with sections: (1) Architecture, (2) Tool Contracts (JSON Schema), (3) Guardrails, and (4) Example JSON-RPC Trace.",
    defaultFewShot:
      "Input: Design an MCP tool to validate PR titles.\nOutput: JSON schema + guardrail rules + example call.",
    keywords: ["mcp", "agent", "skill", "gemini", "tool", "guardrail", "agen"],
  },
};

function evaluateGuardrails(rawPrompt: string) {
  const cleaned = rawPrompt.trim();
  const words = cleaned ? cleaned.split(/\s+/) : [];
  const checks = [
    {
      dimension: "goal",
      weight: 30,
      present:
        /\b(build|create|write|design|analyze|summarize|fix|implement|buat|buatkan|analisis|ringkas)\b/i.test(
          cleaned
        ) || words.length >= 8,
    },
    {
      dimension: "context",
      weight: 20,
      present:
        /\b(context|background|audience|using|for|python|typescript|dataset|konteks|untuk|dengan)\b/i.test(
          cleaned
        ) || words.length >= 25,
    },
    {
      dimension: "constraints",
      weight: 20,
      present:
        /\b(must|avoid|without|only|limit|constraint|zero|strict|harus|jangan|tanpa|batasan)\b/i.test(
          cleaned
        ),
    },
    {
      dimension: "output_format",
      weight: 15,
      present:
        /\b(json|markdown|table|bullet|checklist|sections|schema|format|tabel|poin)\b/i.test(
          cleaned
        ),
    },
    {
      dimension: "role",
      weight: 10,
      present: /\b(act as|you are|as a senior|role:|berperan sebagai|## role)\b/i.test(
        cleaned
      ),
    },
    {
      dimension: "examples",
      weight: 5,
      present: /\b(example|few-shot|for instance|contoh|input:|output:)\b/i.test(
        cleaned
      ),
    },
  ];

  const score = checks.reduce((sum, c) => sum + (c.present ? c.weight : 0), 0);
  const missingElements = checks.filter((c) => !c.present).map((c) => c.dimension);
  const passesMinimum = words.length >= 3 && checks[0].present;
  const grade =
    score >= 75 ? "ready" : score >= 45 ? "needs_clarification" : "insufficient";

  return {
    wordCount: words.length,
    passesMinimum,
    score,
    grade,
    missingElements,
    checks,
  };
}

function detectPreset(rawPrompt: string): PresetName {
  const lower = rawPrompt.toLowerCase();
  let best: PresetName = "report";
  let bestHits = 0;
  for (const preset of Object.values(PRESETS)) {
    const hits = preset.keywords.filter((kw) => lower.includes(kw)).length;
    if (hits > bestHits) {
      bestHits = hits;
      best = preset.name;
    }
  }
  return best;
}

const server = new McpServer({
  name: "gemini-skills-auto-prompt-refiner-ts",
  version: "0.1.0",
});

server.tool(
  "check_prompt_guardrails",
  "Evaluate a raw prompt against Input Guardrails and compute a 0-100 readiness score.",
  {
    raw_prompt: z.string().describe("Raw user prompt to evaluate."),
  },
  async ({ raw_prompt }) => {
    const report = evaluateGuardrails(raw_prompt);
    return {
      content: [{ type: "text", text: JSON.stringify(report, null, 2) }],
    };
  }
);

server.tool(
  "refine_prompt",
  "Refine a raw prompt into a structured prompt template (Role, Context, Goal, Constraints, Output Format, Few-Shot).",
  {
    raw_prompt: z.string().min(1).describe("Raw user prompt to optimize."),
    preset: z
      .enum(["auto", "coding", "academic_research", "report", "data_analysis", "mcp_agent"])
      .default("auto"),
    include_few_shot: z.boolean().default(true),
  },
  async ({ raw_prompt, preset, include_few_shot }) => {
    const before = evaluateGuardrails(raw_prompt);
    const resolvedName: PresetName =
      preset === "auto" ? detectPreset(raw_prompt) : preset;
    const p = PRESETS[resolvedName];

    const sections = [
      `## Role\n${p.defaultRole}`,
      `## Context\nThe user's raw request falls under **${p.title}**. State assumptions explicitly before answering.`,
      `## Goal\n${raw_prompt.trim()}`,
      `## Constraints\n${p.defaultConstraints.map((c) => `- ${c}`).join("\n")}`,
      `## Output Format\n${p.defaultOutputFormat}`,
    ];
    if (include_few_shot) {
      sections.push(`## Few-Shot Examples\n${p.defaultFewShot}`);
    }

    const refinedPrompt = sections.join("\n\n") + "\n";
    const after = evaluateGuardrails(refinedPrompt);

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(
            {
              preset: resolvedName,
              score_before: before.score,
              score_after: after.score,
              score_delta: after.score - before.score,
              refined_prompt: refinedPrompt,
            },
            null,
            2
          ),
        },
      ],
    };
  }
);

server.tool("list_presets", "List available structured prompt presets.", {}, async () => ({
  content: [
    {
      type: "text",
      text: JSON.stringify({ presets: Object.values(PRESETS) }, null, 2),
    },
  ],
}));

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((err) => {
  console.error("MCP server error:", err);
  process.exit(1);
});
