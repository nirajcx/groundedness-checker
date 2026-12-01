export type Verdict = "SUPPORTED" | "UNSUPPORTED" | "CONTRADICTED";
export interface Inputs { reference_text: string; answer_text: string }
export interface Example extends Inputs { id: string }
export interface Claim {
  claim: string;
  verdict: Verdict;
  evidence: string | null;
  explanation: string;
}
export interface Evaluation {
  evaluation_id: string;
  created_at: string;
  total_claims: number;
  supported_count: number;
  unsupported_count: number;
  contradicted_count: number;
  groundedness_score: number;
  claims: Claim[];
}

const base = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(base + path, options);
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new Error("Unable to reach GroundCheck. Check that the backend is running and try again.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || `The API returned HTTP ${response.status}.`);
  }
  return response.json();
}

export const getExamples = (signal: AbortSignal) => request<Example[]>("/api/v1/examples", {signal});
export const analyze = (inputs: Inputs) => request<Evaluation>("/api/v1/check", {
  method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(inputs)
});
